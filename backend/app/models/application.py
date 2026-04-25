import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, Boolean, Integer, Text, Enum as SQLEnum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from enum import Enum
from app.core.database import Base


class ApplicationStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    FAILED = "failed"
    SKIPPED = "skipped"


class Application(Base):
    """
    Job application record with full audit trail.
    """
    __tablename__ = "applications"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True
    )
    profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id"), nullable=False
    )
    job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id"), nullable=True
    )
    blueprint_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("blueprints.id"), nullable=True
    )

    # Status tracking
    status: Mapped[ApplicationStatus] = mapped_column(
        SQLEnum(ApplicationStatus), default=ApplicationStatus.PENDING
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_screenshot_path: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Application data
    external_application_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    application_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    resume_used: Mapped[str | None] = mapped_column(String(255), nullable=True)
    questions_answered: Mapped[list | None] = mapped_column(JSONB, default=list)

    # Timing
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Execution metrics
    execution_duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    captcha_solved: Mapped[bool] = mapped_column(Boolean, default=False)
    captcha_attempts: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    tenant = relationship("Tenant", back_populates="applications")
    profile = relationship("Profile", back_populates="applications")
    job = relationship("Job", lazy="selectin")
    blueprint = relationship("Blueprint", lazy="selectin")
