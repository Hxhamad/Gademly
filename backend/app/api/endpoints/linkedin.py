"""
LinkedIn Auto-Apply API Endpoint – v2 (Engine-powered)

Replaces the naive single-step apply with the multi-step modal navigator
from app.engine, which handles Next/Review/Submit flows, form fields,
resume uploads, and profile-data mapping.
"""

import asyncio
import json
import uuid
import os
import sys
import traceback
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db, AsyncSessionLocal
from app.models import Application, Profile

from app.engine.profile_mapper import build_profile_answers
from app.engine.navigator import ModalNavigator
from app.engine.form_handler import human_delay

router = APIRouter(prefix="/linkedin", tags=["LinkedIn"])

# Global state for auto-apply sessions
auto_apply_sessions: dict[str, dict] = {}


class LinkedInSearchConfig(BaseModel):
    keywords: str
    location: str = ""
    easy_apply_only: bool = False


class VerificationInput(BaseModel):
    code: str


class AutoApplyStatus(BaseModel):
    session_id: str
    status: str  # "idle", "running", "waiting_verification", "completed", "error", "stopped"
    message: str
    applied_count: int = 0
    current_search: Optional[str] = None
    error: Optional[str] = None
    needs_verification: bool = False


# ──────────────────────────────────────────────────────────────────
# REST Endpoints
# ──────────────────────────────────────────────────────────────────

@router.post("/start", response_model=dict)
async def start_auto_apply(
    searches: list[LinkedInSearchConfig],
    profile_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """Start a LinkedIn auto-apply session."""

    # Fetch the profile from DB
    result = await db.execute(select(Profile).where(Profile.id == profile_id))
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    # Build answer dictionary from profile data
    profile_answers = build_profile_answers(profile)

    # Read LinkedIn credentials from profile or fallback
    linkedin_email = profile.linkedin_email or profile_answers.get("email", "")
    linkedin_password = ""
    if profile.linkedin_password_hash:
        # For demo, stored as plaintext; in prod use proper encryption
        linkedin_password = profile.linkedin_password_hash

    session_id = str(uuid.uuid4())

    auto_apply_sessions[session_id] = {
        "status": "running",
        "message": "Starting...",
        "applied_count": 0,
        "current_search": None,
        "error": None,
        "needs_verification": False,
        "searches": [s.model_dump() for s in searches],
        "profile_id": profile_id,
        "profile_answers": profile_answers,
        "linkedin_email": linkedin_email,
        "linkedin_password": linkedin_password,
        "started_at": datetime.utcnow().isoformat(),
    }

    # Launch background task
    background_tasks.add_task(
        run_auto_apply, session_id, searches, profile_id, profile_answers
    )

    return {"session_id": session_id, "status": "started"}


@router.post("/verification")
async def submit_verification(
    session_id: str,
    code: str,
    db: AsyncSession = Depends(get_db),
):
    """Submit verification code for LinkedIn."""
    if session_id not in auto_apply_sessions:
        raise HTTPException(status_code=404, detail="Session not found")

    session = auto_apply_sessions[session_id]
    if not session.get("needs_verification"):
        return {"status": "no_verification_needed"}

    # Write code to file for the browser automation to pick up
    code_file = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "..", "..", "..", "verification_code.txt",
    )
    with open(code_file, "w") as f:
        f.write(code.strip())

    session["status"] = "running"
    session["needs_verification"] = False
    session["message"] = "Verification code submitted"

    return {"status": "verification_submitted"}


@router.post("/stop/{session_id}")
async def stop_auto_apply(session_id: str):
    """Stop a running auto-apply session."""
    if session_id not in auto_apply_sessions:
        raise HTTPException(status_code=404, detail="Session not found")

    auto_apply_sessions[session_id]["status"] = "stopped"
    auto_apply_sessions[session_id]["message"] = "Stopped by user"

    return {"status": "stopped"}


@router.get("/status/{session_id}", response_model=AutoApplyStatus)
async def get_status(session_id: str):
    """Get the current status of an auto-apply session."""
    if session_id not in auto_apply_sessions:
        raise HTTPException(status_code=404, detail="Session not found")

    session = auto_apply_sessions[session_id]
    return AutoApplyStatus(
        session_id=session_id,
        status=session["status"],
        message=session.get("message", ""),
        applied_count=session.get("applied_count", 0),
        current_search=session.get("current_search"),
        error=session.get("error"),
        needs_verification=session.get("needs_verification", False),
    )


# ──────────────────────────────────────────────────────────────────
# Background Apply Task (Engine-powered)
# ──────────────────────────────────────────────────────────────────

