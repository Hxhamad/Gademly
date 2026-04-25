"""
Profile Mapper – translates Gademly Profile DB data into a flat dict
that the form handler can use to answer LinkedIn Easy Apply questions.

Mirrors the fields from Auto_job_applier_linkedIn/config/personals.py
and config/questions.py, but sources them from the Gademly Profile model.
"""

from __future__ import annotations
import json
from typing import Any


def build_profile_answers(profile_row: Any) -> dict[str, str]:
    """
    Accepts a Gademly Profile SQLAlchemy row and returns a normalised
    answer dictionary keyed by question-topic.
    """
    info: dict = {}
    try:
        info = json.loads(profile_row.personal_info) if profile_row.personal_info else {}
    except (json.JSONDecodeError, TypeError):
        info = {}

    experience: list[dict] = []
    try:
        experience = json.loads(profile_row.experience) if profile_row.experience else []
    except (json.JSONDecodeError, TypeError):
        experience = []

    education: list[dict] = []
    try:
        education = json.loads(profile_row.education) if profile_row.education else []
    except (json.JSONDecodeError, TypeError):
        education = []

    skills: list[str] = []
    try:
        skills = json.loads(profile_row.skills) if profile_row.skills else []
    except (json.JSONDecodeError, TypeError):
        skills = []

    first_name = (info.get("first_name") or "").strip()
    middle_name = (info.get("middle_name") or "").strip()
    last_name = (info.get("last_name") or "").strip()
    full_name = f"{first_name} {middle_name} {last_name}".replace("  ", " ").strip()

    phone = (info.get("phone") or "").strip()
    email = (info.get("email") or "").strip()
    city = (info.get("current_city") or "").strip()
    state = (info.get("state") or "").strip()
    country = (info.get("country") or "").strip()
    zipcode = (info.get("zipcode") or "").strip()
    street = (info.get("street") or "").strip()

    # Calculate years of experience from work history
    years_of_experience = str(len(experience)) if experience else "1"

    # Most recent employer
    recent_employer = ""
    if experience:
        recent = experience[0]
        recent_employer = recent.get("company", "")

    # Highest education
    highest_degree = ""
    if education:
        highest_degree = education[0].get("degree", "")

    return {
        "first_name": first_name,
        "middle_name": middle_name,
        "last_name": last_name,
        "full_name": full_name,
        "phone_number": phone,
        "email": email,
        "current_city": city,
        "state": state,
        "country": country,
        "zipcode": zipcode,
        "street": street,
        "years_of_experience": years_of_experience,
        "recent_employer": recent_employer,
        "highest_degree": highest_degree,
        "skills": ", ".join(skills) if skills else "",
        # Default answers for common EEO / legal questions
        "require_visa": "No",
        "us_citizenship": "Non-citizen seeking work authorization",
        "gender": "Decline",
        "ethnicity": "Decline",
        "disability_status": "Decline",
        "veteran_status": "Decline",
        "website": "",
        "linkedIn": "",
        "linkedin_headline": "",
        "linkedin_summary": "",
        "cover_letter": "",
        "desired_salary": "0",
        "current_ctc": "0",
        "notice_period": "0",
        "confidence_level": "8",
    }
