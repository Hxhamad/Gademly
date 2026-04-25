from datetime import datetime
from pydantic import BaseModel, ConfigDict
from enum import Enum


class BlueprintStatus(str, Enum):
    DRAFT = "draft"
    VALIDATING = "validating"
    ACTIVE = "active"
    DEPRECATED = "deprecated"


class BlueprintStepBase(BaseModel):
    step_order: int
    step_type: str
    selector: dict
    action: str
    data_source: str | None = None
    data_path: str | None = None
    delay_ms: int = 0
    required: bool = True
    fallback_action: str | None = None
    step_metadata: dict | None = None


class BlueprintStepCreate(BlueprintStepBase):
    blueprint_id: str


class BlueprintStepResponse(BlueprintStepBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    blueprint_id: str


class BlueprintBase(BaseModel):
    name: str
    platform: str
    platform_url_pattern: str


class BlueprintCreate(BlueprintBase):
    profile_id: str | None = None
    execution_plan: dict = {}


class BlueprintCompileRequest(BaseModel):
    platform: str
    platform_url: str
    profile_id: str
    dom_snapshot: str


class BlueprintUpdate(BaseModel):
    name: str | None = None
    status: BlueprintStatus | None = None
    execution_plan: dict | None = None
    is_validated: bool | None = None


class BlueprintResponse(BlueprintBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    tenant_id: str
    profile_id: str | None
    version: int
    status: BlueprintStatus
    execution_plan: dict
    is_validated: bool
    validation_errors: list | None
    execution_count: int
    success_count: int
    failure_count: int
    created_at: datetime
    updated_at: datetime


class BlueprintExecuteRequest(BaseModel):
    job_url: str
    profile_id: str
    resume_variant: str | None = None