async def run_auto_apply(
    session_id: str,
    searches: list[LinkedInSearchConfig],
    profile_id: str,
    answers: dict[str, str],
):
    """Background task – launches Playwright and drives the full apply flow."""
    from playwright.async_api import async_playwright
    import random

    session = auto_apply_sessions.get(session_id)
    if not session:
        return

    linkedin_email = session.get("linkedin_email", "")
    linkedin_password = session.get("linkedin_password", "")

    def log(msg: str):
        """Update session message and log to stderr."""
        print(f"[LinkedInBot:{session_id[:8]}] {msg}", file=sys.stderr, flush=True)
        if session_id in auto_apply_sessions:
            auto_apply_sessions[session_id]["message"] = msg

    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=False)
            context = await browser.new_context(
                viewport={"width": 1400, "height": 900},
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
            )
            page = await context.new_page()

            # Stealth: hide webdriver flag
            await context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
            """)

            # ── LOGIN ────────────────────────────────────────────
            log("Opening LinkedIn login...")
            await page.goto(
                "https://www.linkedin.com/login",
                timeout=120000,
                wait_until="networkidle",
            )
            await human_delay(3000, 5000)

            already_in = any(
                x in page.url for x in ["feed", "mynetwork", "jobs"]
            )
            if already_in:
                log("Already logged in!")
            else:
                # Find login form
                login_found = False
                for sel in [
                    "#username",
                    'input[name="session_key"]',
                    'input[autocomplete="username"]',
                ]:
                    try:
                        await page.wait_for_selector(sel, timeout=10000)
                        login_found = True
                        break
                    except Exception:
                        continue

                if not login_found:
                    log(f"Login page issue – URL: {page.url}")
                    session["status"] = "error"
                    session["error"] = "Could not find login form"
                    await browser.close()
                    return

                if linkedin_email and linkedin_password:
                    await page.fill("#username", linkedin_email)
                    await human_delay(300, 600)
                    await page.fill("#password", linkedin_password)
                    await human_delay(300, 600)
                    await page.click('[type="submit"]')
                    await human_delay(4000, 7000)
                else:
                    log("No LinkedIn credentials – waiting for manual login (60s)...")
                    try:
                        await page.wait_for_url(
                            "**/feed/**", timeout=60000
                        )
                    except Exception:
                        session["status"] = "error"
                        session["error"] = "Manual login timed out"
                        await browser.close()
                        return

            # ── VERIFICATION CHECK ───────────────────────────────
            if "checkpoint" in page.url or "challenge" in page.url:
                session["status"] = "waiting_verification"
                session["needs_verification"] = True
                log("Verification code required – check your phone/email")

                code_file = os.path.join(
                    os.path.dirname(os.path.abspath(__file__)),
                    "..", "..", "..", "verification_code.txt",
                )
                for _ in range(300):  # Wait up to 30 seconds
                    if session.get("status") == "stopped":
                        await browser.close()
                        return
                    if os.path.exists(code_file):
                        with open(code_file, "r") as f:
                            code = f.read().strip()
                        os.remove(code_file)
                        if code and len(code) >= 4:
                            for sel in [
                                'input[name="pin"]',
                                'input[autocomplete="one-time-code"]',
                            ]:
                                verify_input = await page.query_selector(sel)
                                if verify_input:
                                    await verify_input.fill(code)
                                    await human_delay(500, 1000)
                                    verify_btn = await page.query_selector(
                                        'button[type="submit"]'
                                    )
                                    if verify_btn:
                                        await verify_btn.click()
                                        await human_delay(3000, 5000)
                                    break
                            log("Verification submitted")
                            break
                    await asyncio.sleep(0.1)

                if "checkpoint" in page.url:
                    session["status"] = "error"
                    session["error"] = "Verification failed"
                    await browser.close()
                    return

            session["status"] = "running"
            log("Logged in! Starting job searches...")

            # ── PROCESS EACH SEARCH ──────────────────────────────
            for search_cfg in searches:
                if session.get("status") == "stopped":
                    break

                keywords = search_cfg.keywords
                location = search_cfg.location or ""

                session["current_search"] = keywords
                log(f"Searching: {keywords}")

                # Build search URL
                search_url = (
                    f"https://www.linkedin.com/jobs/search/"
                    f"?keywords={keywords.replace(' ', '%20')}"
                    f"&f_AL=true"  # Easy Apply filter
                )
                if location:
                    search_url += f"&location={location.replace(' ', '%20')}"

                await page.goto(search_url, timeout=60000)
                await human_delay(3000, 5000)

                # Grab job cards
                applied_this_search = 0
                attempts = 0
                max_apply = 15
                max_attempts = 30

                while (
                    applied_this_search < max_apply
                    and attempts < max_attempts
                    and session.get("status") != "stopped"
                ):
                    attempts += 1

                    # Find job listing links
                    job_cards = await page.query_selector_all(
                        'li[data-occludable-job-id]'
                    )
                    if not job_cards:
                        # Try scrolling to load more
                        await page.evaluate("window.scrollBy(0, 500)")
                        await human_delay(1500, 2500)
                        job_cards = await page.query_selector_all(
                            'li[data-occludable-job-id]'
                        )
                        if not job_cards:
                            # Try alternative selector
                            job_links = await page.query_selector_all(
                                'a[href*="/jobs/view/"]'
                            )
                            if not job_links:
                                log("No more job listings found")
                                break
                            # Click a job link instead
                            if job_links:
                                await job_links[0].click()
                                await human_delay(1500, 2500)
                                result = await _try_easy_apply_on_current_job(
                                    page, answers, session, profile_id, log
                                )
                                if result:
                                    applied_this_search += 1
                                await page.go_back()
                                await human_delay(1000, 2000)
                                continue

                    if not job_cards:
                        break

                    # Pick a job card
                    idx = min(attempts - 1, len(job_cards) - 1)
                    if idx >= len(job_cards):
                        break

                    card = job_cards[idx]

                    # Get job ID
                    job_id = await card.get_attribute("data-occludable-job-id") or ""

                    # Click the card to open details
                    try:
                        link = await card.query_selector("a")
                        if link:
                            await link.click()
                        else:
                            await card.click()
                        await human_delay(1500, 3000)
                    except Exception as e:
                        log(f"Click error: {str(e)[:30]}")
                        continue

                    # Get job title
                    title = ""
                    try:
                        title_el = await page.query_selector(
                            ".job-details-jobs-unified-top-card__job-title, "
                            ".jobs-unified-top-card__job-title, "
                            "h1.t-24"
                        )
                        if title_el:
                            title = (await title_el.text_content() or "").strip()[:80]
                    except Exception:
                        title = job_id[:30]

                    log(f"Checking: {title or job_id}")

                    # Check if already applied
                    try:
                        applied_badge = await page.query_selector(
                            ".jobs-s-apply__application-link, "
                            "span:has-text('Applied')"
                        )
                        if applied_badge:
                            applied_text = await applied_badge.text_content() or ""
                            if "applied" in applied_text.lower():
                                log(f"Already applied: {title}")
                                continue
                    except Exception:
                        pass

                    result = await _try_easy_apply_on_current_job(
                        page, answers, session, profile_id, log
                    )
                    if result:
                        applied_this_search += 1

                    await human_delay(800, 1500)

                    # Scroll the job list panel to reveal next card
                    try:
                        await page.evaluate(
                            "document.querySelector('.jobs-search-results-list')?.scrollBy(0, 200)"
                        )
                    except Exception:
                        pass

                log(f"Done with '{keywords}': applied to {applied_this_search} jobs")

            # ── COMPLETE ─────────────────────────────────────────
            session["status"] = "completed"
            log(f"All done! Applied to {session['applied_count']} jobs total")
            await browser.close()

    except Exception as e:
        tb = traceback.format_exc()
        err_msg = f"{type(e).__name__}: {e}" if str(e) else f"{type(e).__name__}: (no message)"
        print(f"[LinkedInBot CRASH]\n{tb}", file=sys.stderr, flush=True)
        session["status"] = "error"
        session["error"] = err_msg
        log(f"Error: {err_msg[:120]}")


async def _try_easy_apply_on_current_job(
    page,
    answers: dict[str, str],
    session: dict,
    profile_id: str,
    log,
) -> bool:
    """
    On the current job detail page, find and click Easy Apply,
    then run the ModalNavigator to fill forms and submit.
    Returns True if successfully applied.
    """
    # Find the Easy Apply button
    easy_apply_btn = None
    for selector in [
        'button.jobs-apply-button:has-text("Easy Apply")',
        'button:has-text("Easy Apply")',
        'button[aria-label*="Easy Apply"]',
    ]:
        btn = await page.query_selector(selector)
        if btn and await btn.is_visible():
            # Make sure it's not "Applied" state
            btn_text = (await btn.text_content() or "").strip()
            if "applied" in btn_text.lower():
                log("Already applied (button says Applied)")
                return False
            easy_apply_btn = btn
            break

    if not easy_apply_btn:
        log("Not Easy Apply – skipping")
        return False

    # Click Easy Apply
    try:
        await easy_apply_btn.click(timeout=5000)
        await human_delay(1000, 2000)
    except Exception as e:
        log(f"Easy Apply click failed: {str(e)[:30]}")
        return False

    # Wait for modal
    try:
        await page.wait_for_selector(".jobs-easy-apply-modal", timeout=5000)
    except Exception:
        log("Modal didn't appear")
        try:
            await page.keyboard.press("Escape")
        except Exception:
            pass
        return False

    # Run the multi-step navigator
    nav = ModalNavigator(
        page=page,
        answers=answers,
        resume_path=None,  # TODO: support resume upload path from profile
        log_fn=log,
    )

    success = await nav.run()

    if success:
        session["applied_count"] = session.get("applied_count", 0) + 1
        log(f"✓ Applied! ({session['applied_count']} total)")

        # Save to database
        try:
            href = page.url
            async with AsyncSessionLocal() as db:
                app = Application(
                    tenant_id="default",
                    profile_id=profile_id,
                    status="submitted",
                    application_url=href,
                    questions_answered=json.dumps(nav.all_questions)
                    if nav.all_questions
                    else "[]",
                    submitted_at=datetime.utcnow(),
                )
                db.add(app)
                await db.commit()
        except Exception as e:
            log(f"DB save error: {str(e)[:40]}")
    else:
        log("Application not submitted – moving on")

    return success
