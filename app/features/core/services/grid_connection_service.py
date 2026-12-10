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
from app.features.core.constants import (
    GRID_CONNECTION_ALLOWED_SORT_COLUMNS,
    GRID_CONNECTION_DEFAULT_SORT_BY,
    GRID_CONNECTION_DEFAULT_SORT_ORDER,
    CoreErrorCode,
    GridConnectionStatus,
)
from app.features.core.messages import get_core_message
from app.features.core.models import GridConnection
from app.features.core.schemas.grid_connection import (
    GridConnectionCreate,
    GridConnectionResponse,
    GridConnectionUpdate,
)
from app.unit_of_work.protocol import UnitOfWorkProtocol

logger = get_logger(__name__)


class GridConnectionService:
    def __init__(self, uow: UnitOfWorkProtocol) -> None:
        self._uow = uow

    async def get_grid_connection(
        self, grid_connection_id: UUID
    ) -> GridConnectionResponse:
        grid_connection = await self._get_grid_connection_entity(grid_connection_id)
        return GridConnectionResponse.model_validate(grid_connection)

    async def list_grid_connections(
        self,
        *,
        page: int,
        limit: int | None,
        sort_by: str | None,
        sort_order: str | None,
        search: str | None = None,
        site_id: UUID | None = None,
        utility_id: UUID | None = None,
        status: GridConnectionStatus | None = None,
    ) -> PaginatedResponse[GridConnectionResponse]:
        pagination = build_pagination_params(page=page, requested_limit=limit)
        sort = resolve_sort_params(
            sort_by=sort_by,
            sort_order=sort_order,
            allowed_columns=GRID_CONNECTION_ALLOWED_SORT_COLUMNS,
            default_sort_by=GRID_CONNECTION_DEFAULT_SORT_BY,
            default_sort_order=GRID_CONNECTION_DEFAULT_SORT_ORDER,
        )
        items, total_items = await self._uow.grid_connections.list_paginated(
            limit=pagination.limit,
            offset=pagination.offset,
            sort=sort,
            search=search,
            site_id=site_id,
            utility_id=utility_id,
            status=status,
        )
        response_items = [GridConnectionResponse.model_validate(item) for item in items]
        return build_paginated_response(
            response_items,
            total_items=total_items,
            page=pagination.page,
            limit=pagination.limit,
        )

    async def create_grid_connection(
        self, payload: GridConnectionCreate
    ) -> GridConnectionResponse:
        await self._validate_references(
            site_id=payload.site_id,
            utility_id=payload.utility_id,
        )
        grid_connection = GridConnection(
            site_id=payload.site_id,
            utility_id=payload.utility_id,
            application_no=payload.application_no,
            technical_conditions_no=payload.technical_conditions_no,
            requested_power_kw=payload.requested_power_kw,
            contracted_power_kw=payload.contracted_power_kw,
            approved_power_kw=payload.approved_power_kw,
            planned_energization_date=payload.planned_energization_date,
            actual_energization_date=payload.actual_energization_date,
            status=payload.status,
        )
        created = await self._uow.grid_connections.create(grid_connection)
        await self._uow.commit()
        logger.info(
            f'Created grid connection '
            f'grid_connection_id={created.grid_connection_id}, '
            f'site_id={created.site_id}'
        )
        return GridConnectionResponse.model_validate(created)

    async def update_grid_connection(
        self,
        grid_connection_id: UUID,
        payload: GridConnectionUpdate,
    ) -> GridConnectionResponse:
        grid_connection = await self._get_grid_connection_entity(grid_connection_id)
        update_data = payload.model_dump(exclude_unset=True)
        if not update_data:
            return GridConnectionResponse.model_validate(grid_connection)
        await self._validate_references(
            site_id=update_data.get('site_id'),
            utility_id=update_data.get('utility_id'),
        )
        if 'site_id' in update_data and update_data['site_id'] is not None:
            grid_connection.site_id = update_data['site_id']
        simple_fields = (
            'utility_id',
            'application_no',
            'technical_conditions_no',
            'requested_power_kw',
            'contracted_power_kw',
            'approved_power_kw',
            'planned_energization_date',
            'actual_energization_date',
        )
        for field in simple_fields:
            if field in update_data:
                setattr(grid_connection, field, update_data[field])
        if 'status' in update_data and update_data['status'] is not None:
            grid_connection.status = update_data['status']
        updated = await self._uow.grid_connections.update(grid_connection)
        await self._uow.commit()
        logger.info(
            f'Updated grid connection '
            f'grid_connection_id={updated.grid_connection_id}, '
            f'site_id={updated.site_id}'
        )
        return GridConnectionResponse.model_validate(updated)

    async def delete_grid_connection(self, grid_connection_id: UUID) -> None:
        grid_connection = await self._get_grid_connection_entity(grid_connection_id)
        await self._uow.grid_connections.delete(grid_connection)
        await self._uow.commit()
        logger.info(f'Deleted grid connection grid_connection_id={grid_connection_id}')

    async def _get_grid_connection_entity(
        self, grid_connection_id: UUID
    ) -> GridConnection:
        grid_connection = await self._uow.grid_connections.get_by_id(grid_connection_id)
        if grid_connection is None:
            self._raise_not_found(grid_connection_id)
        return grid_connection

    async def _validate_references(
        self,
        *,
        site_id: UUID | None = None,
        utility_id: UUID | None = None,
    ) -> None:
        if site_id is not None:
            site = await self._uow.sites.get_by_id(site_id)
            if site is None:
                self._raise_reference_not_found(
                    CoreErrorCode.GRID_CONNECTION_SITE_NOT_FOUND,
                    'site_id',
                    site_id,
                )
        if utility_id is not None:
            utility = await self._uow.organizations.get_by_id(utility_id)
            if utility is None:
                self._raise_reference_not_found(
                    CoreErrorCode.GRID_CONNECTION_UTILITY_NOT_FOUND,
                    'utility_id',
                    utility_id,
                )

    def _raise_not_found(self, grid_connection_id: UUID) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                'code': CoreErrorCode.GRID_CONNECTION_NOT_FOUND,
                'message': get_core_message(CoreErrorCode.GRID_CONNECTION_NOT_FOUND),
                'grid_connection_id': str(grid_connection_id),
            },
        )

    def _raise_reference_not_found(
        self,
        code: CoreErrorCode,
        field_name: str,
        field_value: object,
    ) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                'code': code,
                'message': get_core_message(code),
                field_name: str(field_value),
            },
        )
