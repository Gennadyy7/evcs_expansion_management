from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.schemas.base import TimestampedResponse
from app.features.pm.constants import ProjectStatus, ProjectType

_CODE_PATTERN = r'^[A-Z0-9_-]+$'


class ProjectBase(BaseModel):
    site_id: UUID = Field(
        ...,
        description='Reference to the site being developed',
    )
    project_code: str = Field(
        ...,
        min_length=1,
        max_length=50,
        pattern=_CODE_PATTERN,
        description='Unique project code (e.g., "PRJ-2024-001")',
    )
    project_type: ProjectType = Field(
        default=ProjectType.NEW_BUILD,
        description='Project type',
    )
    name_ru: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description='Project name in Russian',
    )
    project_manager_user_id: str | None = Field(
        None,
        max_length=255,
        description='IAM user ID of the project manager',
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
        description='Current forecasted finish date (for delay tracking)',
    )
    actual_finish: date | None = Field(
        None,
        description='Actual finish date',
    )
    status: ProjectStatus = Field(
        default=ProjectStatus.PLANNED,
        description='Project status',
    )


class ProjectCreate(ProjectBase):
    model_config = ConfigDict(extra='forbid')


class ProjectUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')

    site_id: UUID | None = Field(
        None,
        description='New reference to the site being developed',
    )
    project_code: str | None = Field(
        None,
        min_length=1,
        max_length=50,
        pattern=_CODE_PATTERN,
        description='New unique project code',
    )
    project_type: ProjectType | None = Field(
        None,
        description='New project type',
    )
    name_ru: str | None = Field(
        None,
        min_length=1,
        max_length=500,
        description='New project name in Russian',
    )
    project_manager_user_id: str | None = Field(
        None,
        max_length=255,
        description='New IAM user ID of the project manager (null to clear)',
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
    actual_finish: date | None = Field(
        None,
        description='New actual finish date (null to clear)',
    )
    status: ProjectStatus | None = Field(
        None,
        description='New project status',
    )


class ProjectResponse(ProjectBase, TimestampedResponse):
    project_id: UUID = Field(
        ...,
        description='Unique project identifier',
    )
