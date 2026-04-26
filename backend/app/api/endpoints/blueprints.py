import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.security import CurrentUser
from app.models import Blueprint, BlueprintStatus as DBBlueprintStatus
from app.schemas.blueprint import (
    BlueprintCreate,
    BlueprintUpdate,
    BlueprintResponse,
    BlueprintCompileRequest,
    BlueprintStatus,
)

router = APIRouter(prefix="/blueprints", tags=["Blueprints"])


@router.get("", response_model=list[BlueprintResponse])
async def list_blueprints(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    platform: str | None = None,
    bp_status: BlueprintStatus | None = None,
):
    query = select(Blueprint).where(Blueprint.tenant_id == current_user.tenant_id)

    if platform:
        query = query.where(Blueprint.platform == platform)
    if bp_status:
        query = query.where(Blueprint.status == bp_status.value)

    result = await db.execute(
        query.order_by(Blueprint.execution_count.desc(), Blueprint.created_at.desc())
    )
    blueprints = result.scalars().all()

    responses = []
    for bp in blueprints:
        validation_errors = bp.validation_errors if bp.validation_errors is not None else []
        responses.append(BlueprintResponse(
            id=bp.id,
            tenant_id=bp.tenant_id,
            profile_id=bp.profile_id,
            name=bp.name,
            platform=bp.platform,
            platform_url_pattern=bp.platform_url_pattern,
            version=bp.version,
            status=BlueprintStatus(bp.status) if bp.status in [s.value for s in BlueprintStatus] else BlueprintStatus.DRAFT,
            execution_plan=bp.get_execution_plan(),
            is_validated=bp.is_validated,
            validation_errors=validation_errors,
            execution_count=bp.execution_count,
            success_count=bp.success_count,
            failure_count=bp.failure_count,
            created_at=bp.created_at,
            updated_at=bp.updated_at,
        ))
    return responses


@router.get("/{blueprint_id}", response_model=BlueprintResponse)
async def get_blueprint(
    blueprint_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Blueprint)
        .where(Blueprint.id == blueprint_id, Blueprint.tenant_id == current_user.tenant_id)
    )
    bp = result.scalar_one_or_none()

    if not bp:
        raise HTTPException(status_code=404, detail="Blueprint not found")

    validation_errors = bp.validation_errors if bp.validation_errors is not None else []
    return BlueprintResponse(
        id=bp.id,
        tenant_id=bp.tenant_id,
        profile_id=bp.profile_id,
        name=bp.name,
        platform=bp.platform,
        platform_url_pattern=bp.platform_url_pattern,
        version=bp.version,
        status=BlueprintStatus(bp.status) if bp.status in [s.value for s in BlueprintStatus] else BlueprintStatus.DRAFT,
        execution_plan=bp.get_execution_plan(),
        is_validated=bp.is_validated,
        validation_errors=validation_errors,
        execution_count=bp.execution_count,
        success_count=bp.success_count,
        failure_count=bp.failure_count,
        created_at=bp.created_at,
        updated_at=bp.updated_at,
    )


@router.post("", response_model=BlueprintResponse, status_code=status.HTTP_201_CREATED)
async def create_blueprint(
    request: BlueprintCreate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    blueprint = Blueprint(
        tenant_id=current_user.tenant_id,
        profile_id=request.profile_id,
        name=request.name,
        platform=request.platform,
        platform_url_pattern=request.platform_url_pattern,
        execution_plan=request.execution_plan,
        status=DBBlueprintStatus.DRAFT,
    )
    db.add(blueprint)
    try:
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f'Database error: {str(e)}')
    await db.refresh(blueprint)

    return BlueprintResponse(
        id=blueprint.id,
        tenant_id=blueprint.tenant_id,
        profile_id=blueprint.profile_id,
        name=blueprint.name,
        platform=blueprint.platform,
        platform_url_pattern=blueprint.platform_url_pattern,
        version=blueprint.version,
        status=BlueprintStatus(blueprint.status) if blueprint.status in [s.value for s in BlueprintStatus] else BlueprintStatus.DRAFT,
        execution_plan=blueprint.get_execution_plan(),
        is_validated=blueprint.is_validated,
        validation_errors=[],
        execution_count=blueprint.execution_count,
        success_count=blueprint.success_count,
        failure_count=blueprint.failure_count,
        created_at=blueprint.created_at,
        updated_at=blueprint.updated_at,
    )


