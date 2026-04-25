"""
Form Handler – Playwright-based form field detection and filling.

Ported from Auto_job_applier_linkedIn's `answer_questions()` function
(runAiBot.py lines 440-750) to work with Playwright instead of Selenium,
using Gademly's profile-answer dictionary instead of config files.
"""

from __future__ import annotations
import asyncio
import re
from typing import Any
from playwright.async_api import Page, Locator, ElementHandle


async def human_delay(min_ms: int = 200, max_ms: int = 500):
    """Small random delay to appear human."""
    import random
    await asyncio.sleep(random.randint(min_ms, max_ms) / 1000)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def safe_text(locator: Locator | ElementHandle | None) -> str:
    """Safely extract text content, returning '' on failure."""
    if locator is None:
        return ""
    try:
        txt = await locator.text_content()
        return (txt or "").strip()
    except Exception:
        return ""


async def safe_value(locator: Locator | ElementHandle | None) -> str:
    """Safely extract input value."""
    if locator is None:
        return ""
    try:
        val = await locator.input_value()
        return (val or "").strip()
    except Exception:
        try:
            val = await locator.get_attribute("value")
            return (val or "").strip()
        except Exception:
            return ""


def _match_answer_to_option(answer: str, options: list[str]) -> str | None:
    """Fuzzy-match an answer against a list of option texts (case-insensitive)."""
    answer_lower = answer.lower()
    for opt in options:
        opt_lower = opt.lower()
        if answer_lower in opt_lower or opt_lower in answer_lower:
            return opt
    # Try common synonyms
    synonym_groups = {
        "yes": ["yes", "agree", "i do", "i have", "i am", "true"],
        "no": ["no", "disagree", "i don't", "i do not", "i am not", "false"],
        "decline": ["decline", "not wish", "don't wish", "prefer not", "not want"],
    }
    for key, synonyms in synonym_groups.items():
        if answer_lower in synonyms or key in answer_lower:
            for phrase in synonyms:
                for opt in options:
                    if phrase in opt.lower():
                        return opt
    return None


# ---------------------------------------------------------------------------
# Main question-answering logic – one modal page
# ---------------------------------------------------------------------------

async def answer_questions_on_page(
    modal: Locator,
    answers: dict[str, str],
    log_fn=None,
) -> list[dict]:
    """
    Scan the current modal page for form elements and fill them.

    Returns a list of dicts describing each answered question:
      [{"label": ..., "type": ..., "answer": ..., "prev": ...}, ...]
    """
    answered: list[dict] = []

    if log_fn is None:
        log_fn = lambda msg: None  # noqa: E731

    # Gather all form-element containers
    form_elements = await modal.locator("div[data-test-form-element]").all()

    for question in form_elements:
        try:
            await _process_question(question, answers, answered, log_fn)
        except Exception as e:
            log_fn(f"Question error: {str(e)[:60]}")

    # Click today's date if a date-picker is visible
    try:
        today_btn = modal.locator("button[aria-label*='This is today']")
        if await today_btn.count() > 0:
            await today_btn.first.click()
    except Exception:
        pass

    return answered


async def _process_question(
    question: Locator,
    answers: dict[str, str],
    answered: list[dict],
    log_fn,
):
    """Detect question type and fill it."""

    # ── SELECT / DROPDOWN ──────────────────────────────────────────
    select_el = question.locator("select")
    if await select_el.count() > 0:
        await _handle_select(question, select_el.first, answers, answered, log_fn)
        return

    # ── RADIO BUTTONS ──────────────────────────────────────────────
    radio_fieldset = question.locator(
        'fieldset[data-test-form-builder-radio-button-form-component="true"]'
    )
    if await radio_fieldset.count() > 0:
        await _handle_radio(question, radio_fieldset.first, answers, answered, log_fn)
        return

    # ── TEXT INPUT ──────────────────────────────────────────────────
    text_input = question.locator("input[type='text']")
    if await text_input.count() > 0:
        await _handle_text(question, text_input.first, answers, answered, log_fn)
        return

    # ── TEXTAREA ───────────────────────────────────────────────────
    textarea = question.locator("textarea")
    if await textarea.count() > 0:
        await _handle_textarea(question, textarea.first, answers, answered, log_fn)
        return

    # ── CHECKBOX ───────────────────────────────────────────────────
    checkbox = question.locator("input[type='checkbox']")
    if await checkbox.count() > 0:
        await _handle_checkbox(question, checkbox.first, answers, answered, log_fn)
        return


# ---------------------------------------------------------------------------
# Per-type handlers
# ---------------------------------------------------------------------------

