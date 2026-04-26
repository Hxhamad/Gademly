import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.security import CurrentUser
from app.models import Profile
from app.schemas.profile import ProfileCreate, ProfileUpdate, ProfileResponse

router = APIRouter(prefix="/profiles", tags=["Profiles"])


@router.get("", response_model=list[ProfileResponse])
async def list_profiles(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Profile)
        .where(Profile.tenant_id == current_user.tenant_id)
        .where(Profile.is_active == True)
        .order_by(Profile.is_default.desc(), Profile.created_at.desc())
    )
    profiles = result.scalars().all()

    # SQLAlchemy JSON column returns dict/list automatically
    responses = []
    for p in profiles:
        responses.append(ProfileResponse(
            id=p.id,
            tenant_id=p.tenant_id,
            name=p.name,
            is_default=p.is_default,
            personal_info=p.personal_info if isinstance(p.personal_info, dict) else json.loads(p.personal_info or "{}"),
            experience=p.experience if isinstance(p.experience, list) else json.loads(p.experience or "[]"),
            education=p.education if isinstance(p.education, list) else json.loads(p.education or "[]"),
            skills=p.skills if isinstance(p.skills, list) else json.loads(p.skills or "[]"),
            certifications=p.certifications if isinstance(p.certifications, list) else json.loads(p.certifications or "[]"),
            target_roles=p.target_roles if isinstance(p.target_roles, list) else json.loads(p.target_roles or "[]"),
            preferred_locations=p.preferred_locations if isinstance(p.preferred_locations, list) else json.loads(p.preferred_locations or "[]"),
            workplace_types=p.workplace_types if isinstance(p.workplace_types, list) else json.loads(p.workplace_types or "[]"),
            resume_variants=p.resume_variants if isinstance(p.resume_variants, dict) else json.loads(p.resume_variants or "{}"),
            resume_pdf_path=p.resume_pdf_path,
            is_active=p.is_active,
            created_at=p.created_at,
            updated_at=p.updated_at,
        ))
    return responses


@router.get("/{profile_id}", response_model=ProfileResponse)
async def get_profile(
    profile_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Profile)
        .where(Profile.id == profile_id, Profile.tenant_id == current_user.tenant_id)
    )
    p = result.scalar_one_or_none()

    if not p:
        raise HTTPException(status_code=404, detail="Profile not found")

    return ProfileResponse(
        id=p.id,
        tenant_id=p.tenant_id,
        name=p.name,
        is_default=p.is_default,
        personal_info=p.personal_info if isinstance(p.personal_info, dict) else json.loads(p.personal_info or "{}"),
        experience=p.experience if isinstance(p.experience, list) else json.loads(p.experience or "[]"),
        education=p.education if isinstance(p.education, list) else json.loads(p.education or "[]"),
        skills=p.skills if isinstance(p.skills, list) else json.loads(p.skills or "[]"),
        certifications=p.certifications if isinstance(p.certifications, list) else json.loads(p.certifications or "[]"),
        target_roles=p.target_roles if isinstance(p.target_roles, list) else json.loads(p.target_roles or "[]"),
        preferred_locations=p.preferred_locations if isinstance(p.preferred_locations, list) else json.loads(p.preferred_locations or "[]"),
        workplace_types=p.workplace_types if isinstance(p.workplace_types, list) else json.loads(p.workplace_types or "[]"),
        resume_variants=p.resume_variants if isinstance(p.resume_variants, dict) else json.loads(p.resume_variants or "{}"),
        resume_pdf_path=p.resume_pdf_path,
        is_active=p.is_active,
        created_at=p.created_at,
        updated_at=p.updated_at,
    )


