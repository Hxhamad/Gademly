"""
Vision Module for AeroApply.
Uses MiniMax-m2.7 VLM to solve Arkose Labs captcha challenges.
Demo mode: Works without MiniMax API (skips/times out captchas).
"""

import asyncio
import base64
import random
import re
from io import BytesIO
from typing import Literal
from dataclasses import dataclass, field
from enum import Enum
from app.core.config import settings

# Optional: Only import PIL if available
try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


class CaptchaType(str, Enum):
    """Types of captchas supported."""
    FUNCAPTCHA_ROTATION = "funcaptcha_rotation"
    FUNCAPTCHA_ANIMAL = "funcaptcha_animal"
    IMAGE_SELECT = "image_select"
    UNKNOWN = "unknown"


@dataclass
class CaptchaResult:
    """Result of captcha solving attempt."""
    solved: bool
    clicks: list[tuple[int, int]] | None = None
    rotations: int | None = None
    selected_images: list[int] | None = None
    error: str | None = None
    attempts: int = 1
    demo_mode: bool = False


@dataclass
class CaptchaChallenge:
    """Captcha challenge data."""
    captcha_type: CaptchaType
    iframe_selector: str | None = None
    image_selector: str | None = None
    instruction_selector: str | None = None
    instruction: str | None = None
    rotation_element = None  # Will be set dynamically
    image_elements: list = field(default_factory=list)


class MiniMaxVisionClient:
    """
    Client for MiniMax Vision API (m2.7).
    Falls back to demo mode if API key not configured.
    """

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or settings.MINIMAX_API_KEY
        self.api_url = f"{settings.MINIMAX_API_URL}/coding_plan/vlm"
        self.demo_mode = not bool(self.api_key)

    async def analyze_image(
        self,
        image_data,
        prompt: str,
    ) -> str:
        """
        Analyze an image using MiniMax VLM.
        Returns the text response.
        """
        if self.demo_mode or not self.api_key:
            # Demo mode: return random rotations or skip
            if "rotation" in prompt.lower():
                return str(random.randint(1, 4))
            return "yes" if random.random() > 0.5 else "no"

        if not PIL_AVAILABLE:
            return "0"  # Cannot process

        # Convert PIL Image to bytes if needed
        if isinstance(image_data, Image.Image):
            buffer = BytesIO()
            image_data.save(buffer, format="PNG")
            image_data = buffer.getvalue()

        # Encode image as base64
        b64_image = base64.b64encode(image_data).decode("utf-8")

        # Build request payload
        payload = {
            "model": "MiniMax-m2.7",
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/png;base64,{b64_image}"},
                        },
                    ],
                }
            ],
            "temperature": 0.1,
        }

        # Make API request
        import httpx

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                self.api_url,
                json=payload,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
            )
            response.raise_for_status()
            result = response.json()

        return result.get("choices", [{}])[0].get("message", {}).get("content", "")


