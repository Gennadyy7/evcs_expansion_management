from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.features.core.constants import StationLifecycleStatus
from app.features.reference.schemas.base import TimestampedResponse

_CODE_PATTERN = r'^[A-Z0-9_-]+$'


class ChargingStationBase(BaseModel):
    site_id: UUID = Field(
        ...,
        description='Reference to the site',
    )
    station_code: str = Field(
        ...,
        min_length=1,
        max_length=50,
        pattern=_CODE_PATTERN,
        description='Station code (e.g., "ST-067-01")',
    )
    charger_type_id: int = Field(
        ...,
        gt=0,
        description='Reference to charger type (AC, HYBRID, DC, OTHER)',
    )
    manufacturer: str | None = Field(
        None,
        max_length=255,
        description='Equipment manufacturer name',
    )
    model: str | None = Field(
        None,
        max_length=255,
        description='Equipment model name',
    )
    serial_number: str | None = Field(
        None,
        max_length=255,
        description='Equipment serial number',
    )
    rated_total_power_kw: Decimal = Field(
        ...,
        gt=0,
        description='Rated total power capacity in kW (passport value)',
    )
    simultaneous_power_limit_kw: Decimal | None = Field(
        None,
        gt=0,
        description='Maximum simultaneous power output in kW (for power sharing)',
    )
    installed_at: date | None = Field(
        None,
        description='Physical installation date',
    )
    commissioned_at: date | None = Field(
        None,
        description='Commissioning date (ready for operation)',
    )
    retired_at: date | None = Field(
        None,
        description='Retirement date (decommissioned)',
    )
    lifecycle_status: StationLifecycleStatus = Field(
        default=StationLifecycleStatus.PLANNED,
        description='Station lifecycle status',
    )


class ChargingStationCreate(ChargingStationBase):
    model_config = ConfigDict(extra='forbid')


class ChargingStationUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')

    site_id: UUID | None = Field(
        None,
        description='New reference to the site',
    )
    station_code: str | None = Field(
        None,
        min_length=1,
        max_length=50,
        pattern=_CODE_PATTERN,
        description='New station code',
    )
    charger_type_id: int | None = Field(
        None,
        gt=0,
        description='New reference to charger type',
    )
    manufacturer: str | None = Field(
        None,
        max_length=255,
        description='New equipment manufacturer name (null to clear)',
    )
    model: str | None = Field(
        None,
        max_length=255,
        description='New equipment model name (null to clear)',
    )
    serial_number: str | None = Field(
        None,
        max_length=255,
        description='New equipment serial number (null to clear)',
    )
    rated_total_power_kw: Decimal | None = Field(
        None,
        gt=0,
        description='New rated total power capacity in kW',
    )
    simultaneous_power_limit_kw: Decimal | None = Field(
        None,
        gt=0,
        description='New simultaneous power limit in kW (null to clear)',
    )
    installed_at: date | None = Field(
        None,
        description='New physical installation date (null to clear)',
    )
    commissioned_at: date | None = Field(
        None,
        description='New commissioning date (null to clear)',
    )
    retired_at: date | None = Field(
        None,
        description='New retirement date (null to clear)',
    )
    lifecycle_status: StationLifecycleStatus | None = Field(
        None,
        description='New station lifecycle status',
    )


class ChargingStationResponse(ChargingStationBase, TimestampedResponse):
    station_id: UUID = Field(
        ...,
        description='Unique charging station identifier',
    )
