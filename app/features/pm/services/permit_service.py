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
    PERMIT_ALLOWED_SORT_COLUMNS,
    PERMIT_DEFAULT_SORT_BY,
    PERMIT_DEFAULT_SORT_ORDER,
    PermitStatus,
    PmErrorCode,
)
from app.features.pm.messages import get_pm_message
from app.features.pm.models import Permit
from app.features.pm.schemas.permit import (
    PermitCreate,
    PermitResponse,
    PermitUpdate,
)
from app.unit_of_work.protocol import UnitOfWorkProtocol

logger = get_logger(__name__)


class PermitService:
    def __init__(self, uow: UnitOfWorkProtocol) -> None:
        self._uow = uow

    async def get_permit(self, permit_id: UUID) -> PermitResponse:
        permit = await self._get_permit_entity(permit_id)
        return PermitResponse.model_validate(permit)

    async def list_permits(
        self,
        *,
        page: int,
        limit: int | None,
        sort_by: str | None,
        sort_order: str | None,
        search: str | None = None,
        project_id: UUID | None = None,
        permit_type: str | None = None,
        status: PermitStatus | None = None,
        blocking: bool | None = None,
    ) -> PaginatedResponse[PermitResponse]:
        pagination = build_pagination_params(page=page, requested_limit=limit)
        sort = resolve_sort_params(
            sort_by=sort_by,
            sort_order=sort_order,
            allowed_columns=PERMIT_ALLOWED_SORT_COLUMNS,
            default_sort_by=PERMIT_DEFAULT_SORT_BY,
            default_sort_order=PERMIT_DEFAULT_SORT_ORDER,
        )
        items, total_items = await self._uow.permits.list_paginated(
            limit=pagination.limit,
            offset=pagination.offset,
            sort=sort,
            search=search,
            project_id=project_id,
            permit_type=permit_type,
            status=status,
            blocking=blocking,
        )
        response_items = [PermitResponse.model_validate(item) for item in items]
        return build_paginated_response(
            response_items,
            total_items=total_items,
            page=pagination.page,
            limit=pagination.limit,
        )

    async def create_permit(self, payload: PermitCreate) -> PermitResponse:
        await self._validate_references(
            project_id=payload.project_id,
            document_id=payload.document_id,
            responsible_organization_id=payload.responsible_organization_id,
        )

        permit = Permit(
            project_id=payload.project_id,
            permit_type=payload.permit_type,
            issuing_authority=payload.issuing_authority,
            application_date=payload.application_date,
            due_date=payload.due_date,
            received_date=payload.received_date,
            status=payload.status,
            document_id=payload.document_id,
            responsible_organization_id=payload.responsible_organization_id,
            blocking=payload.blocking,
            delay_reason=payload.delay_reason,
        )
        created = await self._uow.permits.create(permit)
        await self._uow.commit()
        logger.info(
            f'Created permit permit_id={created.permit_id}, '
            f'project_id={created.project_id}, permit_type={created.permit_type!r}'
        )
        return PermitResponse.model_validate(created)

    async def update_permit(
        self,
        permit_id: UUID,
        payload: PermitUpdate,
    ) -> PermitResponse:
        permit = await self._get_permit_entity(permit_id)
        update_data = payload.model_dump(exclude_unset=True)
        if not update_data:
            return PermitResponse.model_validate(permit)

        await self._validate_references(
            project_id=update_data.get('project_id'),
            document_id=update_data.get('document_id'),
            responsible_organization_id=update_data.get('responsible_organization_id'),
        )

        required_fields = ('project_id', 'permit_type', 'status', 'blocking')
        for field in required_fields:
            if field in update_data and update_data[field] is not None:
                setattr(permit, field, update_data[field])

        simple_fields = (
            'issuing_authority',
            'application_date',
            'due_date',
            'received_date',
            'document_id',
            'responsible_organization_id',
            'delay_reason',
        )
        for field in simple_fields:
            if field in update_data:
                setattr(permit, field, update_data[field])

        updated = await self._uow.permits.update(permit)
        await self._uow.commit()
        logger.info(
            f'Updated permit permit_id={updated.permit_id}, '
            f'project_id={updated.project_id}, permit_type={updated.permit_type!r}'
        )
        return PermitResponse.model_validate(updated)

    async def delete_permit(self, permit_id: UUID) -> None:
        permit = await self._get_permit_entity(permit_id)
        await self._uow.permits.delete(permit)
        await self._uow.commit()
        logger.info(f'Deleted permit permit_id={permit_id}')

    async def _get_permit_entity(self, permit_id: UUID) -> Permit:
        permit = await self._uow.permits.get_by_id(permit_id)
        if permit is None:
            self._raise_not_found(permit_id)
        return permit

    async def _validate_references(
        self,
        *,
        project_id: UUID | None = None,
        document_id: UUID | None = None,
        responsible_organization_id: UUID | None = None,
    ) -> None:
        if project_id is not None:
            project = await self._uow.projects.get_by_id(project_id)
            if project is None:
                self._raise_reference_not_found(
                    PmErrorCode.PERMIT_PROJECT_NOT_FOUND,
                    'project_id',
                    project_id,
                )
        if document_id is not None:
            document = await self._uow.project_documents.get_by_id(document_id)
            if document is None:
                self._raise_reference_not_found(
                    PmErrorCode.PERMIT_DOCUMENT_NOT_FOUND,
                    'document_id',
                    document_id,
                )
        if responsible_organization_id is not None:
            organization = await self._uow.organizations.get_by_id(
                responsible_organization_id
            )
            if organization is None:
                self._raise_reference_not_found(
                    PmErrorCode.PERMIT_ORGANIZATION_NOT_FOUND,
                    'responsible_organization_id',
                    responsible_organization_id,
                )

    def _raise_not_found(self, permit_id: UUID) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                'code': PmErrorCode.PERMIT_NOT_FOUND,
                'message': get_pm_message(PmErrorCode.PERMIT_NOT_FOUND),
                'permit_id': str(permit_id),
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