class VisionModule:
    """
    Vision-based captcha solver for AeroApply.
    Detects and solves Arkose Labs challenges using MiniMax VLM.
    Demo mode: Captchas will timeout (user must solve manually).
    """

    def __init__(self, page=None, demo_mode: bool = None):
        self.page = page
        self.vision_client = MiniMaxVisionClient()
        self._max_attempts = 3
        # Demo mode if no API key or explicitly set
        self.demo_mode = demo_mode if demo_mode is not None else self.vision_client.demo_mode
        if self.demo_mode:
            print("[VisionModule] Demo mode: MiniMax API not configured, captchas will timeout")

    async def detect_captcha(self) -> CaptchaChallenge | None:
        """
        Detect if a captcha challenge is present on the page.
        """
        if not self.page:
            return None

        # Check for Arkose Labs FunCaptcha
        try:
            # FunCaptcha iframe
            iframe = self.page.frame_locator("iframe[src*='funcaptcha'], iframe[title*='Captcha']").first
            await iframe.locator("body").wait_for(timeout=2000)

            # Try to detect rotation puzzle
            rotation_btn = await iframe.locator(
                "[class*='rotation'], [data-testid='rotate-button'], .challenge-rotater"
            ).first
            if rotation_btn and await rotation_btn.is_visible():
                return CaptchaChallenge(
                    captcha_type=CaptchaType.FUNCAPTCHA_ROTATION,
                    iframe_selector="iframe[src*='funcaptcha']",
                    rotation_element=rotation_btn,
                )

            # Try to detect animal puzzle
            animal_images = await iframe.locator(
                "[class*='challenge-image'], [class*='animal'], img[alt*='challenge']"
            ).all()
            if animal_images:
                return CaptchaChallenge(
                    captcha_type=CaptchaType.FUNCAPTCHA_ANIMAL,
                    iframe_selector="iframe[src*='funcaptcha']",
                    image_elements=animal_images,
                )

        except Exception:
            pass

        # Check for standard image captcha
        try:
            captcha_images = await self.page.locator(
                "img[alt*='captcha'], [class*='captcha-image'], .hcaptcha-image"
            ).all()
            if captcha_images:
                return CaptchaChallenge(
                    captcha_type=CaptchaType.IMAGE_SELECT,
                    image_elements=captcha_images,
                )
        except Exception:
            pass

        return None

    async def solve_rotation_puzzle(
        self,
        challenge: CaptchaChallenge,
        instruction: str | None = None,
    ) -> CaptchaResult:
        """
        Solve a FunCaptcha rotation puzzle.
        In demo mode: waits and times out.
        """
        if self.demo_mode:
            # Demo mode: wait a bit then return failure (user must solve)
            print("[VisionModule] Demo mode: Waiting 10s for manual captcha solve...")
            await asyncio.sleep(10)
            return CaptchaResult(
                solved=False,
                error="Demo mode: Captcha not solved (MiniMax API not configured)",
                demo_mode=True
            )

        if not challenge.iframe_selector:
            return CaptchaResult(solved=False, error="No iframe selector")

        iframe = self.page.frame_locator(challenge.iframe_selector).first

        for attempt in range(self._max_attempts):
            try:
                # Capture the rotation puzzle image
                rotation_container = await iframe.locator(
                    "[class*='challenge-container'], [class*='puzzle']"
                ).first

                screenshot = await rotation_container.screenshot()

                if not PIL_AVAILABLE:
                    return CaptchaResult(solved=False, error="PIL not available")

                # Load image for analysis
                image = Image.open(BytesIO(screenshot))

                # Analyze with MiniMax VLM
                prompt = instruction or (
                    "Analyze this FunCaptcha rotation puzzle. "
                    "Determine the exact number of right-arrow clicks needed "
                    "to make the object upright. Respond with only a single integer "
                    "representing the number of clicks."
                )

                response = await self.vision_client.analyze_image(image, prompt)

                # Parse the number of clicks
                match = re.search(r"\d+", response)
                if not match:
                    continue

                num_clicks = int(match.group())

                # Execute clicks with human-like delay
                rotation_btn = challenge.rotation_element
                for _ in range(num_clicks):
                    await rotation_btn.click()
                    await asyncio.sleep(0.3)

                # Verify completion
                await asyncio.sleep(1)
                if await self._is_captcha_solved():
                    return CaptchaResult(
                        solved=True,
                        rotations=num_clicks,
                        attempts=attempt + 1,
                    )

            except Exception as e:
                if attempt == self._max_attempts - 1:
                    return CaptchaResult(solved=False, error=str(e), attempts=attempt + 1)

        return CaptchaResult(solved=False, error="Failed to solve rotation puzzle")

    async def solve_animal_puzzle(
        self,
        challenge: CaptchaChallenge,
        instruction: str,
    ) -> CaptchaResult:
        """
        Solve a FunCaptcha animal selection puzzle.
        In demo mode: waits and times out.
        """
        if self.demo_mode:
            print("[VisionModule] Demo mode: Waiting 15s for manual captcha solve...")
            await asyncio.sleep(15)
            return CaptchaResult(
                solved=False,
                error="Demo mode: Captcha not solved (MiniMax API not configured)",
                demo_mode=True
            )

        if not challenge.image_elements:
            return CaptchaResult(solved=False, error="No image elements found")

        if not PIL_AVAILABLE:
            return CaptchaResult(solved=False, error="PIL not available")

        for attempt in range(self._max_attempts):
            try:
                # Capture all images
                images_data = []
                for img in challenge.image_elements:
                    screenshot = await img.screenshot()
                    images_data.append(Image.open(BytesIO(screenshot)))

                # Analyze each image
                selected_indices = []
                for idx, image in enumerate(images_data):
                    prompt = f"{instruction}\n\nAnalyze this image and respond with 'yes' if it matches the criteria, or 'no' if it does not."

                    response = await self.vision_client.analyze_image(image, prompt)

                    if "yes" in response.lower():
                        selected_indices.append(idx)

                # Click selected images
                clicks = []
                for idx in selected_indices:
                    box = await challenge.image_elements[idx].bounding_box()
                    if box:
                        x = box.x + box.width / 2
                        y = box.y + box.height / 2
                        clicks.append((int(x), int(y)))
                        await self.page.mouse.click(x, y)
                        await asyncio.sleep(0.5)

                # Submit
                await self._submit_captcha_solution()

                # Verify
                await asyncio.sleep(2)
                if await self._is_captcha_solved():
                    return CaptchaResult(
                        solved=True,
                        selected_images=selected_indices,
                        clicks=clicks,
                        attempts=attempt + 1,
                    )

            except Exception as e:
                if attempt == self._max_attempts - 1:
                    return CaptchaResult(solved=False, error=str(e), attempts=attempt + 1)

        return CaptchaResult(solved=False, error="Failed to solve animal puzzle")

    async def solve(self, instruction: str | None = None) -> CaptchaResult:
        """
        Main entry point: detect and solve any captcha on the page.
        """
        challenge = await self.detect_captcha()

        if not challenge:
            return CaptchaResult(solved=True)  # No captcha detected

        if challenge.captcha_type == CaptchaType.FUNCAPTCHA_ROTATION:
            return await self.solve_rotation_puzzle(challenge, instruction)

        elif challenge.captcha_type == CaptchaType.FUNCAPTCHA_ANIMAL:
            if not instruction:
                instruction = "Select all images that contain squares with rounded corners."
            return await self.solve_animal_puzzle(challenge, instruction)

        else:
            return CaptchaResult(solved=False, error=f"Unsupported captcha type: {challenge.captcha_type}")

    async def _is_captcha_solved(self) -> bool:
        """Check if the captcha has been solved (challenge removed from page)."""
        try:
            # Wait for captcha to disappear
            await asyncio.sleep(1)
            captcha = await self.page.locator(
                "iframe[src*='funcaptcha'], [class*='captcha'], .arkose"
            ).first
            return not await captcha.is_visible(timeout=2000)
        except Exception:
            return True

    async def _submit_captcha_solution(self):
        """Submit the captcha solution."""
        try:
            submit_btn = self.page.locator(
                "button[type='submit'], [class*='verify'], [class*='submit']"
            ).first
            await submit_btn.click()
        except Exception:
            pass
