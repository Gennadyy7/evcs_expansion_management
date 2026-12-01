from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.features.core.constants import SiteStatus
from app.features.reference.schemas.base import TimestampedResponse

_CODE_PATTERN = r'^[A-Z0-9_-]+$'


class SiteBase(BaseModel):
    site_code: str = Field(
        ...,
        min_length=1,
        max_length=50,
        pattern=_CODE_PATTERN,
        description='Short site code (e.g., "SITE-067")',
    )
    name_ru: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description='Site name in Russian',
    )
    program_id: UUID | None = Field(
        None,
        description='Reference to the development program',
    )
    region_id: int | None = Field(
        None,
        gt=0,
        description='Reference to the region',
    )
    site_type_id: int | None = Field(
        None,
        gt=0,
        description='Reference to site type (city, highway, mall, etc.)',
    )
    address_ru: str | None = Field(
        None,
        max_length=1000,
        description='Full address in Russian',
    )
    latitude: Decimal | None = Field(
        None,
        ge=Decimal('-90'),
        le=Decimal('90'),
        description='Latitude coordinate (WGS84)',
    )
    longitude: Decimal | None = Field(
        None,
        ge=Decimal('-180'),
        le=Decimal('180'),
        description='Longitude coordinate (WGS84)',
    )
    land_owner_id: UUID | None = Field(
        None,
        description='Reference to the land owner organization',
    )
    investment_priority: int | None = Field(
        None,
        ge=1,
        le=3,
        description='Investment priority (1=high, 2=medium, 3=low)',
    )
    planned_go_live: date | None = Field(
        None,
        description='Planned commercial operation start date',
    )
    actual_go_live: date | None = Field(
        None,
        description='Actual commercial operation start date',
    )
    site_status: SiteStatus = Field(
        default=SiteStatus.PLANNED,
        description='Site lifecycle status',
    )


class SiteCreate(SiteBase):
    model_config = ConfigDict(extra='forbid')


class SiteUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')

    site_code: str | None = Field(
        None,
        min_length=1,
        max_length=50,
        pattern=_CODE_PATTERN,
        description='New short site code',
    )
    name_ru: str | None = Field(
        None,
        min_length=1,
        max_length=500,
        description='New site name in Russian',
    )
    program_id: UUID | None = Field(
        None,
        description='New reference to the development program (null to clear)',
    )
    region_id: int | None = Field(
        None,
        gt=0,
        description='New reference to the region (null to clear)',
    )
    site_type_id: int | None = Field(
        None,
        gt=0,
        description='New reference to site type (null to clear)',
    )
    address_ru: str | None = Field(
        None,
        max_length=1000,
        description='New full address in Russian (null to clear)',
    )
    latitude: Decimal | None = Field(
        None,
        ge=Decimal('-90'),
        le=Decimal('90'),
        description='New latitude coordinate (null to clear)',
    )
    longitude: Decimal | None = Field(
        None,
        ge=Decimal('-180'),
        le=Decimal('180'),
        description='New longitude coordinate (null to clear)',
    )
    land_owner_id: UUID | None = Field(
        None,
        description='New reference to the land owner organization (null to clear)',
    )
    investment_priority: int | None = Field(
        None,
        ge=1,
        le=3,
        description='New investment priority (null to clear)',
    )
    planned_go_live: date | None = Field(
        None,
        description='New planned commercial operation start date (null to clear)',
    )
    actual_go_live: date | None = Field(
        None,
        description='New actual commercial operation start date (null to clear)',
    )
    site_status: SiteStatus | None = Field(
        None,
        description='New site lifecycle status',
    )


class SiteResponse(SiteBase, TimestampedResponse):
    site_id: UUID = Field(
        ...,
        description='Unique site identifier',
    )
