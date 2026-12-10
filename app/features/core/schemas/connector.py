from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.schemas.base import TimestampedResponse


class ConnectorBase(BaseModel):
    evse_id: UUID = Field(
        ...,
        description='Reference to the EVSE',
    )
    connector_no: int = Field(
        ...,
        ge=1,
        description='Connector number within the EVSE (1, 2, 3, ...)',
    )
    connector_type_id: int = Field(
        ...,
        gt=0,
        description=('Reference to connector type (TYPE2, CCS2, CHADEMO, etc.)'),
    )
    rated_power_kw: Decimal | None = Field(
        None,
        gt=0,
        description='Rated power capacity in kW',
    )


class ConnectorCreate(ConnectorBase):
    model_config = ConfigDict(extra='forbid')


class ConnectorUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    evse_id: UUID | None = Field(
        None,
        description='New reference to the EVSE',
    )
    connector_no: int | None = Field(
        None,
        ge=1,
        description='New connector number within the EVSE',
    )
    connector_type_id: int | None = Field(
        None,
        gt=0,
        description='New reference to connector type',
    )
    rated_power_kw: Decimal | None = Field(
        None,
        gt=0,
        description='New rated power capacity in kW (null to clear)',
    )


class ConnectorResponse(ConnectorBase, TimestampedResponse):
    connector_id: UUID = Field(
        ...,
        description='Unique connector identifier',
    )
