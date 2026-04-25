"""
Compiled AI Engine for AeroApply.
Generates deterministic Execution Blueprints from job application forms.
"""

import json
import hashlib
from typing import Any
from uuid import UUID
from dataclasses import dataclass, asdict
from enum import Enum

from playwright.async_api import Page, Locator
from app.core.config import settings


class StepType(str, Enum):
    """Types of form steps."""
    INPUT_TEXT = "input_text"
    INPUT_NUMBER = "input_number"
    TEXTAREA = "textarea"
    SELECT = "select"
    RADIO = "radio"
    CHECKBOX = "checkbox"
    FILE_UPLOAD = "file_upload"
    BUTTON = "button"
    WAIT = "wait"
    CAPTCHA = "captcha"


class SelectorType(str, Enum):
    """Types of element selectors."""
    CSS = "css"
    XPATH = "xpath"
    LABEL = "label"
    PLACEHOLDER = "placeholder"
    NAME = "name"
    ARIA_LABEL = "aria_label"
    TEXT = "text"


@dataclass
class BlueprintStep:
    """A single step in an execution blueprint."""
    step_order: int
    step_type: StepType
    selector: dict[str, Any]
    action: str
    data_source: str | None = None
    data_path: str | None = None
    delay_ms: int = 0
    required: bool = True
    fallback_action: str | None = None
    metadata: dict[str, Any] | None = None

    def to_dict(self) -> dict:
        return {k: v.value if isinstance(v, Enum) else v for k, v in asdict(self).items()}


@dataclass
class ExecutionBlueprint:
    """Complete execution blueprint for a job application form."""
    id: str
    platform: str
    url_pattern: str
    version: int
    steps: list[BlueprintStep]
    created_at: str
    checksum: str | None = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "platform": self.platform,
            "url_pattern": self.url_pattern,
            "version": self.version,
            "steps": [s.to_dict() for s in self.steps],
            "created_at": self.created_at,
            "checksum": self.checksum,
        }

    def compute_checksum(self) -> str:
        """Compute checksum of the blueprint for validation."""
        content = json.dumps(self.to_dict(), sort_keys=True)
        return hashlib.sha256(content.encode()).hexdigest()[:16]