async def _get_label(question: Locator) -> str:
    """Extract the human-readable label for a form question."""
    label_el = question.locator("label")
    if await label_el.count() > 0:
        # Try visually-hidden span first (that's where LinkedIn puts the real label)
        hidden_span = label_el.first.locator("span.visually-hidden")
        if await hidden_span.count() > 0:
            return (await safe_text(hidden_span.first)).strip()
        return (await safe_text(label_el.first)).strip()
    # Fallback: span with data-test title
    title_span = question.locator(
        "span[data-test-form-builder-radio-button-form-component__title]"
    )
    if await title_span.count() > 0:
        return (await safe_text(title_span.first)).strip()
    return "Unknown"


def _resolve_answer(label: str, answers: dict[str, str]) -> str:
    """
    Given a question label, pick the best answer from the profile dict.
    This mirrors the cascading if-elif chain from the reference engine.
    """
    l = label.lower()

    if "experience" in l or "years" in l:
        return answers.get("years_of_experience", "1")
    if "phone" in l or "mobile" in l:
        return answers.get("phone_number", "")
    if "email" in l:
        return answers.get("email", "")
    if "street" in l:
        return answers.get("street", "")
    if "city" in l or "location" in l or "address" in l:
        return answers.get("current_city", "")
    if "state" in l or "province" in l:
        return answers.get("state", "")
    if "zip" in l or "postal" in l or "code" in l:
        return answers.get("zipcode", "")
    if "country" in l:
        return answers.get("country", "")
    if "signature" in l or "legal name" in l:
        return answers.get("full_name", "")
    if "name" in l:
        if "full" in l:
            return answers.get("full_name", "")
        if "first" in l and "last" not in l:
            return answers.get("first_name", "")
        if "middle" in l and "last" not in l:
            return answers.get("middle_name", "")
        if "last" in l and "first" not in l:
            return answers.get("last_name", "")
        if "employer" in l:
            return answers.get("recent_employer", "")
        return answers.get("full_name", "")
    if "salary" in l or "compensation" in l or "ctc" in l or "pay" in l:
        if "current" in l or "present" in l:
            return answers.get("current_ctc", "0")
        return answers.get("desired_salary", "0")
    if "notice" in l:
        return answers.get("notice_period", "0")
    if "linkedin" in l:
        return answers.get("linkedIn", "")
    if "website" in l or "portfolio" in l or "blog" in l:
        return answers.get("website", "")
    if "headline" in l:
        return answers.get("linkedin_headline", "")
    if "scale of 1-10" in l:
        return answers.get("confidence_level", "8")
    if "sponsorship" in l or "visa" in l:
        return answers.get("require_visa", "No")

    # Fallback: years of experience (safe numeric default)
    return answers.get("years_of_experience", "1")


def _resolve_select_answer(label: str, answers: dict[str, str]) -> str:
    """Resolve answer for select/dropdown, considering special categories."""
    l = label.lower()

    if "gender" in l or "sex" in l:
        return answers.get("gender", "Decline")
    if "disability" in l:
        return answers.get("disability_status", "Decline")
    if "veteran" in l:
        return answers.get("veteran_status", "Decline")
    if "ethnicity" in l or "race" in l:
        return answers.get("ethnicity", "Decline")
    if "proficiency" in l:
        return "Professional"
    if "country" in l:
        return answers.get("country", "")
    if "state" in l:
        return answers.get("state", "")
    if "city" in l:
        return answers.get("current_city", "")
    if "location" in l:
        return answers.get("current_city", "")
    if "sponsorship" in l or "visa" in l:
        return answers.get("require_visa", "No")
    if "email" in l or "phone" in l:
        return ""  # Keep existing selection
    return "Yes"  # Safe default for boolean-ish selects


async def _handle_select(
    question: Locator,
    select_el: Locator,
    answers: dict[str, str],
    answered: list[dict],
    log_fn,
):
    label = await _get_label(question)
    log_fn(f"Select Q: {label[:60]}")

    # Read current selection
    prev = await select_el.input_value()

    # Read all options
    option_els = await select_el.locator("option").all()
    option_texts = [await safe_text(o) for o in option_els]

    # Don't change phone country code
    if "phone country code" in label.lower():
        answered.append({"label": label, "type": "select", "answer": prev, "prev": prev})
        return

    # Only fill if currently unselected or is the placeholder
    if prev and prev != "" and "select an option" not in prev.lower():
        answered.append({"label": label, "type": "select", "answer": prev, "prev": prev})
        return

    desired = _resolve_select_answer(label, answers)
    matched = _match_answer_to_option(desired, option_texts)
    if matched:
        await select_el.select_option(label=matched)
    else:
        # Pick first non-placeholder option
        for opt_text in option_texts:
            if opt_text and "select" not in opt_text.lower():
                await select_el.select_option(label=opt_text)
                matched = opt_text
                break

    new_val = await select_el.input_value()
    answered.append({"label": label, "type": "select", "answer": new_val, "prev": prev})


