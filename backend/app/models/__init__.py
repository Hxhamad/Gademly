import uuid
import json
from datetime import datetime
from sqlalchemy import String, DateTime, Boolean, Integer, ForeignKey, Text, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import Any
from app.core.database import Base


def uuid_default():
    return uuid.uuid4()


def to_json(value: Any) -> str:
    return json.dumps(value) if value is not None else "{}"


def from_json(value: str) -> Any:
    return json.loads(value) if value else {}


class Tenant(Base):
    __tablename__ = "tenants"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    plan: Mapped[str] = mapped_column(String(50), default="free")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    users = relationship("User", back_populates="tenant", lazy="selectin")
    profiles = relationship("Profile", back_populates="tenant", lazy="selectin")
    applications = relationship("Application", back_populates="tenant", lazy="selectin")


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False)
    preferences: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    tenant = relationship("Tenant", back_populates="users")


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    personal_info: Mapped[str] = mapped_column(Text, default="{}")
    experience: Mapped[str] = mapped_column(Text, default="[]")
    education: Mapped[str] = mapped_column(Text, default="[]")
    skills: Mapped[str] = mapped_column(Text, default="[]")
    certifications: Mapped[str] = mapped_column(Text, default="[]")
    resume_variants: Mapped[str] = mapped_column(Text, default="{}")

    linkedin_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    linkedin_password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    tenant = relationship("Tenant", back_populates="profiles")
    applications = relationship("Application", back_populates="profile")
    blueprints = relationship("Blueprint", back_populates="profile")

    # Helper methods for JSON fields
    def get_personal_info(self) -> dict:
        return json.loads(self.personal_info) if self.personal_info else {}

    def set_personal_info(self, value: dict):
        self.personal_info = json.dumps(value)

    def get_experience(self) -> list:
        return json.loads(self.experience) if self.experience else []

    def set_experience(self, value: list):
        self.experience = json.dumps(value)

    def get_education(self) -> list:
        return json.loads(self.education) if self.education else []

    def set_education(self, value: list):
        self.education = json.dumps(value)

    def get_skills(self) -> list:
        return json.loads(self.skills) if self.skills else []

    def set_skills(self, value: list):
        self.skills = json.dumps(value)


class BlueprintStatus(str):
    DRAFT = "draft"
    VALIDATING = "validating"
    ACTIVE = "active"
    DEPRECATED = "deprecated"


class Blueprint(Base):
    __tablename__ = "blueprints"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False, index=True)
    profile_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("profiles.id"), nullable=True)

    platform: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    platform_url_pattern: Mapped[str] = mapped_column(String(500), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(20), default=BlueprintStatus.DRAFT)

    execution_plan: Mapped[str] = mapped_column(Text, default="{}")

    is_validated: Mapped[bool] = mapped_column(Boolean, default=False)
    validation_errors: Mapped[str] = mapped_column(Text, default="[]")
    last_validated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    execution_count: Mapped[int] = mapped_column(Integer, default=0)
    success_count: Mapped[int] = mapped_column(Integer, default=0)
    failure_count: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    tenant = relationship("Tenant", lazy="selectin")
    profile = relationship("Profile", back_populates="blueprints")

    def get_execution_plan(self) -> dict:
        return json.loads(self.execution_plan) if self.execution_plan else {}

    def set_execution_plan(self, value: dict):
        self.execution_plan = json.dumps(value)


class ApplicationStatus(str):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    FAILED = "failed"
    SKIPPED = "skipped"


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False, index=True)
    profile_id: Mapped[str] = mapped_column(String(36), ForeignKey("profiles.id"), nullable=False)
    job_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    blueprint_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    status: Mapped[str] = mapped_column(String(20), default=ApplicationStatus.PENDING)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_screenshot_path: Mapped[str | None] = mapped_column(String(500), nullable=True)

    external_application_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    application_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    resume_used: Mapped[str | None] = mapped_column(String(255), nullable=True)
    questions_answered: Mapped[str] = mapped_column(Text, default="[]")

    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    execution_duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    captcha_solved: Mapped[bool] = mapped_column(Boolean, default=False)
    captcha_attempts: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    tenant = relationship("Tenant", back_populates="applications")
    profile = relationship("Profile", back_populates="applications")


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False, index=True)

    external_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    platform: Mapped[str] = mapped_column(String(100), nullable=False, index=True)

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    company: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    location: Mapped[str | None] = mapped_column(String(500), nullable=True)
    work_style: Mapped[str | None] = mapped_column(String(50), nullable=True)
    job_url: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    salary_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    salary_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    currency: Mapped[str | None] = mapped_column(String(10), nullable=True)
    experience_required: Mapped[int | None] = mapped_column(Integer, nullable=True)
    skills: Mapped[str] = mapped_column(Text, default="[]")

    hr_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    hr_link: Mapped[str | None] = mapped_column(Text, nullable=True)

    posted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    discovered_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    tenant = relationship("Tenant", lazy="selectin")

    def get_skills(self) -> list:
        return json.loads(self.skills) if self.skills else []
