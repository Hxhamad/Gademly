"""
LinkedIn Auto-Apply API Endpoint – v2 (Engine-powered)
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

    # Read LinkedIn credentials from profile
    linkedin_email = profile.linkedin_email or ""
    linkedin_password = profile.linkedin_password_hash or ""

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
        "linkedin_email": linkedin_email,
        "linkedin_password": linkedin_password,
        "started_at": datetime.utcnow().isoformat(),
    }

    # Launch background task
    background_tasks.add_task(
        run_auto_apply, session_id, searches, profile_id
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
):
    """Background task – launches the Selenium-based AeroApply bot."""
    import subprocess
    import sys
    
    session = auto_apply_sessions.get(session_id)
    if not session:
        return

    def log(msg: str):
        """Update session message and log to stderr."""
        print(f"[LinkedInBot:{session_id[:8]}] {msg}", file=sys.stderr, flush=True)
        if session_id in auto_apply_sessions:
            # We will update session["message"] here
            # But the caller will check if it's a new message
            auto_apply_sessions[session_id]["message"] = msg

    try:
        log("Starting Selenium Bot Engine...")
        
        # Path to the bot
        bot_dir = os.path.join(os.path.dirname(__file__), "..", "..", "..")
        bot_script = os.path.join(bot_dir, "linkedin_apply.py")
        
        # Get credentials and profile data
        email = session.get("linkedin_email", "")
        password = session.get("linkedin_password", "")
        
        # Get profile from DB again to ensure we have full data
        profile_json = "{}"
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(Profile).where(Profile.id == profile_id))
            profile = result.scalar_one_or_none()
            
            if profile:
                # Create a dict that matches what the script expects
                profile_dict = {
                    "name": profile.name,
                    "personal_info": profile.personal_info if isinstance(profile.personal_info, dict) else json.loads(profile.personal_info or "{}"),
                    "experience": profile.experience if isinstance(profile.experience, list) else json.loads(profile.experience or "[]"),
                    "education": profile.education if isinstance(profile.education, list) else json.loads(profile.education or "[]"),
                    "skills": profile.skills if isinstance(profile.skills, list) else json.loads(profile.skills or "[]"),
                    "target_roles": profile.target_roles if isinstance(profile.target_roles, list) else json.loads(profile.target_roles or "[]"),
                    "preferred_locations": profile.preferred_locations if isinstance(profile.preferred_locations, list) else json.loads(profile.preferred_locations or "[]"),
                    "workplace_types": profile.workplace_types if isinstance(profile.workplace_types, list) else json.loads(profile.workplace_types or "[]"),
                    "resume_pdf_path": profile.resume_pdf_path,
                }
                profile_json = json.dumps(profile_dict)
        
        # Ensure we are in the bot directory for config imports to work
        # Set PYTHONPATH so the script can find the 'app' package
        env = os.environ.copy()
        env["PYTHONPATH"] = bot_dir
        
        process = subprocess.Popen(
            [sys.executable, bot_script, email, password, profile_json],
            cwd=bot_dir,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            universal_newlines=True
        )

        for line in process.stdout:
            if session.get("status") == "stopped":
                process.terminate()
                break

            clean_line = line.strip()
            if clean_line:
                # Avoid logging the same line multiple times if it's the last one
                if session.get("message") != clean_line:
                    log(clean_line)

                # Track critical errors to update session status
                if "[CRITICAL ERROR]" in clean_line or "[ERROR]" in clean_line:
                    session["status"] = "error"
                    session["error"] = clean_line

                # Simple heuristic to track applied count from logs
                if "Applied Successfully!" in clean_line:
                    session["applied_count"] = session.get("applied_count", 0) + 1

        process.wait()

        if session.get("status") not in ["stopped", "error"]:
            if process.returncode != 0:
                session["status"] = "error"
                session["error"] = f"Process exited with code {process.returncode}"
                log(f"All done! Process finished with code {process.returncode}")
            else:
                session["status"] = "completed"
                log(f"All done! Process finished with code {process.returncode}")

    except Exception as e:
        tb = traceback.format_exc()
        err_msg = str(e)
        print(f"[LinkedInBot CRASH]\n{tb}", file=sys.stderr, flush=True)
        session["status"] = "error"
        session["error"] = err_msg
        log(f"Error: {err_msg[:120]}")