class BlueprintCompiler:
    """
    Compiles deterministic execution blueprints from DOM snapshots.
    Uses MiniMax-m2.7 for DOM analysis when needed.
    """

    def __init__(self):
        self._minimax_client = None

    async def compile_form(
        self,
        page: Page,
        platform: str,
        url: str,
        profile_data: dict,
    ) -> ExecutionBlueprint:
        """
        Compile a form into an execution blueprint.
        Analyzes the DOM structure and generates deterministic steps.
        """
        blueprint_id = hashlib.md5(f"{platform}:{url}".encode()).hexdigest()[:12]

        # Get form structure
        form_info = await self._analyze_form_structure(page)

        # Generate steps from form analysis
        steps = await self._generate_steps(page, form_info, profile_data)

        # Create blueprint
        blueprint = ExecutionBlueprint(
            id=blueprint_id,
            platform=platform,
            url_pattern=self._extract_url_pattern(url),
            version=1,
            steps=steps,
            created_at=__import__("datetime").datetime.utcnow().isoformat(),
        )

        blueprint.checksum = blueprint.compute_checksum()
        return blueprint

    async def _analyze_form_structure(self, page: Page) -> dict:
        """Analyze the form structure to identify elements and their types."""
        form_selectors = [
            "form",
            "[role='form']",
            ".jobs-easy-apply-form",
            "#apply-form",
        ]

        form_info = {
            "fields": [],
            "buttons": [],
            "sections": [],
        }

        # Analyze text inputs
        text_inputs = await page.query_selector_all("input[type='text'], input:not([type])")
        for inp in text_inputs:
            label = await self._get_field_label(inp)
            form_info["fields"].append({
                "type": "text",
                "label": label,
                "element": inp,
            })

        # Analyze select elements
        selects = await page.query_selector_all("select")
        for sel in selects:
            label = await self._get_field_label(sel)
            options = await sel.query_selector_all("option")
            form_info["fields"].append({
                "type": "select",
                "label": label,
                "element": sel,
                "options": [{"value": await o.get_attribute("value"), "text": await o.inner_text()} for o in options],
            })

        # Analyze radio buttons
        radios = await page.query_selector_all("input[type='radio']")
        for radio in radios:
            name = await radio.get_attribute("name")
            form_info["fields"].append({
                "type": "radio",
                "name": name,
                "element": radio,
            })

        # Analyze checkboxes
        checkboxes = await page.query_selector_all("input[type='checkbox']")
        for cb in checkboxes:
            label = await self._get_field_label(cb)
            form_info["fields"].append({
                "type": "checkbox",
                "label": label,
                "element": cb,
            })

        # Analyze file uploads
        file_inputs = await page.query_selector_all("input[type='file']")
        for fi in file_inputs:
            label = await self._get_field_label(fi)
            form_info["fields"].append({
                "type": "file",
                "label": label,
                "element": fi,
            })

        # Analyze buttons
        buttons = await page.query_selector_all(
            "button, input[type='submit'], input[type='button'], [role='button']"
        )
        for btn in buttons:
            text = await btn.inner_text()
            form_info["buttons"].append({
                "text": text.strip(),
                "element": btn,
            })

        return form_info

    async def _get_field_label(self, element: Locator) -> str | None:
        """Extract the label text for a form element."""
        try:
            # Try aria-label
            aria_label = await element.get_attribute("aria-label")
            if aria_label:
                return aria_label

            # Try for attribute
            label_for = await element.get_attribute("id")
            if label_for:
                label = await element.evaluate_handle(
                    f"document.querySelector(`label[for='{label_for}']`)?.textContent"
                )
                if label:
                    return await label.inner_text()

            # Try parent label
            parent = await element.query_selector("xpath=ancestor::label")
            if parent:
                return await parent.inner_text()

        except Exception:
            pass

        return None

    async def _generate_steps(
        self,
        page: Page,
        form_info: dict,
        profile_data: dict,
    ) -> list[BlueprintStep]:
        """Generate executable steps from form analysis."""
        steps = []
        order = 0

        # Map form fields to data sources
        field_mapping = self._create_field_mapping(profile_data)

        for field in form_info["fields"]:
            order += 1
            element = field["element"]

            # Get stable selector
            selector = await self._generate_selector(element, field)

            # Determine data source
            data_source, data_path = self._match_to_data_source(field, field_mapping)

            # Create step
            step = BlueprintStep(
                step_order=order,
                step_type=StepType(field["type"]),
                selector=selector,
                action="fill" if field["type"] in ["text", "textarea"] else "select",
                data_source=data_source,
                data_path=data_path,
                delay_ms=500,  # Human-like delay between fields
                required=True,
                metadata={"field_label": field.get("label")},
            )
            steps.append(step)

        # Add button navigation steps
        for btn in form_info["buttons"]:
            btn_text = btn["text"].lower()
            if any(word in btn_text for word in ["next", "continue", "submit"]):
                order += 1
                selector = await self._generate_selector(btn["element"], {"type": "button"})
                steps.append(BlueprintStep(
                    step_order=order,
                    step_type=StepType.BUTTON,
                    selector=selector,
                    action="click",
                    delay_ms=1000,
                    required=True,
                    metadata={"button_text": btn["text"]},
                ))

        return steps

    async def _generate_selector(self, element: Locator, field_info: dict) -> dict:
        """Generate a stable selector for an element."""
        selector = {"type": SelectorType.CSS.value}

        # Try multiple selector strategies
        try:
            # ID
            elem_id = await element.get_attribute("id")
            if elem_id:
                selector = {"type": SelectorType.CSS.value, "value": f"#{elem_id}"}
                return selector

            # Name attribute
            name = await element.get_attribute("name")
            if name:
                selector = {"type": SelectorType.NAME.value, "value": name}
                return selector

            # Label-based selector for form fields
            if label := field_info.get("label"):
                selector = {
                    "type": SelectorType.LABEL.value,
                    "value": label.lower(),
                }
                return selector

            # XPath fallback
            xpath = await element.evaluate_handle(
                "el => {"
                "  if (el.id) return `//*[@id='${el.id}']`;"
                "  const parts = [];"
                "  let current = el;"
                "  while (current && current.nodeType === 1) {"
                "    let index = 1;"
                "    let sibling = current.previousSibling;"
                "    while (sibling) {"
                "      if (sibling.nodeType === 1 && sibling.tagName === current.tagName) index++;"
                "      sibling = sibling.previousSibling;"
                "    }"
                "    parts.unshift(`${current.tagName.toLowerCase()}[${index}]`);"
                "    current = current.parentNode;"
                "  }"
                "  return '/' + parts.join('/');"
                "}"
            )
            if xpath:
                selector = {"type": SelectorType.XPATH.value, "value": await xpath.inner_text()}

        except Exception:
            pass

        return selector

    def _create_field_mapping(self, profile_data: dict) -> dict[str, str]:
        """Create a mapping of field labels to data paths."""
        mapping = {}

        # Personal info mapping
        if "personal_info" in profile_data:
            pi = profile_data["personal_info"]
            mapping.update({
                "first name": f"personal_info.first_name",
                "firstname": f"personal_info.first_name",
                "last name": f"personal_info.last_name",
                "lastname": f"personal_info.last_name",
                "email": f"personal_info.email",
                "phone": f"personal_info.phone",
                "city": f"personal_info.current_city",
                "state": f"personal_info.state",
                "country": f"personal_info.country",
                "zip": f"personal_info.zipcode",
            })

        # Experience mapping
        if "experience" in profile_data:
            mapping["current employer"] = "experience.0.company"
            mapping["job title"] = "experience.0.title"

        return mapping

    def _match_to_data_source(
        self,
        field: dict,
        field_mapping: dict,
    ) -> tuple[str | None, str | None]:
        """Match a form field to a data source in the profile."""
        label = field.get("label", "").lower()

        for pattern, data_path in field_mapping.items():
            if pattern in label:
                return ("profile", data_path)

        # Default handling based on field type
        if field["type"] == "select":
            return ("constant", "Select an option")

        return (None, None)

    def _extract_url_pattern(self, url: str) -> str:
        """Extract a pattern from URL for matching."""
        # Remove dynamic parts like job IDs
        import re
        pattern = re.sub(r'/[a-zA-Z0-9-]+$', '/*', url)
        return pattern


