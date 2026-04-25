"""
LinkedIn Auto-Apply API Endpoint
"""

import asyncio
import uuid
import os
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.security import CurrentUser
from app.models import Application, Profile, Blueprint

router = APIRouter(prefix="/linkedin", tags=["LinkedIn"])

# Global state for auto-apply sessions
auto_apply_sessions = {}


class LinkedInSearchConfig(BaseModel):
    keywords: str
    location: str = "Saudi Arabia"


class VerificationInput(BaseModel):
    code: str


class AutoApplyStatus(BaseModel):
    session_id: str
    status: str  # "idle", "running", "waiting_verification", "completed", "error"
    message: str
    applied_count: int = 0
    current_search: Optional[str] = None
    error: Optional[str] = None
    needs_verification: bool = False


@router.post("/start", response_model=dict)
async def start_auto_apply(
    searches: list[LinkedInSearchConfig],
    profile_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Start a LinkedIn auto-apply session."""
    session_id = str(uuid.uuid4())

    # Store session state
    auto_apply_sessions[session_id] = {
        "status": "running",
        "message": "Starting...",
        "applied_count": 0,
        "current_search": None,
        "error": None,
        "needs_verification": False,
        "searches": [s.model_dump() for s in searches],
        "profile_id": profile_id,
        "started_at": datetime.utcnow(),
    }

    # Start the auto-apply task
    asyncio.create_task(
        run_auto_apply(session_id, searches, profile_id, db)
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

    # Write code to file
    code_file = "C:/Users/Hamad/aeroapply/backend/verification_code.txt"
    with open(code_file, 'w') as f:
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


async def run_auto_apply(session_id: str, searches: list, profile_id: str, db: AsyncSession):
    """Background task to run auto-apply."""
    from playwright.async_api import async_playwright
    import random

    session = auto_apply_sessions.get(session_id)
    if not session:
        return

    USER_PROFILE = {
        "first_name": "Mohsen",
        "last_name": "Al-Shamrani",
        "email": "mohsenah.alshamrani1@gmail.com",
        "phone": "+966 559990090",
    }

    LINKEDIN_EMAIL = "mohsenah.alshamrani1@gmail.com"
    LINKEDIN_PASSWORD = "AeGe13579@"

    async def human_delay(min_ms=300, max_ms=800):
        await asyncio.sleep(random.randint(min_ms, max_ms) / 1000)

    try:
        browser_args = [
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
            "--disable-setuid-sandbox",
            "--disable-dev-shm-usage",
        ]

        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=False)
            context = await browser.new_context(
                viewport={"width": 1400, "height": 900},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            )
            page = await context.new_page()

            # Add stealth
            await context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            """)

            # Login
            session["message"] = "Opening LinkedIn..."
            await page.goto("https://www.linkedin.com/login", timeout=120000, wait_until="networkidle")
            await human_delay(3000, 5000)

            # Check if already logged in
            if any(x in page.url for x in ["feed", "mynetwork", "jobs"]):
                session["message"] = "Already logged in!"
            else:
                # Wait for login form with multiple selectors
                login_found = False
                for sel in ['#username', 'input[name="session_key"]', 'input[autocomplete="username"]']:
                    try:
                        await page.wait_for_selector(sel, timeout=10000)
                        session["message"] = f"Found login form: {sel}"
                        login_found = True
                        break
                    except:
                        continue

                if not login_found:
                    session["message"] = f"Login page issue - URL: {page.url}"
                    session["status"] = "error"
                    return

            # Fill login
            await page.fill('#username', LINKEDIN_EMAIL)
            await human_delay(300, 600)
            await page.fill('#password', LINKEDIN_PASSWORD)
            await human_delay(300, 600)
            await page.click('[type="submit"]')
            await human_delay(4000, 7000)

            # Check for verification
            if "checkpoint" in page.url or "challenge" in page.url:
                session["status"] = "waiting_verification"
                session["needs_verification"] = True
                session["message"] = "Verification code required - check your phone/email"

                # Wait for code file
                code_file = "C:/Users/Hamad/aeroapply/backend/verification_code.txt"
                for _ in range(300):  # 30 seconds
                    if session["status"] == "stopped":
                        return
                    if os.path.exists(code_file):
                        with open(code_file, 'r') as f:
                            code = f.read().strip()
                        os.remove(code_file)
                        if code and len(code) >= 4:
                            # Find verification input
                            verify_input = None
                            for sel in ['input[name="pin"]', 'input[autocomplete="one-time-code"]']:
                                verify_input = await page.query_selector(sel)
                                if verify_input:
                                    break

                            if verify_input:
                                await verify_input.fill(code)
                                await human_delay(500, 1000)
                                verify_btn = await page.query_selector('button[type="submit"]')
                                if verify_btn:
                                    await verify_btn.click()
                                    await human_delay(3000, 5000)
                                    session["message"] = "Verification submitted"
                                    break

                    await asyncio.sleep(0.1)

                if "checkpoint" in page.url:
                    session["status"] = "error"
                    session["error"] = "Verification failed"
                    return

            session["message"] = "Logged in, starting job search..."

            # Process each search
            for search in searches:
                if session.get("status") == "stopped":
                    break

                session["current_search"] = search.get("keywords", "Unknown")
                session["message"] = f"Searching: {search['keywords']}"

                encoded_keywords = search["keywords"].replace(" ", "%20")
                encoded_location = search.get("location", "Saudi Arabia").replace(" ", "%20")

                search_url = (
                    f"https://www.linkedin.com/jobs/search/"
                    f"?keywords={encoded_keywords}"
                    f"&location={encoded_location}"
                    f"&f_AL=true"
                )

                await page.goto(search_url, timeout=60000)
                await human_delay(2000, 4000)

                page_title = await page.title()
                if "no results" in page_title.lower():
                    session["message"] = f"No results for: {search['keywords']}"
                    continue

                applied = 0
                attempt = 0

                while applied < 10 and attempt < 15:
                    if session.get("status") == "stopped":
                        break

                    attempt += 1

                    job_links = await page.query_selector_all('a[href*="/jobs/view/"]')

                    if not job_links:
                        await page.evaluate("window.scrollBy(0, 500)")
                        await human_delay(1000, 2000)
                        job_links = await page.query_selector_all('a[href*="/jobs/view/"]')
                        if not job_links:
                            break

                    job_link = job_links[0]
                    href = await job_link.get_attribute('href') or ""

                    if '/jobs/view/' not in href:
                        continue

                    job_id = href.split('/jobs/view/')[1].split('?')[0]
                    title = job_id.replace('-', ' ')[:45]

                    session["message"] = f"Applying: {title}"
                    session["applied_count"] += 1

                    try:
                        await job_link.click(timeout=8000)
                        await human_delay(1500, 3000)

                        # Find Easy Apply button
                        easy_apply_btn = None
                        for sel in ['button.jobs-apply-button', 'button:has-text("Easy Apply")']:
                            btn = await page.query_selector(sel)
                            if btn and await btn.is_visible():
                                easy_apply_btn = btn
                                break

                        if not easy_apply_btn:
                            session["message"] = f"Skipped (not Easy Apply): {title}"
                        else:
                            btn_text = await easy_apply_btn.text_content() or ""
                            if "Applied" in btn_text or "already" in btn_text.lower():
                                session["message"] = f"Skipped (already applied): {title}"
                            else:
                                await easy_apply_btn.click(timeout=5000)
                                await human_delay(1000, 2000)

                                phone_input = await page.query_selector('input[name="phoneNumber"]')
                                if phone_input:
                                    await phone_input.fill(USER_PROFILE["phone"])
                                    await human_delay(200, 400)

                                submit_btn = await page.query_selector('button[type="submit"]')
                                if not submit_btn:
                                    submit_btn = await page.query_selector('button:has-text("Submit")')

                                if submit_btn:
                                    await submit_btn.click(timeout=5000)
                                    await human_delay(1000, 2000)
                                    session["message"] = f"Applied! ({session['applied_count']} total)"
                                    session["applied_count"] += 1

                                    # Save application to DB
                                    app = Application(
                                        tenant_id="default",
                                        profile_id=profile_id,
                                        status="submitted",
                                        application_url=href,
                                    )
                                    db.add(app)
                                    await db.commit()
                                else:
                                    close_btn = await page.query_selector('[aria-label="Close"]')
                                    if close_btn:
                                        await close_btn.click()
                                    session["message"] = f"Multi-step form: {title}"

                    except Exception as e:
                        session["message"] = f"Error: {str(e)[:30]}"

                    await page.evaluate("window.scrollBy(0, 350)")
                    await human_delay(800, 1500)

            session["status"] = "completed"
            session["message"] = f"Done! Applied to {session['applied_count']} jobs"
            await browser.close()

    except Exception as e:
        session["status"] = "error"
        session["error"] = str(e)
        session["message"] = f"Error: {str(e)[:50]}"
