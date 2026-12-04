from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.features.core.constants import CurrentKind, EvseLifecycleStatus
from app.features.reference.schemas.base import TimestampedResponse

_CODE_PATTERN = r'^[A-Z0-9_-]+$'


class EvseBase(BaseModel):
    station_id: UUID = Field(
        ...,
        description='Reference to the charging station',
    )
    evse_code: str = Field(
        ...,
        min_length=1,
        max_length=50,
        pattern=_CODE_PATTERN,
        description='EVSE code (e.g., "EVSE-067-01-01")',
    )
    position_number: int = Field(
        ...,
        ge=1,
        description='Position number within the station (1, 2, 3, ...)',
    )
    nominal_power_kw: Decimal = Field(
        ...,
        gt=0,
        description='Nominal power capacity in kW',
    )
    current_kind: CurrentKind = Field(
        ...,
        description='Current type (AC, DC)',
    )
    commissioned_at: date | None = Field(
        None,
        description='Commissioning date',
    )
    retired_at: date | None = Field(
        None,
        description='Retirement date',
    )
    lifecycle_status: EvseLifecycleStatus = Field(
        default=EvseLifecycleStatus.PLANNED,
        description='EVSE lifecycle status',
    )


class EvseCreate(EvseBase):
    model_config = ConfigDict(extra='forbid')


class EvseUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')

    station_id: UUID | None = Field(
        None,
        description='New reference to the charging station',
    )
    evse_code: str | None = Field(
        None,
        min_length=1,
        max_length=50,
        pattern=_CODE_PATTERN,
        description='New EVSE code',
    )
    position_number: int | None = Field(
        None,
        ge=1,
        description='New position number within the station',
    )
    nominal_power_kw: Decimal | None = Field(
        None,
        gt=0,
        description='New nominal power capacity in kW',
    )
    current_kind: CurrentKind | None = Field(
        None,
        description='New current type (AC, DC)',
    )
    commissioned_at: date | None = Field(
        None,
        description='New commissioning date (null to clear)',
    )
    retired_at: date | None = Field(
        None,
        description='New retirement date (null to clear)',
    )
    lifecycle_status: EvseLifecycleStatus | None = Field(
        None,
        description='New EVSE lifecycle status',
    )


class EvseResponse(EvseBase, TimestampedResponse):
    evse_id: UUID = Field(
        ...,
        description='Unique EVSE identifier',
    )
