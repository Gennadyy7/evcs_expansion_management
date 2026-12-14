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
    CONNECTOR_ALLOWED_SORT_COLUMNS,
    CONNECTOR_DEFAULT_SORT_BY,
    CONNECTOR_DEFAULT_SORT_ORDER,
    CoreErrorCode,
)
from app.features.core.messages import get_core_message
from app.features.core.models import Connector
from app.features.core.schemas.connector import (
    ConnectorCreate,
    ConnectorResponse,
    ConnectorUpdate,
)
from app.unit_of_work.protocol import UnitOfWorkProtocol

logger = get_logger(__name__)


class ConnectorService:
    def __init__(self, uow: UnitOfWorkProtocol) -> None:
        self._uow = uow

    async def get_connector(self, connector_id: UUID) -> ConnectorResponse:
        connector = await self._get_connector_entity(connector_id)
        return ConnectorResponse.model_validate(connector)

    async def list_connectors(
        self,
        *,
        page: int,
        limit: int | None,
        sort_by: str | None,
        sort_order: str | None,
        evse_id: UUID | None = None,
        connector_type_id: int | None = None,
    ) -> PaginatedResponse[ConnectorResponse]:
        pagination = build_pagination_params(page=page, requested_limit=limit)
        sort = resolve_sort_params(
            sort_by=sort_by,
            sort_order=sort_order,
            allowed_columns=CONNECTOR_ALLOWED_SORT_COLUMNS,
            default_sort_by=CONNECTOR_DEFAULT_SORT_BY,
            default_sort_order=CONNECTOR_DEFAULT_SORT_ORDER,
        )
        items, total_items = await self._uow.connectors.list_paginated(
            limit=pagination.limit,
            offset=pagination.offset,
            sort=sort,
            evse_id=evse_id,
            connector_type_id=connector_type_id,
        )
        response_items = [ConnectorResponse.model_validate(item) for item in items]
        return build_paginated_response(
            response_items,
            total_items=total_items,
            page=pagination.page,
            limit=pagination.limit,
        )

    async def create_connector(self, payload: ConnectorCreate) -> ConnectorResponse:
        existing = await self._uow.connectors.get_by_evse_and_no(
            payload.evse_id, payload.connector_no
        )
        if existing is not None:
            self._raise_evse_no_already_exists(payload.evse_id, payload.connector_no)
        await self._validate_references(
            evse_id=payload.evse_id,
            connector_type_id=payload.connector_type_id,
        )
        connector = Connector(
            evse_id=payload.evse_id,
            connector_no=payload.connector_no,
            connector_type_id=payload.connector_type_id,
            rated_power_kw=payload.rated_power_kw,
        )
        created = await self._uow.connectors.create(connector)
        await self._uow.commit()
        logger.info(
            f'Created connector '
            f'connector_id={created.connector_id}, '
            f'evse_id={created.evse_id}, '
            f'connector_no={created.connector_no}'
        )
        return ConnectorResponse.model_validate(created)

    async def update_connector(
        self,
        connector_id: UUID,
        payload: ConnectorUpdate,
    ) -> ConnectorResponse:
        connector = await self._get_connector_entity(connector_id)
        update_data = payload.model_dump(exclude_unset=True)
        if not update_data:
            return ConnectorResponse.model_validate(connector)
        evse_id_candidate = update_data.get('evse_id')
        new_evse_id = (
            connector.evse_id if evse_id_candidate is None else evse_id_candidate
        )
        connector_no_candidate = update_data.get('connector_no')
        new_connector_no = (
            connector.connector_no
            if connector_no_candidate is None
            else connector_no_candidate
        )
        if (
            ('evse_id' in update_data or 'connector_no' in update_data)
            and new_evse_id is not None
            and new_connector_no is not None
            and (
                new_evse_id != connector.evse_id
                or new_connector_no != connector.connector_no
            )
        ):
            existing = await self._uow.connectors.get_by_evse_and_no(
                new_evse_id, new_connector_no
            )
            if existing is not None and existing.connector_id != connector_id:
                self._raise_evse_no_already_exists(new_evse_id, new_connector_no)
        await self._validate_references(
            evse_id=update_data.get('evse_id'),
            connector_type_id=update_data.get('connector_type_id'),
        )
        if 'evse_id' in update_data and update_data['evse_id'] is not None:
            connector.evse_id = update_data['evse_id']
        if 'connector_no' in update_data and update_data['connector_no'] is not None:
            connector.connector_no = update_data['connector_no']
        if (
            'connector_type_id' in update_data
            and update_data['connector_type_id'] is not None
        ):
            connector.connector_type_id = update_data['connector_type_id']
        if 'rated_power_kw' in update_data:
            connector.rated_power_kw = update_data['rated_power_kw']
        updated = await self._uow.connectors.update(connector)
        await self._uow.commit()
        logger.info(
            f'Updated connector '
            f'connector_id={updated.connector_id}, '
            f'evse_id={updated.evse_id}, '
            f'connector_no={updated.connector_no}'
        )
        return ConnectorResponse.model_validate(updated)

    async def delete_connector(self, connector_id: UUID) -> None:
        connector = await self._get_connector_entity(connector_id)
        if await self._uow.connectors.has_linked_entities(connector_id):
            self._raise_in_use(connector_id)
        await self._uow.connectors.delete(connector)
        await self._uow.commit()
        logger.info(f'Deleted connector connector_id={connector_id}')

    async def _get_connector_entity(self, connector_id: UUID) -> Connector:
        connector = await self._uow.connectors.get_by_id(connector_id)
        if connector is None:
            self._raise_not_found(connector_id)
        return connector

    async def _validate_references(
        self,
        *,
        evse_id: UUID | None = None,
        connector_type_id: int | None = None,
    ) -> None:
        if evse_id is not None:
            evse = await self._uow.evses.get_by_id(evse_id)
            if evse is None:
                self._raise_reference_not_found(
                    CoreErrorCode.CONNECTOR_EVSE_NOT_FOUND,
                    'evse_id',
                    evse_id,
                )
        if connector_type_id is not None:
            connector_type = await self._uow.connector_types.get_by_id(
                connector_type_id
            )
            if connector_type is None:
                self._raise_reference_not_found(
                    CoreErrorCode.CONNECTOR_TYPE_NOT_FOUND,
                    'connector_type_id',
                    connector_type_id,
                )

    def _raise_not_found(self, connector_id: UUID) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                'code': CoreErrorCode.CONNECTOR_NOT_FOUND,
                'message': get_core_message(CoreErrorCode.CONNECTOR_NOT_FOUND),
                'connector_id': str(connector_id),
            },
        )

    def _raise_evse_no_already_exists(
        self, evse_id: UUID, connector_no: int
    ) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                'code': CoreErrorCode.CONNECTOR_EVSE_NO_ALREADY_EXISTS,
                'message': get_core_message(
                    CoreErrorCode.CONNECTOR_EVSE_NO_ALREADY_EXISTS
                ),
                'evse_id': str(evse_id),
                'connector_no': connector_no,
            },
        )

    def _raise_in_use(self, connector_id: UUID) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                'code': CoreErrorCode.CONNECTOR_IN_USE,
                'message': get_core_message(CoreErrorCode.CONNECTOR_IN_USE),
                'connector_id': str(connector_id),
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
