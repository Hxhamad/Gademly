from datetime import datetime
from pydantic import BaseModel, ConfigDict


class PersonalInfo(BaseModel):
    first_name: str
    middle_name: str | None = None
    last_name: str
    email: str
    phone: str | None = None
    current_city: str | None = None
    state: str | None = None
    country: str | None = None
    zipcode: str | None = None


class Experience(BaseModel):
    title: str
    company: str
    location: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    description: str | None = None
    currently_working: bool = False


class Education(BaseModel):
    institution: str
    degree: str | None = None
    field_of_study: str | None = None
    graduation_year: str | None = None


class ProfileBase(BaseModel):
    name: str
    is_default: bool = False


class ProfileCreate(ProfileBase):
    personal_info: PersonalInfo
    experience: list[Experience] = []
    education: list[Education] = []
    skills: list[str] = []
    certifications: list[str] = []
    target_roles: list[str] = []
    preferred_locations: list[str] = []
    workplace_types: list[str] = []
    resume_pdf_path: str | None = None
    linkedin_email: str | None = None
    linkedin_password_hash: str | None = None


class ProfileUpdate(BaseModel):
    name: str | None = None
    is_default: bool | None = None
    is_active: bool | None = None
    personal_info: PersonalInfo | None = None
    experience: list[Experience] | None = None
    education: list[Education] | None = None
    skills: list[str] | None = None
    certifications: list[str] | None = None
    target_roles: list[str] | None = None
    preferred_locations: list[str] | None = None
    workplace_types: list[str] | None = None
    resume_pdf_path: str | None = None
    linkedin_email: str | None = None
    linkedin_password_hash: str | None = None


class ProfileResponse(ProfileBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    tenant_id: str
    personal_info: dict
    experience: list
    education: list
    skills: list
    certifications: list
    target_roles: list
    preferred_locations: list
    workplace_types: list
    resume_variants: dict
    resume_pdf_path: str | None = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