@router.post("", response_model=ProfileResponse, status_code=status.HTTP_201_CREATED)
async def create_profile(
    request: ProfileCreate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    # Check if this should be the default profile
    if request.is_default:
        result = await db.execute(
            select(Profile)
            .where(Profile.tenant_id == current_user.tenant_id, Profile.is_default == True)
        )
        for existing in result.scalars():
            existing.is_default = False

    profile = Profile(
        tenant_id=current_user.tenant_id,
        name=request.name,
        is_default=request.is_default,
        personal_info=request.personal_info.model_dump(),
        experience=[e.model_dump() for e in request.experience],
        education=[e.model_dump() for e in request.education],
        skills=request.skills,
        certifications=request.certifications,
        target_roles=request.target_roles,
        preferred_locations=request.preferred_locations,
        workplace_types=request.workplace_types,
        resume_pdf_path=request.resume_pdf_path,
        linkedin_email=request.linkedin_email,
        linkedin_password_hash=request.linkedin_password_hash,
    )
    db.add(profile)
    await db.commit()
    await db.refresh(profile)

    return ProfileResponse(
        id=profile.id,
        tenant_id=profile.tenant_id,
        name=profile.name,
        is_default=profile.is_default,
        personal_info=profile.personal_info if isinstance(profile.personal_info, dict) else json.loads(profile.personal_info or "{}"),
        experience=profile.experience if isinstance(profile.experience, list) else json.loads(profile.experience or "[]"),
        education=profile.education if isinstance(profile.education, list) else json.loads(profile.education or "[]"),
        skills=profile.skills if isinstance(profile.skills, list) else json.loads(profile.skills or "[]"),
        certifications=profile.certifications if isinstance(profile.certifications, list) else json.loads(profile.certifications or "[]"),
        target_roles=profile.target_roles if isinstance(profile.target_roles, list) else json.loads(profile.target_roles or "[]"),
        preferred_locations=profile.preferred_locations if isinstance(profile.preferred_locations, list) else json.loads(profile.preferred_locations or "[]"),
        workplace_types=profile.workplace_types if isinstance(profile.workplace_types, list) else json.loads(profile.workplace_types or "[]"),
        resume_variants={},
        resume_pdf_path=profile.resume_pdf_path,
        is_active=profile.is_active,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


@router.patch("/{profile_id}", response_model=ProfileResponse)
async def update_profile(
    profile_id: str,
    request: ProfileUpdate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Profile)
        .where(Profile.id == profile_id, Profile.tenant_id == current_user.tenant_id)
    )
    p = result.scalar_one_or_none()

    if not p:
        raise HTTPException(status_code=404, detail="Profile not found")

    # Handle default switching
    if request.is_default and not p.is_default:
        result = await db.execute(
            select(Profile)
            .where(Profile.tenant_id == current_user.tenant_id, Profile.is_default == True)
        )
        for existing in result.scalars():
            existing.is_default = False

    update_data = request.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        if value is not None:
            if key in ["personal_info", "experience", "education", "skills", "certifications", "target_roles", "preferred_locations", "workplace_types"]:
                # Ensure we handle pydantic models in lists/dicts
                if hasattr(value, "model_dump"):
                    setattr(p, key, value.model_dump())
                elif isinstance(value, list):
                    setattr(p, key, [v.model_dump() if hasattr(v, "model_dump") else v for v in value])
                else:
                    setattr(p, key, value)
            else:
                setattr(p, key, value)

    await db.commit()
    await db.refresh(p)

    return ProfileResponse(
        id=p.id,
        tenant_id=p.tenant_id,
        name=p.name,
        is_default=p.is_default,
        personal_info=p.personal_info if isinstance(p.personal_info, dict) else json.loads(p.personal_info or "{}"),
        experience=p.experience if isinstance(p.experience, list) else json.loads(p.experience or "[]"),
        education=p.education if isinstance(p.education, list) else json.loads(p.education or "[]"),
        skills=p.skills if isinstance(p.skills, list) else json.loads(p.skills or "[]"),
        certifications=p.certifications if isinstance(p.certifications, list) else json.loads(p.certifications or "[]"),
        target_roles=p.target_roles if isinstance(p.target_roles, list) else json.loads(p.target_roles or "[]"),
        preferred_locations=p.preferred_locations if isinstance(p.preferred_locations, list) else json.loads(p.preferred_locations or "[]"),
        workplace_types=p.workplace_types if isinstance(p.workplace_types, list) else json.loads(p.workplace_types or "[]"),
        resume_variants=p.resume_variants if isinstance(p.resume_variants, dict) else json.loads(p.resume_variants or "{}"),
        resume_pdf_path=p.resume_pdf_path,
        is_active=p.is_active,
        created_at=p.created_at,
        updated_at=p.updated_at,
    )


@router.delete("/{profile_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_profile(
    profile_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Profile)
        .where(Profile.id == profile_id, Profile.tenant_id == current_user.tenant_id)
    )
    p = result.scalar_one_or_none()

    if not p:
        raise HTTPException(status_code=404, detail="Profile not found")

    p.is_active = False
    await db.commit()
