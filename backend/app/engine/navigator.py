"""
Navigator – Multi-step Easy Apply modal state machine.

Ported from Auto_job_applier_linkedIn's apply loop (runAiBot.py lines 1043-1098).
Instead of a single Submit check, this loops through Next → Review → Submit,
calling form_handler.answer_questions_on_page() on each screen.
"""

from __future__ import annotations
import asyncio
from playwright.async_api import Page, Locator
from app.engine.form_handler import (
    answer_questions_on_page,
    upload_resume_if_needed,
    human_delay,
)


class ModalNavigator:
    """
    Drives the LinkedIn Easy Apply modal through its pages:
      Contact Info → Resume → Questions (×N) → Review → Submit
    """

    MAX_PAGES = 15  # Safety limit to avoid infinite loops

    def __init__(
        self,
        page: Page,
        answers: dict[str, str],
        resume_path: str | None = None,
        log_fn=None,
    ):
        self.page = page
        self.answers = answers
        self.resume_path = resume_path
        self.log = log_fn or (lambda msg: None)
        self.all_questions: list[dict] = []
        self.uploaded_resume = False
        self._success = False

    @property
    def is_success(self) -> bool:
        return self._success

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def run(self) -> bool:
        """
        Drive the entire Easy Apply flow.
        Returns True if the application was submitted successfully.
        """
        modal = self.page.locator(".jobs-easy-apply-modal")
        if not await modal.count():
            # Sometimes the modal takes a moment
            try:
                await self.page.wait_for_selector(
                    ".jobs-easy-apply-modal", timeout=5000
                )
            except Exception:
                self.log("Easy Apply modal not found")
                return False

        modal = self.page.locator(".jobs-easy-apply-modal").first

        page_count = 0
        while page_count < self.MAX_PAGES:
            page_count += 1

            # 1. Answer questions on current screen
            try:
                questions = await answer_questions_on_page(
                    modal, self.answers, self.log
                )
                self.all_questions.extend(questions)
            except Exception as e:
                self.log(f"Form fill error: {str(e)[:50]}")

            # 2. Try to upload resume if we haven't yet
            if not self.uploaded_resume:
                self.uploaded_resume = await upload_resume_if_needed(
                    modal, self.resume_path, self.log
                )

            # 3. Determine which button to press: Review > Next > Submit
            action = await self._detect_action(modal)

            if action == "submit":
                return await self._do_submit(modal)
            elif action == "review":
                await self._click_button(modal, "Review")
                await human_delay(800, 1500)
                # After review, try submit
                submit_action = await self._detect_action(modal)
                if submit_action == "submit":
                    return await self._do_submit(modal)
                # If there's still a next/review, continue the loop
            elif action == "next":
                await self._click_button(modal, "Next")
                await human_delay(600, 1200)
            else:
                # No recognisable button – try submit as last resort
                self.log("No Next/Review/Submit found, attempting submit")
                return await self._do_submit(modal)

        self.log(f"Exceeded max pages ({self.MAX_PAGES}), aborting")
        await self._discard(modal)
        return False

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    async def _detect_action(self, modal: Locator) -> str:
        """
        Detect which action button is available.
        Priority: Review > Next > Submit
        (Review comes before Submit because LinkedIn shows Review before Submit)
        """
        # Check for "Submit application" button
        submit_btn = modal.locator('button:has-text("Submit application")')
        if await submit_btn.count() > 0:
            return "submit"

        # Check for "Review" button
        review_btn = modal.locator('span:text("Review")')
        if await review_btn.count() > 0:
            return "review"

        # Check for "Next" button
        next_btn = modal.locator('button:has-text("Next")')
        if await next_btn.count() > 0:
            return "next"

        # Nothing recognisable – might already be on review/submit
        submit_btn2 = modal.locator('span:text("Submit application")')
        if await submit_btn2.count() > 0:
            return "submit"

        return "unknown"

    async def _click_button(self, modal: Locator, text: str):
        """Click a button containing the given text."""
        try:
            # Try span-based first (LinkedIn wraps text in spans)
            span = modal.locator(f'span:text("{text}")')
            if await span.count() > 0:
                await span.first.click()
                return
            # Fallback to button text
            btn = modal.locator(f'button:has-text("{text}")')
            if await btn.count() > 0:
                await btn.first.click()
        except Exception as e:
            self.log(f"Click '{text}' failed: {str(e)[:40]}")

    async def _do_submit(self, modal: Locator) -> bool:
        """Click 'Submit application' and dismiss the confirmation."""
        self.log("Submitting application...")
        try:
            # Uncheck "Follow company" if desired
            try:
                follow_cb = modal.locator("#follow-company-checkbox")
                if await follow_cb.count() > 0 and await follow_cb.is_checked():
                    follow_label = modal.locator('label[for="follow-company-checkbox"]')
                    if await follow_label.count() > 0:
                        await follow_label.first.click()
            except Exception:
                pass

            submit_btn = modal.locator('button:has-text("Submit application")')
            if await submit_btn.count() > 0:
                await submit_btn.first.click()
                await human_delay(1500, 3000)

                # Dismiss "Done" or close modal
                done_btn = self.page.locator('button:has-text("Done")')
                if await done_btn.count() > 0:
                    await done_btn.first.click()
                else:
                    await self.page.keyboard.press("Escape")

                self._success = True
                self.log("Application submitted!")
                return True
            else:
                self.log("Submit button not found on review page")
                await self._discard(modal)
                return False

        except Exception as e:
            self.log(f"Submit error: {str(e)[:50]}")
            await self._discard(modal)
            return False

    async def _discard(self, modal: Locator):
        """Close/discard the application modal."""
        try:
            await self.page.keyboard.press("Escape")
            await human_delay(300, 600)
            discard_btn = self.page.locator('button:has-text("Discard")')
            if await discard_btn.count() > 0:
                await discard_btn.first.click()
                await human_delay(300, 600)
        except Exception:
            pass
