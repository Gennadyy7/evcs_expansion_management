from datetime import date
from decimal import Decimal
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
from app.core.unit_of_work.protocol import UnitOfWorkProtocol
from app.features.core.constants import (
    STATION_ALLOWED_SORT_COLUMNS,
    STATION_DEFAULT_SORT_BY,
    STATION_DEFAULT_SORT_ORDER,
    CoreErrorCode,
    StationLifecycleStatus,
)
from app.features.core.messages import get_core_message
from app.features.core.models import ChargingStation
from app.features.core.schemas.charging_station import (
    ChargingStationCreate,
    ChargingStationResponse,
    ChargingStationUpdate,
)

logger = get_logger(__name__)


class ChargingStationService:
    def __init__(self, uow: UnitOfWorkProtocol) -> None:
        self._uow = uow

    async def get_station(self, station_id: UUID) -> ChargingStationResponse:
        station = await self._get_station_entity(station_id)
        return ChargingStationResponse.model_validate(station)

    async def list_stations(
        self,
        *,
        page: int,
        limit: int | None,
        sort_by: str | None,
        sort_order: str | None,
        search: str | None = None,
        site_id: UUID | None = None,
        charger_type_id: int | None = None,
        lifecycle_status: StationLifecycleStatus | None = None,
    ) -> PaginatedResponse[ChargingStationResponse]:
        pagination = build_pagination_params(page=page, requested_limit=limit)
        sort = resolve_sort_params(
            sort_by=sort_by,
            sort_order=sort_order,
            allowed_columns=STATION_ALLOWED_SORT_COLUMNS,
            default_sort_by=STATION_DEFAULT_SORT_BY,
            default_sort_order=STATION_DEFAULT_SORT_ORDER,
        )
        items, total_items = await self._uow.charging_stations.list_paginated(
            limit=pagination.limit,
            offset=pagination.offset,
            sort=sort,
            search=search,
            site_id=site_id,
            charger_type_id=charger_type_id,
            lifecycle_status=lifecycle_status,
        )
        response_items = [
            ChargingStationResponse.model_validate(item) for item in items
        ]
        return build_paginated_response(
            response_items,
            total_items=total_items,
            page=pagination.page,
            limit=pagination.limit,
        )

    async def create_station(
        self, payload: ChargingStationCreate
    ) -> ChargingStationResponse:
        manufacturer = payload.manufacturer
        if manufacturer is not None:
            manufacturer = manufacturer.strip() or None
        model = payload.model
        if model is not None:
            model = model.strip() or None
        serial_number = payload.serial_number
        if serial_number is not None:
            serial_number = serial_number.strip() or None

        existing = await self._uow.charging_stations.get_by_code(payload.station_code)
        if existing is not None:
            self._raise_code_already_exists(payload.station_code)

        if manufacturer is not None and serial_number is not None:
            existing = await self._uow.charging_stations.get_by_manufacturer_serial(
                manufacturer, serial_number
            )
            if existing is not None:
                self._raise_manufacturer_serial_already_exists(
                    manufacturer, serial_number
                )

        await self._validate_references(
            site_id=payload.site_id,
            charger_type_id=payload.charger_type_id,
        )

        self._validate_power(
            payload.rated_total_power_kw,
            payload.simultaneous_power_limit_kw,
        )

        self._validate_dates(
            payload.commissioned_at,
            payload.retired_at,
        )

        station = ChargingStation(
            site_id=payload.site_id,
            station_code=payload.station_code,
            charger_type_id=payload.charger_type_id,
            manufacturer=manufacturer,
            model=model,
            serial_number=serial_number,
            rated_total_power_kw=payload.rated_total_power_kw,
            simultaneous_power_limit_kw=payload.simultaneous_power_limit_kw,
            installed_at=payload.installed_at,
            commissioned_at=payload.commissioned_at,
            retired_at=payload.retired_at,
            lifecycle_status=payload.lifecycle_status,
        )

        created = await self._uow.charging_stations.create(station)
        await self._uow.commit()

        logger.info(
            f'Created station station_id={created.station_id}, '
            f'station_code={created.station_code!r}'
        )

        return ChargingStationResponse.model_validate(created)

    async def update_station(
        self,
        station_id: UUID,
        payload: ChargingStationUpdate,
    ) -> ChargingStationResponse:
        station = await self._get_station_entity(station_id)
        update_data = payload.model_dump(exclude_unset=True)

        if not update_data:
            return ChargingStationResponse.model_validate(station)

        if 'station_code' in update_data and update_data['station_code'] is not None:
            new_code = str(update_data['station_code'])
            if new_code != station.station_code:
                existing = await self._uow.charging_stations.get_by_code(new_code)
                if existing is not None and existing.station_id != station_id:
                    self._raise_code_already_exists(new_code)
            station.station_code = new_code

        if 'manufacturer' in update_data and update_data['manufacturer'] is not None:
            update_data['manufacturer'] = update_data['manufacturer'].strip() or None
        if 'model' in update_data and update_data['model'] is not None:
            update_data['model'] = update_data['model'].strip() or None
        if 'serial_number' in update_data and update_data['serial_number'] is not None:
            update_data['serial_number'] = update_data['serial_number'].strip() or None

        new_manufacturer = update_data.get('manufacturer', station.manufacturer)
        new_serial = update_data.get('serial_number', station.serial_number)

        if (
            ('manufacturer' in update_data or 'serial_number' in update_data)
            and new_manufacturer is not None
            and new_serial is not None
            and (
                new_manufacturer != station.manufacturer
                or new_serial != station.serial_number
            )
        ):
            existing = await self._uow.charging_stations.get_by_manufacturer_serial(
                new_manufacturer, new_serial
            )
            if existing is not None and existing.station_id != station_id:
                self._raise_manufacturer_serial_already_exists(
                    new_manufacturer, new_serial
                )

        await self._validate_references(
            site_id=update_data.get('site_id'),
            charger_type_id=update_data.get('charger_type_id'),
        )

        if 'site_id' in update_data and update_data['site_id'] is not None:
            station.site_id = update_data['site_id']

        if (
            'charger_type_id' in update_data
            and update_data['charger_type_id'] is not None
        ):
            station.charger_type_id = update_data['charger_type_id']

        if (
            'lifecycle_status' in update_data
            and update_data['lifecycle_status'] is not None
        ):
            station.lifecycle_status = update_data['lifecycle_status']

        if (
            'rated_total_power_kw' in update_data
            and update_data['rated_total_power_kw'] is not None
        ):
            station.rated_total_power_kw = update_data['rated_total_power_kw']
        if 'simultaneous_power_limit_kw' in update_data:
            station.simultaneous_power_limit_kw = update_data[
                'simultaneous_power_limit_kw'
            ]

        simple_fields = (
            'manufacturer',
            'model',
            'serial_number',
            'installed_at',
            'commissioned_at',
            'retired_at',
        )

        for field in simple_fields:
            if field in update_data:
                setattr(station, field, update_data[field])

        self._validate_power(
            station.rated_total_power_kw,
            station.simultaneous_power_limit_kw,
            station_id=station_id,
        )

        self._validate_dates(
            station.commissioned_at,
            station.retired_at,
            station_id=station_id,
        )

        updated = await self._uow.charging_stations.update(station)
        await self._uow.commit()

        logger.info(
            f'Updated station station_id={updated.station_id}, '
            f'station_code={updated.station_code!r}'
        )

        return ChargingStationResponse.model_validate(updated)

    async def delete_station(self, station_id: UUID) -> None:
        station = await self._get_station_entity(station_id)

        if await self._uow.charging_stations.has_linked_entities(station_id):
            self._raise_in_use(station_id)

        await self._uow.charging_stations.delete(station)
        await self._uow.commit()

        logger.info(
            f'Deleted station station_id={station_id}, '
            f'station_code={station.station_code!r}'
        )

    async def _get_station_entity(self, station_id: UUID) -> ChargingStation:
        station = await self._uow.charging_stations.get_by_id(station_id)
        if station is None:
            self._raise_not_found(station_id)
        return station

    async def _validate_references(
        self,
        *,
        site_id: UUID | None = None,
        charger_type_id: int | None = None,
    ) -> None:
        if site_id is not None:
            site = await self._uow.sites.get_by_id(site_id)
            if site is None:
                self._raise_reference_not_found(
                    CoreErrorCode.STATION_SITE_NOT_FOUND,
                    'site_id',
                    site_id,
                )
        if charger_type_id is not None:
            charger_type = await self._uow.charger_types.get_by_id(charger_type_id)
            if charger_type is None:
                self._raise_reference_not_found(
                    CoreErrorCode.STATION_CHARGER_TYPE_NOT_FOUND,
                    'charger_type_id',
                    charger_type_id,
                )

    def _validate_power(
        self,
        rated_total_power_kw: Decimal,
        simultaneous_power_limit_kw: Decimal | None,
        station_id: UUID | None = None,
    ) -> None:
        if simultaneous_power_limit_kw is not None and (
            simultaneous_power_limit_kw <= 0
            or simultaneous_power_limit_kw > rated_total_power_kw
        ):
            self._raise_power_invalid(station_id=station_id)

    def _validate_dates(
        self,
        commissioned_at: date | None,
        retired_at: date | None,
        station_id: UUID | None = None,
    ) -> None:
        if (
            commissioned_at is not None
            and retired_at is not None
            and retired_at < commissioned_at
        ):
            self._raise_dates_invalid(station_id=station_id)

    def _raise_not_found(self, station_id: UUID) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                'code': CoreErrorCode.STATION_NOT_FOUND,
                'message': get_core_message(CoreErrorCode.STATION_NOT_FOUND),
                'station_id': str(station_id),
            },
        )

    def _raise_code_already_exists(self, station_code: str) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                'code': CoreErrorCode.STATION_CODE_ALREADY_EXISTS,
                'message': get_core_message(CoreErrorCode.STATION_CODE_ALREADY_EXISTS),
                'station_code': station_code,
            },
        )

    def _raise_manufacturer_serial_already_exists(
        self, manufacturer: str, serial_number: str
    ) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                'code': CoreErrorCode.STATION_MANUFACTURER_SERIAL_ALREADY_EXISTS,
                'message': get_core_message(
                    CoreErrorCode.STATION_MANUFACTURER_SERIAL_ALREADY_EXISTS
                ),
                'manufacturer': manufacturer,
                'serial_number': serial_number,
            },
        )

    def _raise_in_use(self, station_id: UUID) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                'code': CoreErrorCode.STATION_IN_USE,
                'message': get_core_message(CoreErrorCode.STATION_IN_USE),
                'station_id': str(station_id),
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

    def _raise_power_invalid(self, station_id: UUID | None = None) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                'code': CoreErrorCode.STATION_POWER_INVALID,
                'message': get_core_message(CoreErrorCode.STATION_POWER_INVALID),
                **({'station_id': str(station_id)} if station_id is not None else {}),
            },
        )

    def _raise_dates_invalid(self, station_id: UUID | None = None) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                'code': CoreErrorCode.STATION_DATES_INVALID,
                'message': get_core_message(CoreErrorCode.STATION_DATES_INVALID),
                **({'station_id': str(station_id)} if station_id is not None else {}),
            },
        )
