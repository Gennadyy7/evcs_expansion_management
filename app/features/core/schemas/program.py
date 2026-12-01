from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.features.reference.schemas.base import TimestampedResponse

_CODE_PATTERN = r'^[A-Z0-9_-]+$'


class ProgramBase(BaseModel):
    program_code: str = Field(
        ...,
        min_length=1,
        max_length=50,
        pattern=_CODE_PATTERN,
        description='Short program code (e.g., "EVN-2024-2030")',
    )
    name_ru: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description='Program name in Russian',
    )
    period_start: date | None = Field(
        None,
        description='Program start date',
    )
    period_end: date | None = Field(
        None,
        description='Program end date',
    )
    approved_budget_byn: Decimal | None = Field(
        None,
        ge=0,
        description='Total approved budget in BYN',
    )


class ProgramCreate(ProgramBase):
    model_config = ConfigDict(extra='forbid')


class ProgramUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')

    program_code: str | None = Field(
        None,
        min_length=1,
        max_length=50,
        pattern=_CODE_PATTERN,
        description='New short program code',
    )
    name_ru: str | None = Field(
        None,
        min_length=1,
        max_length=500,
        description='New program name in Russian',
    )
    period_start: date | None = Field(
        None,
        description='New program start date (null to clear)',
    )
    period_end: date | None = Field(
        None,
        description='New program end date (null to clear)',
    )
    approved_budget_byn: Decimal | None = Field(
        None,
        ge=0,
        description='New total approved budget in BYN (null to clear)',
    )


class ProgramResponse(ProgramBase, TimestampedResponse):
    program_id: UUID = Field(
        ...,
        description='Unique program identifier',
    )