async def _handle_radio(
    question: Locator,
    fieldset: Locator,
    answers: dict[str, str],
    answered: list[dict],
    log_fn,
):
    label = await _get_label(question)
    log_fn(f"Radio Q: {label[:60]}")

    inputs = await fieldset.locator("input").all()
    if not inputs:
        return

    # Check if one is already selected
    already_selected = None
    for inp in inputs:
        if await inp.is_checked():
            already_selected = await inp.get_attribute("value")
            break

    if already_selected:
        answered.append({"label": label, "type": "radio", "answer": already_selected, "prev": already_selected})
        return

    l = label.lower()
    desired = "Yes"
    if "citizenship" in l or "employment eligibility" in l:
        desired = answers.get("us_citizenship", "Yes")
    elif "veteran" in l or "protected" in l:
        desired = answers.get("veteran_status", "Decline")
    elif "disability" in l or "handicapped" in l:
        desired = answers.get("disability_status", "Decline")
    elif "sponsorship" in l or "visa" in l:
        desired = answers.get("require_visa", "No")

    # Try to find matching label text
    clicked = False
    for inp in inputs:
        inp_id = await inp.get_attribute("id")
        if inp_id:
            lbl = fieldset.locator(f'label[for="{inp_id}"]')
            if await lbl.count() > 0:
                lbl_text = await safe_text(lbl.first)
                if desired.lower() in lbl_text.lower() or lbl_text.lower() in desired.lower():
                    await lbl.first.click()
                    clicked = True
                    break

    # Fallback: click first option
    if not clicked and inputs:
        inp_id = await inputs[0].get_attribute("id")
        if inp_id:
            lbl = fieldset.locator(f'label[for="{inp_id}"]')
            if await lbl.count() > 0:
                await lbl.first.click()

    answered.append({"label": label, "type": "radio", "answer": desired, "prev": None})


async def _handle_text(
    question: Locator,
    text_el: Locator,
    answers: dict[str, str],
    answered: list[dict],
    log_fn,
):
    label = await _get_label(question)
    log_fn(f"Text Q: {label[:60]}")

    prev = await safe_value(text_el)
    if prev:
        answered.append({"label": label, "type": "text", "answer": prev, "prev": prev})
        return

    answer = _resolve_answer(label, answers)
    if answer:
        await text_el.fill("")
        await text_el.fill(answer)
        await human_delay(100, 300)

    answered.append({"label": label, "type": "text", "answer": answer, "prev": prev})


async def _handle_textarea(
    question: Locator,
    textarea_el: Locator,
    answers: dict[str, str],
    answered: list[dict],
    log_fn,
):
    label = await _get_label(question)
    log_fn(f"Textarea Q: {label[:60]}")

    prev = await safe_value(textarea_el)
    if prev:
        answered.append({"label": label, "type": "textarea", "answer": prev, "prev": prev})
        return

    l = label.lower()
    answer = ""
    if "summary" in l:
        answer = answers.get("linkedin_summary", "")
    elif "cover" in l:
        answer = answers.get("cover_letter", "")

    if not answer:
        # Provide a minimal safe answer to avoid validation failures
        answer = f"I am interested in this position and believe my skills are a great fit."

    await textarea_el.fill("")
    await textarea_el.fill(answer)

    answered.append({"label": label, "type": "textarea", "answer": answer, "prev": prev})


async def _handle_checkbox(
    question: Locator,
    checkbox_el: Locator,
    answers: dict[str, str],
    answered: list[dict],
    log_fn,
):
    label = await _get_label(question)
    log_fn(f"Checkbox Q: {label[:60]}")

    prev = await checkbox_el.is_checked()
    if not prev:
        try:
            await checkbox_el.check()
        except Exception:
            pass

    answered.append({"label": label, "type": "checkbox", "answer": True, "prev": prev})


# ---------------------------------------------------------------------------
# Resume upload
# ---------------------------------------------------------------------------

async def upload_resume_if_needed(modal: Locator, resume_path: str | None, log_fn=None) -> bool:
    """
    Look for a file-upload input inside the modal and attach the resume.
    Returns True if successfully uploaded.
    """
    if not resume_path:
        return False

    if log_fn is None:
        log_fn = lambda msg: None  # noqa: E731

    file_input = modal.locator('input[type="file"]')
    if await file_input.count() > 0:
        try:
            await file_input.first.set_input_files(resume_path)
            log_fn("Resume uploaded")
            return True
        except Exception as e:
            log_fn(f"Resume upload failed: {str(e)[:40]}")
    return False
