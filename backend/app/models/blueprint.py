import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, Boolean, Integer, ForeignKey, Enum as SQLEnum, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from enum import Enum
from app.core.database import Base


class BlueprintStatus(str, Enum):
    DRAFT = "draft"
    VALIDATING = "validating"
    ACTIVE = "active"
    DEPRECATED = "deprecated"


class Blueprint(Base):
    __tablename__ = "blueprints"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tenants.id"), nullable=False, index=True
    )
    profile_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("profiles.id"), nullable=True
    )

    platform: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    platform_url_pattern: Mapped[str] = mapped_column(String(500), nullable=False)

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[BlueprintStatus] = mapped_column(
        SQLEnum(BlueprintStatus), default=BlueprintStatus.DRAFT
    )

    execution_plan: Mapped[dict] = mapped_column(JSON, default=dict)

    is_validated: Mapped[bool] = mapped_column(Boolean, default=False)
    validation_errors: Mapped[list | None] = mapped_column(JSON, default=list)
    last_validated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    execution_count: Mapped[int] = mapped_column(Integer, default=0)
    success_count: Mapped[int] = mapped_column(Integer, default=0)
    failure_count: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    def get_execution_plan(self) -> dict:
        """Helper to get execution plan as a dict, handling string/JSON parsing if needed."""
        if not self.execution_plan:
            return {}
        if isinstance(self.execution_plan, dict):
            return self.execution_plan
        try:
            import json
            return json.loads(self.execution_plan)
        except (json.JSONDecodeError, TypeError):
            return {}

    tenant = relationship("Tenant", lazy="selectin")
    profile = relationship("Profile", back_populates="blueprints")
    steps = relationship("BlueprintStep", back_populates="blueprint", lazy="selectin")


class BlueprintStep(Base):
    __tablename__ = "blueprint_steps"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    blueprint_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("blueprints.id", ondelete="CASCADE"), nullable=False
    )
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    step_type: Mapped[str] = mapped_column(String(50), nullable=False)
    selector: Mapped[dict] = mapped_column(JSON, default=dict)
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    data_source: Mapped[str] = mapped_column(String(100), nullable=True)
    data_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    delay_ms: Mapped[int] = mapped_column(Integer, default=0)
    required: Mapped[bool] = mapped_column(Boolean, default=True)
    fallback_action: Mapped[str | None] = mapped_column(String(100), nullable=True)
    step_metadata: Mapped[dict | None] = mapped_column(JSON, default=dict)

    blueprint = relationship("Blueprint", back_populates="steps")
