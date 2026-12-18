from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.schemas.base import TimestampedResponse


class ProjectDocumentBase(BaseModel):
    project_id: UUID = Field(
        ...,
        description='Reference to the project',
    )
    stage_execution_id: UUID | None = Field(
        None,
        description='Reference to the stage this document belongs to',
    )
    doc_type: str = Field(
        ...,
        max_length=100,
        description='Document type (e.g., PERMIT, CONTRACT, DESIGN)',
    )
    doc_number: str | None = Field(
        None,
        max_length=255,
        description='Official document number',
    )
    document_date: date | None = Field(
        None,
        description='Document date',
    )
    edms_document_id: str | None = Field(
        None,
        max_length=255,
        description='Document ID in corporate EDMS system',
    )
    document_uri: str | None = Field(
        None,
        max_length=2000,
        description='URI or path to the document file',
    )
    revision_no: int = Field(
        default=1,
        ge=1,
        description='Document revision number',
    )
    is_mandatory: bool = Field(
        default=False,
        description='Whether this document is mandatory for gate approval',
    )
    accepted: bool = Field(
        default=False,
        description='Whether this document has been accepted/approved',
    )


class ProjectDocumentCreate(ProjectDocumentBase):
    model_config = ConfigDict(extra='forbid')


class ProjectDocumentUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')

    project_id: UUID | None = Field(
        None,
        description='New reference to the project',
    )
    stage_execution_id: UUID | None = Field(
        None,
        description='New reference to the stage (null to clear)',
    )
    doc_type: str | None = Field(
        None,
        max_length=100,
        description='New document type',
    )
    doc_number: str | None = Field(
        None,
        max_length=255,
        description='New official document number (null to clear)',
    )
    document_date: date | None = Field(
        None,
        description='New document date (null to clear)',
    )
    edms_document_id: str | None = Field(
        None,
        max_length=255,
        description='New EDMS document ID (null to clear)',
    )
    document_uri: str | None = Field(
        None,
        max_length=2000,
        description='New URI or path to the document file (null to clear)',
    )
    revision_no: int | None = Field(
        None,
        ge=1,
        description='New document revision number',
    )
    is_mandatory: bool | None = Field(
        None,
        description='New mandatory-for-gate flag',
    )
    accepted: bool | None = Field(
        None,
        description='New accepted/approved flag',
    )


class ProjectDocumentResponse(ProjectDocumentBase, TimestampedResponse):
    document_id: UUID = Field(
        ...,
        description='Unique document identifier',
    )