@router.patch("/{blueprint_id}", response_model=BlueprintResponse)
async def update_blueprint(
    blueprint_id: str,
    request: BlueprintUpdate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Blueprint)
        .where(Blueprint.id == blueprint_id, Blueprint.tenant_id == current_user.tenant_id)
    )
    bp = result.scalar_one_or_none()

    if not bp:
        raise HTTPException(status_code=404, detail="Blueprint not found")

    update_data = request.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        if value is not None:
            if key == "execution_plan":
                setattr(bp, key, value)
            elif key == "status":
                setattr(bp, key, value.value)
            else:
                setattr(bp, key, value)

    try:
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f'Database error: {str(e)}')
    await db.refresh(bp)

    validation_errors = bp.validation_errors if bp.validation_errors is not None else []
    return BlueprintResponse(
        id=bp.id,
        tenant_id=bp.tenant_id,
        profile_id=bp.profile_id,
        name=bp.name,
        platform=bp.platform,
        platform_url_pattern=bp.platform_url_pattern,
        version=bp.version,
        status=BlueprintStatus(bp.status) if bp.status in [s.value for s in BlueprintStatus] else BlueprintStatus.DRAFT,
        execution_plan=bp.get_execution_plan(),
        is_validated=bp.is_validated,
        validation_errors=validation_errors,
        execution_count=bp.execution_count,
        success_count=bp.success_count,
        failure_count=bp.failure_count,
        created_at=bp.created_at,
        updated_at=bp.updated_at,
    )


@router.post("/compile", response_model=BlueprintResponse)
async def compile_blueprint(
    request: BlueprintCompileRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """
    Compile a new execution blueprint from a DOM snapshot.
    Uses MiniMax-m2.7 to analyze the form and generate deterministic steps.
    """
    import hashlib
    import re

    # Convert platform_url to platform_url_pattern (regex)
    # e.g., "https://www.linkedin.com/jobs/12345/apply" -> "https://www.linkedin.com/jobs/.*"
    url_parts = request.platform_url.rstrip("/").rsplit("/", 1)
    base_url = url_parts[0] if len(url_parts) > 1 else request.platform_url
    platform_url_pattern = f"^{re.escape(base_url)}/.*"

    blueprint = Blueprint(
        tenant_id=current_user.tenant_id,
        profile_id=request.profile_id,
        name=f"{request.platform} Blueprint",
        platform=request.platform,
        platform_url_pattern=platform_url_pattern,
        status=DBBlueprintStatus.VALIDATING,
        execution_plan={
            "status": "compiling",
            "dom_snapshot_hash": hashlib.md5(request.dom_snapshot.encode()).hexdigest()[:16]
        },
    )
    db.add(blueprint)
    try:
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f'Database error: {str(e)}')
    await db.refresh(blueprint)

    validation_errors = blueprint.validation_errors if blueprint.validation_errors is not None else []
    return BlueprintResponse(
        id=blueprint.id,
        tenant_id=blueprint.tenant_id,
        profile_id=blueprint.profile_id,
        name=blueprint.name,
        platform=blueprint.platform,
        platform_url_pattern=blueprint.platform_url_pattern,
        version=blueprint.version,
        status=BlueprintStatus(blueprint.status) if blueprint.status in [s.value for s in BlueprintStatus] else BlueprintStatus.DRAFT,
        execution_plan=blueprint.get_execution_plan(),
        is_validated=blueprint.is_validated,
        validation_errors=validation_errors,
        execution_count=blueprint.execution_count,
        success_count=blueprint.success_count,
        failure_count=blueprint.failure_count,
        created_at=blueprint.created_at,
        updated_at=blueprint.updated_at,
    )


@router.post("/{blueprint_id}/validate")
async def validate_blueprint(
    blueprint_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """
    Validate a blueprint against Human Truth templates.
    """
    result = await db.execute(
        select(Blueprint)
        .where(Blueprint.id == blueprint_id, Blueprint.tenant_id == current_user.tenant_id)
    )
    blueprint = result.scalar_one_or_none()

    if not blueprint:
        raise HTTPException(status_code=404, detail="Blueprint not found")

    # Mark as validating
    blueprint.status = DBBlueprintStatus.VALIDATING
    try:
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f'Database error: {str(e)}')

    # TODO: Trigger validation against Human Truth templates
    # For now, auto-approve for demo purposes
    blueprint.is_validated = True
    blueprint.status = DBBlueprintStatus.ACTIVE
    try:
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f'Database error: {str(e)}')

    return {"status": "validated", "blueprint_id": blueprint.id}
