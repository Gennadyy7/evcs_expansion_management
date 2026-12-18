from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.schemas.base import TimestampedResponse
from app.features.pm.constants import PermitStatus


class PermitBase(BaseModel):
    project_id: UUID = Field(
        ...,
        description='Reference to the project',
    )
    permit_type: str = Field(
        ...,
        max_length=100,
        description='Type of permit (e.g., BUILDING_PERMIT, ENVIRONMENTAL)',
    )
    issuing_authority: str | None = Field(
        None,
        max_length=255,
        description='Authority issuing the permit',
    )
    application_date: date | None = Field(
        None,
        description='Date when permit application was submitted',
    )
    due_date: date | None = Field(
        None,
        description='Expected date for permit issuance',
    )
    received_date: date | None = Field(
        None,
        description='Actual date when permit was received',
    )
    status: PermitStatus = Field(
        default=PermitStatus.NOT_STARTED,
        description='Permit status',
    )
    document_id: UUID | None = Field(
        None,
        description='Reference to the permit document',
    )
    responsible_organization_id: UUID | None = Field(
        None,
        description='Organization responsible for obtaining this permit',
    )
    blocking: bool = Field(
        default=True,
        description='Whether this permit blocks the gate approval',
    )
    delay_reason: str | None = Field(
        None,
        max_length=1000,
        description='Reason for delay in obtaining permit',
    )


class PermitCreate(PermitBase):
    model_config = ConfigDict(extra='forbid')


class PermitUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')

    project_id: UUID | None = Field(
        None,
        description='New reference to the project',
    )
    permit_type: str | None = Field(
        None,
        max_length=100,
        description='New type of permit',
    )
    issuing_authority: str | None = Field(
        None,
        max_length=255,
        description='New authority issuing the permit (null to clear)',
    )
    application_date: date | None = Field(
        None,
        description='New permit application date (null to clear)',
    )
    due_date: date | None = Field(
        None,
        description='New expected issuance date (null to clear)',
    )
    received_date: date | None = Field(
        None,
        description='New actual received date (null to clear)',
    )
    status: PermitStatus | None = Field(
        None,
        description='New permit status',
    )
    document_id: UUID | None = Field(
        None,
        description='New reference to the permit document (null to clear)',
    )
    responsible_organization_id: UUID | None = Field(
        None,
        description='New responsible organization (null to clear)',
    )
    blocking: bool | None = Field(
        None,
        description='New gate-blocking flag',
    )
    delay_reason: str | None = Field(
        None,
        max_length=1000,
        description='New reason for delay (null to clear)',
    )


class PermitResponse(PermitBase, TimestampedResponse):
    permit_id: UUID = Field(
        ...,
        description='Unique permit identifier',
    )
