from datetime import date
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from app.core.schemas.base import TimestampedResponse
from app.features.pm.constants import StageExecutionStatus


class StageExecutionBase(BaseModel):
    project_id: UUID = Field(
        ...,
        description='Reference to the project',
    )
    stage_no: int = Field(
        ...,
        ge=0,
        description='Stage number (0-13), must exist in the project stage dictionary',
    )
    status: StageExecutionStatus = Field(
        default=StageExecutionStatus.NOT_STARTED,
        description='Stage status',
    )
    baseline_start: date | None = Field(
        None,
        description='Baseline planned start date',
    )
    baseline_finish: date | None = Field(
        None,
        description='Baseline planned finish date',
    )
    forecast_finish: date | None = Field(
        None,
        description='Current forecasted finish date',
    )
    actual_start: date | None = Field(
        None,
        description='Actual start date',
    )
    actual_finish: date | None = Field(
        None,
        description='Actual finish date',
    )
    responsible_organization_id: UUID | None = Field(
        None,
        description='Responsible organization for this stage',
    )
    gate_approved_at: AwareDatetime | None = Field(
        None,
        description='Timestamp when gate was approved (timezone-aware, UTC recommended)',
    )
    gate_approved_by: str | None = Field(
        None,
        max_length=255,
        description='User ID who approved the gate',
    )
    comments: str | None = Field(
        None,
        max_length=1000,
        description='Comments or notes for this stage',
    )


class StageExecutionCreate(StageExecutionBase):
    model_config = ConfigDict(extra='forbid')


class StageExecutionUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')

    project_id: UUID | None = Field(
        None,
        description='New reference to the project',
    )
    stage_no: int | None = Field(
        None,
        ge=0,
        description='New stage number (must exist in the project stage dictionary)',
    )
    status: StageExecutionStatus | None = Field(
        None,
        description='New stage status',
    )
    baseline_start: date | None = Field(
        None,
        description='New baseline planned start date (null to clear)',
    )
    baseline_finish: date | None = Field(
        None,
        description='New baseline planned finish date (null to clear)',
    )
    forecast_finish: date | None = Field(
        None,
        description='New current forecasted finish date (null to clear)',
    )
    actual_start: date | None = Field(
        None,
        description='New actual start date (null to clear)',
    )
    actual_finish: date | None = Field(
        None,
        description='New actual finish date (null to clear)',
    )
    responsible_organization_id: UUID | None = Field(
        None,
        description='New responsible organization for this stage (null to clear)',
    )
    gate_approved_at: AwareDatetime | None = Field(
        None,
        description='New gate approval timestamp (null to clear)',
    )
    gate_approved_by: str | None = Field(
        None,
        max_length=255,
        description='New user ID who approved the gate (null to clear)',
    )
    comments: str | None = Field(
        None,
        max_length=1000,
        description='New comments or notes for this stage (null to clear)',
    )


class StageExecutionResponse(StageExecutionBase, TimestampedResponse):
    stage_execution_id: UUID = Field(
        ...,
        description='Unique stage execution identifier',
    )
