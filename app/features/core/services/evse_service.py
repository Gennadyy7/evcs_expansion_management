from datetime import date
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
    EVSE_ALLOWED_SORT_COLUMNS,
    EVSE_DEFAULT_SORT_BY,
    EVSE_DEFAULT_SORT_ORDER,
    CoreErrorCode,
    CurrentKind,
    EvseLifecycleStatus,
)
from app.features.core.messages import get_core_message
from app.features.core.models import Evse
from app.features.core.schemas.evse import (
    EvseCreate,
    EvseResponse,
    EvseUpdate,
)
from app.unit_of_work.protocol import UnitOfWorkProtocol

logger = get_logger(__name__)


class EvseService:
    def __init__(self, uow: UnitOfWorkProtocol) -> None:
        self._uow = uow

    async def get_evse(self, evse_id: UUID) -> EvseResponse:
        evse = await self._get_evse_entity(evse_id)
        return EvseResponse.model_validate(evse)

    async def list_evses(
        self,
        *,
        page: int,
        limit: int | None,
        sort_by: str | None,
        sort_order: str | None,
        search: str | None = None,
        station_id: UUID | None = None,
        current_kind: CurrentKind | None = None,
        lifecycle_status: EvseLifecycleStatus | None = None,
    ) -> PaginatedResponse[EvseResponse]:
        pagination = build_pagination_params(page=page, requested_limit=limit)
        sort = resolve_sort_params(
            sort_by=sort_by,
            sort_order=sort_order,
            allowed_columns=EVSE_ALLOWED_SORT_COLUMNS,
            default_sort_by=EVSE_DEFAULT_SORT_BY,
            default_sort_order=EVSE_DEFAULT_SORT_ORDER,
        )
        items, total_items = await self._uow.evses.list_paginated(
            limit=pagination.limit,
            offset=pagination.offset,
            sort=sort,
            search=search,
            station_id=station_id,
            current_kind=current_kind,
            lifecycle_status=lifecycle_status,
        )
        response_items = [EvseResponse.model_validate(item) for item in items]
        return build_paginated_response(
            response_items,
            total_items=total_items,
            page=pagination.page,
            limit=pagination.limit,
        )

    async def create_evse(self, payload: EvseCreate) -> EvseResponse:
        existing = await self._uow.evses.get_by_code(payload.evse_code)
        if existing is not None:
            self._raise_code_already_exists(payload.evse_code)

        existing = await self._uow.evses.get_by_station_and_position(
            payload.station_id, payload.position_number
        )
        if existing is not None:
            self._raise_station_position_already_exists(
                payload.station_id, payload.position_number
            )

        await self._validate_references(station_id=payload.station_id)
        self._validate_dates(
            payload.commissioned_at,
            payload.retired_at,
        )

        evse = Evse(
            station_id=payload.station_id,
            evse_code=payload.evse_code,
            position_number=payload.position_number,
            nominal_power_kw=payload.nominal_power_kw,
            current_kind=payload.current_kind,
            commissioned_at=payload.commissioned_at,
            retired_at=payload.retired_at,
            lifecycle_status=payload.lifecycle_status,
        )
        created = await self._uow.evses.create(evse)
        await self._uow.commit()
        logger.info(
            f'Created EVSE evse_id={created.evse_id}, evse_code={created.evse_code!r}'
        )
        return EvseResponse.model_validate(created)

    async def update_evse(
        self,
        evse_id: UUID,
        payload: EvseUpdate,
    ) -> EvseResponse:
        evse = await self._get_evse_entity(evse_id)
        update_data = payload.model_dump(exclude_unset=True)
        if not update_data:
            return EvseResponse.model_validate(evse)

        if 'evse_code' in update_data and update_data['evse_code'] is not None:
            new_code = str(update_data['evse_code'])
            if new_code != evse.evse_code:
                existing = await self._uow.evses.get_by_code(new_code)
                if existing is not None and existing.evse_id != evse_id:
                    self._raise_code_already_exists(new_code)
            evse.evse_code = new_code

        station_id_candidate = update_data.get('station_id')
        new_station_id = (
            evse.station_id if station_id_candidate is None else station_id_candidate
        )
        position_candidate = update_data.get('position_number')
        new_position = (
            evse.position_number if position_candidate is None else position_candidate
        )
        if (
            ('station_id' in update_data or 'position_number' in update_data)
            and new_station_id is not None
            and new_position is not None
            and (
                new_station_id != evse.station_id
                or new_position != evse.position_number
            )
        ):
            existing = await self._uow.evses.get_by_station_and_position(
                new_station_id, new_position
            )
            if existing is not None and existing.evse_id != evse_id:
                self._raise_station_position_already_exists(
                    new_station_id, new_position
                )

        await self._validate_references(
            station_id=update_data.get('station_id'),
        )

        if 'station_id' in update_data and update_data['station_id'] is not None:
            evse.station_id = update_data['station_id']
        if (
            'position_number' in update_data
            and update_data['position_number'] is not None
        ):
            evse.position_number = update_data['position_number']
        if (
            'nominal_power_kw' in update_data
            and update_data['nominal_power_kw'] is not None
        ):
            evse.nominal_power_kw = update_data['nominal_power_kw']
        if 'current_kind' in update_data and update_data['current_kind'] is not None:
            evse.current_kind = update_data['current_kind']
        if (
            'lifecycle_status' in update_data
            and update_data['lifecycle_status'] is not None
        ):
            evse.lifecycle_status = update_data['lifecycle_status']

        simple_fields = (
            'commissioned_at',
            'retired_at',
        )
        for field in simple_fields:
            if field in update_data:
                setattr(evse, field, update_data[field])

        self._validate_dates(
            evse.commissioned_at,
            evse.retired_at,
            evse_id=evse_id,
        )

        updated = await self._uow.evses.update(evse)
        await self._uow.commit()
        logger.info(
            f'Updated EVSE evse_id={updated.evse_id}, evse_code={updated.evse_code!r}'
        )
        return EvseResponse.model_validate(updated)

    async def delete_evse(self, evse_id: UUID) -> None:
        evse = await self._get_evse_entity(evse_id)
        if await self._uow.evses.has_linked_entities(evse_id):
            self._raise_in_use(evse_id)
        await self._uow.evses.delete(evse)
        await self._uow.commit()
        logger.info(f'Deleted EVSE evse_id={evse_id}, evse_code={evse.evse_code!r}')

    async def _get_evse_entity(self, evse_id: UUID) -> Evse:
        evse = await self._uow.evses.get_by_id(evse_id)
        if evse is None:
            self._raise_not_found(evse_id)
        return evse

    async def _validate_references(
        self,
        *,
        station_id: UUID | None = None,
    ) -> None:
        if station_id is not None:
            station = await self._uow.charging_stations.get_by_id(station_id)
            if station is None:
                self._raise_reference_not_found(
                    CoreErrorCode.EVSE_STATION_NOT_FOUND,
                    'station_id',
                    station_id,
                )

    def _validate_dates(
        self,
        commissioned_at: date | None,
        retired_at: date | None,
        evse_id: UUID | None = None,
    ) -> None:
        if (
            commissioned_at is not None
            and retired_at is not None
            and retired_at < commissioned_at
        ):
            self._raise_dates_invalid(evse_id=evse_id)

    def _raise_not_found(self, evse_id: UUID) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                'code': CoreErrorCode.EVSE_NOT_FOUND,
                'message': get_core_message(CoreErrorCode.EVSE_NOT_FOUND),
                'evse_id': str(evse_id),
            },
        )

    def _raise_code_already_exists(self, evse_code: str) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                'code': CoreErrorCode.EVSE_CODE_ALREADY_EXISTS,
                'message': get_core_message(CoreErrorCode.EVSE_CODE_ALREADY_EXISTS),
                'evse_code': evse_code,
            },
        )

    def _raise_station_position_already_exists(
        self, station_id: UUID, position_number: int
    ) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                'code': CoreErrorCode.EVSE_STATION_POSITION_ALREADY_EXISTS,
                'message': get_core_message(
                    CoreErrorCode.EVSE_STATION_POSITION_ALREADY_EXISTS
                ),
                'station_id': str(station_id),
                'position_number': position_number,
            },
        )

    def _raise_in_use(self, evse_id: UUID) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                'code': CoreErrorCode.EVSE_IN_USE,
                'message': get_core_message(CoreErrorCode.EVSE_IN_USE),
                'evse_id': str(evse_id),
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

    def _raise_dates_invalid(self, evse_id: UUID | None = None) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                'code': CoreErrorCode.EVSE_DATES_INVALID,
                'message': get_core_message(CoreErrorCode.EVSE_DATES_INVALID),
                **({'evse_id': str(evse_id)} if evse_id is not None else {}),
            },
        )
