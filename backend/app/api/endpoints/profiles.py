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

    # Convert to response format with parsed JSON
    responses = []
    for p in profiles:
        responses.append(ProfileResponse(
            id=p.id,
            tenant_id=p.tenant_id,
            name=p.name,
            is_default=p.is_default,
            personal_info=p.get_personal_info(),
            experience=p.get_experience(),
            education=p.get_education(),
            skills=p.get_skills(),
            certifications=json.loads(p.certifications) if p.certifications else [],
            resume_variants=json.loads(p.resume_variants) if p.resume_variants else {},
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
        personal_info=p.get_personal_info(),
        experience=p.get_experience(),
        education=p.get_education(),
        skills=p.get_skills(),
        certifications=json.loads(p.certifications) if p.certifications else [],
        resume_variants=json.loads(p.resume_variants) if p.resume_variants else {},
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
        personal_info=json.dumps(request.personal_info.model_dump()),
        experience=json.dumps([e.model_dump() for e in request.experience]),
        education=json.dumps([e.model_dump() for e in request.education]),
        skills=json.dumps(request.skills),
        certifications=json.dumps(request.certifications),
    )
    db.add(profile)
    await db.commit()
    await db.refresh(profile)

    return ProfileResponse(
        id=profile.id,
        tenant_id=profile.tenant_id,
        name=profile.name,
        is_default=profile.is_default,
        personal_info=profile.get_personal_info(),
        experience=profile.get_experience(),
        education=profile.get_education(),
        skills=profile.get_skills(),
        certifications=json.loads(profile.certifications) if profile.certifications else [],
        resume_variants={},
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
            if key == "personal_info":
                setattr(p, key, json.dumps(value))
            elif key in ["experience", "education", "skills", "certifications"]:
                setattr(p, key, json.dumps(value))
            else:
                setattr(p, key, value)

    await db.commit()
    await db.refresh(p)

    return ProfileResponse(
        id=p.id,
        tenant_id=p.tenant_id,
        name=p.name,
        is_default=p.is_default,
        personal_info=p.get_personal_info(),
        experience=p.get_experience(),
        education=p.get_education(),
        skills=p.get_skills(),
        certifications=json.loads(p.certifications) if p.certifications else [],
        resume_variants=json.loads(p.resume_variants) if p.resume_variants else {},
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
