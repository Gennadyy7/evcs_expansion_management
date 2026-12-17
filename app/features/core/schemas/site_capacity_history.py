from decimal import Decimal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from app.core.schemas.base import TimestampedResponse


class SiteCapacityHistoryBase(BaseModel):
    site_id: UUID = Field(
        ...,
        description='Reference to the site',
    )
    valid_from: AwareDatetime = Field(
        ...,
        description='Start of the validity period (timezone-aware, UTC recommended)',
    )
    valid_to: AwareDatetime | None = Field(
        None,
        description='End of the validity period (null = current record)',
    )
    installed_station_power_kw: Decimal = Field(
        ...,
        ge=0,
        description='Total installed station power in kW',
    )
    simultaneous_power_limit_kw: Decimal | None = Field(
        None,
        ge=0,
        description='Simultaneous power limit in kW (for power sharing)',
    )
    grid_limit_kw: Decimal | None = Field(
        None,
        ge=0,
        description='Grid connection power limit in kW',
    )
    ports_count: int = Field(
        ...,
        ge=0,
        description='Number of charging ports (EVSEs)',
    )
    change_reason: str | None = Field(
        None,
        max_length=1000,
        description='Reason for the capacity change',
    )


class SiteCapacityHistoryCreate(SiteCapacityHistoryBase):
    model_config = ConfigDict(extra='forbid')


class SiteCapacityHistoryUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')

    site_id: UUID | None = Field(
        None,
        description='New reference to the site',
    )
    valid_from: AwareDatetime | None = Field(
        None,
        description='New start of the validity period',
    )
    valid_to: AwareDatetime | None = Field(
        None,
        description='New end of the validity period (null to make the record current)',
    )
    installed_station_power_kw: Decimal | None = Field(
        None,
        ge=0,
        description='New total installed station power in kW',
    )
    simultaneous_power_limit_kw: Decimal | None = Field(
        None,
        ge=0,
        description='New simultaneous power limit in kW (null to clear)',
    )
    grid_limit_kw: Decimal | None = Field(
        None,
        ge=0,
        description='New grid connection power limit in kW (null to clear)',
    )
    ports_count: int | None = Field(
        None,
        ge=0,
        description='New number of charging ports (EVSEs)',
    )
    change_reason: str | None = Field(
        None,
        max_length=1000,
        description='New reason for the capacity change (null to clear)',
    )


class SiteCapacityHistoryResponse(SiteCapacityHistoryBase, TimestampedResponse):
    site_capacity_id: UUID = Field(
        ...,
        description='Unique capacity history record identifier',
    )
