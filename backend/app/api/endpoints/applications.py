from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.security import CurrentUser
from app.models import Application

router = APIRouter(prefix="/applications", tags=["Applications"])


@router.get("", response_model=list[dict])
async def list_applications(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    status: str | None = None,
):
    """List all applications for the current tenant."""
    query = select(Application).where(Application.tenant_id == current_user.tenant_id)

    if status:
        query = query.where(Application.status == status)

    result = await db.execute(query.order_by(Application.created_at.desc()))
    applications = result.scalars().all()

    return [
        {
            "id": app.id,
            "tenant_id": app.tenant_id,
            "profile_id": app.profile_id,
            "job_id": app.job_id,
            "blueprint_id": app.blueprint_id,
            "status": app.status,
            "error_message": app.error_message,
            "application_url": app.application_url,
            "resume_used": app.resume_used,
            "created_at": app.created_at.isoformat() if app.created_at else None,
            "updated_at": app.updated_at.isoformat() if app.updated_at else None,
        }
        for app in applications
    ]


@router.get("/{application_id}", response_model=dict)
async def get_application(
    application_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Get a specific application by ID."""
    result = await db.execute(
        select(Application)
        .where(Application.id == application_id, Application.tenant_id == current_user.tenant_id)
    )
    app = result.scalar_one_or_none()

    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    return {
        "id": app.id,
        "tenant_id": app.tenant_id,
        "profile_id": app.profile_id,
        "job_id": app.job_id,
        "blueprint_id": app.blueprint_id,
        "status": app.status,
        "error_message": app.error_message,
        "application_url": app.application_url,
        "resume_used": app.resume_used,
        "created_at": app.created_at.isoformat() if app.created_at else None,
        "updated_at": app.updated_at.isoformat() if app.updated_at else None,
    }
