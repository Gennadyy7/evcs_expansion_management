from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.schemas.base import TimestampedResponse
from app.features.core.constants import GridConnectionStatus


class GridConnectionBase(BaseModel):
    site_id: UUID = Field(
        ...,
        description='Reference to the site',
    )
    utility_id: UUID | None = Field(
        None,
        description='Reference to the utility organization',
    )
    application_no: str | None = Field(
        None,
        max_length=255,
        description='Grid connection application number',
    )
    technical_conditions_no: str | None = Field(
        None,
        max_length=255,
        description='Technical conditions number',
    )
    requested_power_kw: Decimal | None = Field(
        None,
        ge=0,
        description='Requested power capacity in kW',
    )
    contracted_power_kw: Decimal | None = Field(
        None,
        ge=0,
        description='Contracted power capacity in kW',
    )
    approved_power_kw: Decimal | None = Field(
        None,
        ge=0,
        description='Approved power capacity in kW',
    )
    planned_energization_date: date | None = Field(
        None,
        description='Planned date of energization',
    )
    actual_energization_date: date | None = Field(
        None,
        description='Actual date of energization',
    )
    status: GridConnectionStatus = Field(
        default=GridConnectionStatus.REQUESTED,
        description='Grid connection status',
    )


class GridConnectionCreate(GridConnectionBase):
    model_config = ConfigDict(extra='forbid')


class GridConnectionUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    site_id: UUID | None = Field(
        None,
        description='New reference to the site',
    )
    utility_id: UUID | None = Field(
        None,
        description=('New reference to the utility organization (null to clear)'),
    )
    application_no: str | None = Field(
        None,
        max_length=255,
        description=('New grid connection application number (null to clear)'),
    )
    technical_conditions_no: str | None = Field(
        None,
        max_length=255,
        description='New technical conditions number (null to clear)',
    )
    requested_power_kw: Decimal | None = Field(
        None,
        ge=0,
        description='New requested power capacity in kW (null to clear)',
    )
    contracted_power_kw: Decimal | None = Field(
        None,
        ge=0,
        description='New contracted power capacity in kW (null to clear)',
    )
    approved_power_kw: Decimal | None = Field(
        None,
        ge=0,
        description='New approved power capacity in kW (null to clear)',
    )
    planned_energization_date: date | None = Field(
        None,
        description='New planned energization date (null to clear)',
    )
    actual_energization_date: date | None = Field(
        None,
        description='New actual energization date (null to clear)',
    )
    status: GridConnectionStatus | None = Field(
        None,
        description='New grid connection status',
    )


class GridConnectionResponse(GridConnectionBase, TimestampedResponse):
    grid_connection_id: UUID = Field(
        ...,
        description='Unique grid connection identifier',
    )