class BlueprintExecutor:
    """
    Executes a deterministic blueprint against a job application form.
    Zero LLM calls during execution for maximum speed.
    """

    def __init__(self, page: Page, profile_data: dict):
        self.page = page
        self.profile_data = profile_data
        self._resolve_cache: dict[str, Any] = {}

    async def execute(self, blueprint: ExecutionBlueprint) -> dict:
        """
        Execute all steps in a blueprint.
        Returns execution results with timing and error info.
        """
        results = {
            "blueprint_id": blueprint.id,
            "success": True,
            "steps_completed": 0,
            "steps_failed": 0,
            "errors": [],
        }

        for step in blueprint.steps:
            try:
                # Apply delay before step
                if step.delay_ms > 0:
                    await asyncio.sleep(step.delay_ms / 1000)

                # Execute step
                await self._execute_step(step)
                results["steps_completed"] += 1

            except Exception as e:
                results["steps_failed"] += 1
                results["errors"].append({
                    "step": step.step_order,
                    "error": str(e),
                })

                if step.required:
                    results["success"] = False
                    break

        return results

    async def _execute_step(self, step: BlueprintStep):
        """Execute a single step."""
        # Find element
        element = await self._find_element(step.selector)

        if element is None:
            if step.required:
                raise ValueError(f"Required element not found: {step.selector}")
            return

        # Resolve data value
        value = await self._resolve_value(step)

        # Execute action
        if step.action == "fill":
            await element.fill(value or "")

        elif step.action == "select":
            if value:
                await element.select_option(value)

        elif step.action == "click":
            await element.click()

        elif step.action == "check":
            if not await element.is_checked():
                await element.check()

        elif step.action == "upload":
            if value:
                await element.set_input_files(value)

    async def _find_element(self, selector: dict) -> Locator | None:
        """Find element using selector type."""
        selector_type = selector.get("type")
        selector_value = selector.get("value")

        if selector_type == SelectorType.CSS.value:
            return self.page.locator(selector_value).first

        elif selector_type == SelectorType.XPATH.value:
            return self.page.locator(f"xpath={selector_value}").first

        elif selector_type == SelectorType.NAME.value:
            return self.page.locator(f"[name='{selector_value}']").first

        elif selector_type == SelectorType.LABEL.value:
            return self.page.get_by_label(selector_value, exact=False).first

        elif selector_type == SelectorType.PLACEHOLDER.value:
            return self.page.get_by_placeholder(selector_value).first

        elif selector_type == SelectorType.ARIA_LABEL.value:
            return self.page.get_by_label(selector_value, exact=False).first

        return None

    async def _resolve_value(self, step: BlueprintStep) -> Any:
        """Resolve the value to use for a step from the profile data."""
        if not step.data_source or not step.data_path:
            return None

        # Check cache
        cache_key = f"{step.data_source}:{step.data_path}"
        if cache_key in self._resolve_cache:
            return self._resolve_cache[cache_key]

        if step.data_source == "profile":
            value = self._deep_get(self.profile_data, step.data_path)
        elif step.data_source == "constant":
            value = step.data_path
        else:
            value = None

        self._resolve_cache[cache_key] = value
        return value

    def _deep_get(self, data: dict, path: str) -> Any:
        """Get nested value from dict using dot notation."""
        keys = path.split(".")
        value = data
        for key in keys:
            if isinstance(value, dict):
                value = value.get(key)
            else:
                return None
        return value


import asyncio  # Import for sleep in executor
