import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, Boolean, Integer, ForeignKey, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from enum import Enum
from app.core.database import Base


class BlueprintStatus(str, Enum):
    DRAFT = "draft"
    VALIDATING = "validating"
    ACTIVE = "active"
    DEPRECATED = "deprecated"


class Blueprint(Base):
    """
    Deterministic Execution Blueprint for job application forms.
    Generated once per job platform/form type, then executed without LLM calls.
    """
    __tablename__ = "blueprints"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True
    )
    profile_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id"), nullable=True
    )

    # Platform identification
    platform: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    platform_url_pattern: Mapped[str] = mapped_column(String(500), nullable=False)

    # Blueprint metadata
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[BlueprintStatus] = mapped_column(
        SQLEnum(BlueprintStatus), default=BlueprintStatus.DRAFT
    )

    # Execution Blueprint (JSONB) - The compiled deterministic steps
    execution_plan: Mapped[dict] = mapped_column(JSONB, default=dict)

    # Validation state
    is_validated: Mapped[bool] = mapped_column(Boolean, default=False)
    validation_errors: Mapped[list | None] = mapped_column(JSONB, default=list)
    last_validated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Usage stats
    execution_count: Mapped[int] = mapped_column(Integer, default=0)
    success_count: Mapped[int] = mapped_column(Integer, default=0)
    failure_count: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    tenant = relationship("Tenant", lazy="selectin")
    profile = relationship("Profile", back_populates="blueprints")
    steps = relationship("BlueprintStep", back_populates="blueprint", lazy="selectin")


class BlueprintStep(Base):
    """
    Individual steps in an execution blueprint.
    Each step maps a selector/action to a data source.
    """
    __tablename__ = "blueprint_steps"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    blueprint_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("blueprints.id", ondelete="CASCADE"), nullable=False
    )
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    step_type: Mapped[str] = mapped_column(String(50), nullable=False)
    selector: Mapped[dict] = mapped_column(JSONB, default=dict)
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    data_source: Mapped[str] = mapped_column(String(100), nullable=True)
    data_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    delay_ms: Mapped[int] = mapped_column(Integer, default=0)
    required: Mapped[bool] = mapped_column(Boolean, default=True)
    fallback_action: Mapped[str | None] = mapped_column(String(100), nullable=True)
    step_metadata: Mapped[dict | None] = mapped_column(JSONB, default=dict)

    # Relationships
    blueprint = relationship("Blueprint", back_populates="steps")
