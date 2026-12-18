from typing import NoReturn
from uuid import UUID

from fastapi import HTTPException, status

from app.core.logging import get_logger
from app.core.pagination import (
    PaginatedResponse,
    build_paginated_response,
    build_pagination_params,
)
from app.core.query_params import resolve_sort_params
from app.features.pm.constants import (
    PROJECT_DOCUMENT_ALLOWED_SORT_COLUMNS,
    PROJECT_DOCUMENT_DEFAULT_SORT_BY,
    PROJECT_DOCUMENT_DEFAULT_SORT_ORDER,
    PmErrorCode,
)
from app.features.pm.messages import get_pm_message
from app.features.pm.models import ProjectDocument
from app.features.pm.schemas.project_document import (
    ProjectDocumentCreate,
    ProjectDocumentResponse,
    ProjectDocumentUpdate,
)
from app.unit_of_work.protocol import UnitOfWorkProtocol

logger = get_logger(__name__)


class ProjectDocumentService:
    def __init__(self, uow: UnitOfWorkProtocol) -> None:
        self._uow = uow

    async def get_project_document(self, document_id: UUID) -> ProjectDocumentResponse:
        document = await self._get_project_document_entity(document_id)
        return ProjectDocumentResponse.model_validate(document)

    async def list_project_documents(
        self,
        *,
        page: int,
        limit: int | None,
        sort_by: str | None,
        sort_order: str | None,
        search: str | None = None,
        project_id: UUID | None = None,
        stage_execution_id: UUID | None = None,
        doc_type: str | None = None,
        is_mandatory: bool | None = None,
        accepted: bool | None = None,
    ) -> PaginatedResponse[ProjectDocumentResponse]:
        pagination = build_pagination_params(page=page, requested_limit=limit)
        sort = resolve_sort_params(
            sort_by=sort_by,
            sort_order=sort_order,
            allowed_columns=PROJECT_DOCUMENT_ALLOWED_SORT_COLUMNS,
            default_sort_by=PROJECT_DOCUMENT_DEFAULT_SORT_BY,
            default_sort_order=PROJECT_DOCUMENT_DEFAULT_SORT_ORDER,
        )
        items, total_items = await self._uow.project_documents.list_paginated(
            limit=pagination.limit,
            offset=pagination.offset,
            sort=sort,
            search=search,
            project_id=project_id,
            stage_execution_id=stage_execution_id,
            doc_type=doc_type,
            is_mandatory=is_mandatory,
            accepted=accepted,
        )
        response_items = [
            ProjectDocumentResponse.model_validate(item) for item in items
        ]
        return build_paginated_response(
            response_items,
            total_items=total_items,
            page=pagination.page,
            limit=pagination.limit,
        )

    async def create_project_document(
        self, payload: ProjectDocumentCreate
    ) -> ProjectDocumentResponse:
        await self._validate_references(
            project_id=payload.project_id,
            stage_execution_id=payload.stage_execution_id,
        )

        document = ProjectDocument(
            project_id=payload.project_id,
            stage_execution_id=payload.stage_execution_id,
            doc_type=payload.doc_type,
            doc_number=payload.doc_number,
            document_date=payload.document_date,
            edms_document_id=payload.edms_document_id,
            document_uri=payload.document_uri,
            revision_no=payload.revision_no,
            is_mandatory=payload.is_mandatory,
            accepted=payload.accepted,
        )
        created = await self._uow.project_documents.create(document)
        await self._uow.commit()
        logger.info(
            f'Created project document document_id={created.document_id}, '
            f'project_id={created.project_id}, doc_type={created.doc_type!r}'
        )
        return ProjectDocumentResponse.model_validate(created)

    async def update_project_document(
        self,
        document_id: UUID,
        payload: ProjectDocumentUpdate,
    ) -> ProjectDocumentResponse:
        document = await self._get_project_document_entity(document_id)
        update_data = payload.model_dump(exclude_unset=True)
        if not update_data:
            return ProjectDocumentResponse.model_validate(document)

        await self._validate_references(
            project_id=update_data.get('project_id'),
            stage_execution_id=update_data.get('stage_execution_id'),
        )

        required_fields = ('project_id', 'doc_type', 'revision_no')
        for field in required_fields:
            if field in update_data and update_data[field] is not None:
                setattr(document, field, update_data[field])

        boolean_fields = ('is_mandatory', 'accepted')
        for field in boolean_fields:
            if field in update_data and update_data[field] is not None:
                setattr(document, field, update_data[field])

        simple_fields = (
            'stage_execution_id',
            'doc_number',
            'document_date',
            'edms_document_id',
            'document_uri',
        )
        for field in simple_fields:
            if field in update_data:
                setattr(document, field, update_data[field])

        updated = await self._uow.project_documents.update(document)
        await self._uow.commit()
        logger.info(
            f'Updated project document document_id={updated.document_id}, '
            f'project_id={updated.project_id}, doc_type={updated.doc_type!r}'
        )
        return ProjectDocumentResponse.model_validate(updated)

    async def delete_project_document(self, document_id: UUID) -> None:
        document = await self._get_project_document_entity(document_id)
        if await self._uow.project_documents.has_linked_entities(document_id):
            self._raise_in_use(document_id)
        await self._uow.project_documents.delete(document)
        await self._uow.commit()
        logger.info(f'Deleted project document document_id={document_id}')

    async def _get_project_document_entity(self, document_id: UUID) -> ProjectDocument:
        document = await self._uow.project_documents.get_by_id(document_id)
        if document is None:
            self._raise_not_found(document_id)
        return document

    async def _validate_references(
        self,
        *,
        project_id: UUID | None = None,
        stage_execution_id: UUID | None = None,
    ) -> None:
        if project_id is not None:
            project = await self._uow.projects.get_by_id(project_id)
            if project is None:
                self._raise_reference_not_found(
                    PmErrorCode.PROJECT_DOCUMENT_PROJECT_NOT_FOUND,
                    'project_id',
                    project_id,
                )
        if stage_execution_id is not None:
            stage = await self._uow.stage_executions.get_by_id(stage_execution_id)
            if stage is None:
                self._raise_reference_not_found(
                    PmErrorCode.PROJECT_DOCUMENT_STAGE_NOT_FOUND,
                    'stage_execution_id',
                    stage_execution_id,
                )

    def _raise_not_found(self, document_id: UUID) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                'code': PmErrorCode.PROJECT_DOCUMENT_NOT_FOUND,
                'message': get_pm_message(PmErrorCode.PROJECT_DOCUMENT_NOT_FOUND),
                'document_id': str(document_id),
            },
        )

    def _raise_in_use(self, document_id: UUID) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                'code': PmErrorCode.PROJECT_DOCUMENT_IN_USE,
                'message': get_pm_message(PmErrorCode.PROJECT_DOCUMENT_IN_USE),
                'document_id': str(document_id),
            },
        )

    def _raise_reference_not_found(
        self,
        code: PmErrorCode,
        field_name: str,
        field_value: object,
    ) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                'code': code,
                'message': get_pm_message(code),
                field_name: str(field_value),
            },
        )
