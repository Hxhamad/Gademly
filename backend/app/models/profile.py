import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, Boolean, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    tenant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tenants.id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    personal_info: Mapped[dict] = mapped_column(JSON, default=dict)
    experience: Mapped[list] = mapped_column(JSON, default=list)
    education: Mapped[list] = mapped_column(JSON, default=list)
    skills: Mapped[list] = mapped_column(JSON, default=list)
    certifications: Mapped[list] = mapped_column(JSON, default=list)

    # Job Preference Fields
    target_roles: Mapped[list] = mapped_column(JSON, default=list)  # e.g., ["Teacher", "Lecturer"]
    preferred_locations: Mapped[list] = mapped_column(JSON, default=list)  # e.g., ["Riyadh", "Jeddah"]
    workplace_types: Mapped[list] = mapped_column(JSON, default=list)  # e.g., ["remote", "hybrid", "onsite"]

    resume_variants: Mapped[dict] = mapped_column(JSON, default=dict)
    resume_pdf_path: Mapped[str | None] = mapped_column(String(500), nullable=True)

    linkedin_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    linkedin_password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    tenant = relationship("Tenant", back_populates="profiles")
    applications = relationship("Application", back_populates="profile")
    blueprints = relationship("Blueprint", back_populates="profile")
