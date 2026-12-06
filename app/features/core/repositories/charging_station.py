from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import (
    ColumnElement,
    UnaryExpression,
    and_,
    exists,
    func,
    or_,
    select,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from app.core.logging import get_logger
from app.core.query_params import SortParams
from app.core.repositories.sqlalchemy import SQLAlchemyRepository
from app.features.core.constants import StationLifecycleStatus
from app.features.core.models import ChargingStation, Connector, Evse
from app.features.finance.models import (
    CapexActual,
    CapexAllocation,
    OpexAllocation,
    OpexEntry,
    RevenueAllocation,
    RevenueEntry,
)
from app.features.integration.models import ExternalIdentity
from app.features.ops.models import (
    Alarm,
    ChargingSession,
    EvseDaily,
    Outage,
)
from app.features.pm.models import CommissioningTest, DeliveryItem
from app.features.reference.repositories.utils import escape_like_pattern

logger = get_logger(__name__)

_STATION_SORT_COLUMNS: dict[str, InstrumentedAttribute[object]] = {
    'station_id': ChargingStation.station_id,
    'station_code': ChargingStation.station_code,
    'rated_total_power_kw': ChargingStation.rated_total_power_kw,
    'installed_at': ChargingStation.installed_at,
    'commissioned_at': ChargingStation.commissioned_at,
    'retired_at': ChargingStation.retired_at,
    'lifecycle_status': ChargingStation.lifecycle_status,
    'created_at': ChargingStation.created_at,
    'updated_at': ChargingStation.updated_at,
}


class ChargingStationRepository(SQLAlchemyRepository[ChargingStation, UUID]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(ChargingStation, session)

    async def get_by_code(self, station_code: str) -> ChargingStation | None:
        logger.debug(
            f'[{self._model.__name__}] Fetching station by code: {station_code}'
        )
        stmt = select(ChargingStation).where(
            ChargingStation.station_code == station_code
        )
        result = await self._session.execute(stmt)
        station = result.scalar_one_or_none()
        if station:
            logger.debug(
                f'[{self._model.__name__}] Found station with code: {station_code}'
            )
        else:
            logger.debug(
                f'[{self._model.__name__}] Station with code {station_code} not found'
            )
        return station

    async def get_by_manufacturer_serial(
        self, manufacturer: str, serial_number: str
    ) -> ChargingStation | None:
        logger.debug(
            f'[{self._model.__name__}] Fetching station '
            f'by manufacturer={manufacturer!r}, serial={serial_number!r}'
        )
        stmt = select(ChargingStation).where(
            ChargingStation.manufacturer == manufacturer,
            ChargingStation.serial_number == serial_number,
        )
        result = await self._session.execute(stmt)
        station = result.scalar_one_or_none()
        if station:
            logger.debug(
                f'[{self._model.__name__}] Found station by manufacturer/serial'
            )
        else:
            logger.debug(
                f'[{self._model.__name__}] Station by manufacturer/serial not found'
            )
        return station

    async def has_linked_entities(self, station_id: UUID) -> bool:
        logger.debug(
            f'[{self._model.__name__}] Checking linked entities '
            f'for station_id={station_id}'
        )

        direct_checks = [
            select(exists().where(Evse.station_id == station_id)),
            select(exists().where(DeliveryItem.station_id == station_id)),
            select(exists().where(CapexActual.station_id == station_id)),
            select(exists().where(OpexEntry.station_id == station_id)),
            select(exists().where(RevenueEntry.station_id == station_id)),
            select(exists().where(CapexAllocation.station_id == station_id)),
            select(exists().where(OpexAllocation.station_id == station_id)),
            select(exists().where(RevenueAllocation.station_id == station_id)),
            select(exists().where(Alarm.station_id == station_id)),
            select(exists().where(ExternalIdentity.station_id == station_id)),
        ]
        for stmt in direct_checks:
            result = await self._session.execute(stmt)
            if bool(result.scalar()):
                return True

        evse_checks = [
            select(
                exists().where(
                    and_(
                        CommissioningTest.evse_id == Evse.evse_id,
                        Evse.station_id == station_id,
                    )
                )
            ),
            select(
                exists().where(
                    and_(
                        ChargingSession.evse_id == Evse.evse_id,
                        Evse.station_id == station_id,
                    )
                )
            ),
            select(
                exists().where(
                    and_(
                        Outage.evse_id == Evse.evse_id,
                        Evse.station_id == station_id,
                    )
                )
            ),
            select(
                exists().where(
                    and_(
                        EvseDaily.evse_id == Evse.evse_id,
                        Evse.station_id == station_id,
                    )
                )
            ),
            select(
                exists().where(
                    and_(
                        ExternalIdentity.evse_id == Evse.evse_id,
                        Evse.station_id == station_id,
                    )
                )
            ),
            select(
                exists().where(
                    and_(
                        Alarm.evse_id == Evse.evse_id,
                        Evse.station_id == station_id,
                    )
                )
            ),
        ]
        for stmt in evse_checks:
            result = await self._session.execute(stmt)
            if bool(result.scalar()):
                return True

        connector_checks = [
            select(
                exists().where(
                    and_(
                        ChargingSession.connector_id == Connector.connector_id,
                        Connector.evse_id == Evse.evse_id,
                        Evse.station_id == station_id,
                    )
                )
            ),
            select(
                exists().where(
                    and_(
                        ExternalIdentity.connector_id == Connector.connector_id,
                        Connector.evse_id == Evse.evse_id,
                        Evse.station_id == station_id,
                    )
                )
            ),
        ]
        for stmt in connector_checks:
            result = await self._session.execute(stmt)
            if bool(result.scalar()):
                return True

        return False

    async def list_paginated(
        self,
        *,
        limit: int,
        offset: int,
        sort: SortParams,
        search: str | None = None,
        site_id: UUID | None = None,
        charger_type_id: int | None = None,
        lifecycle_status: StationLifecycleStatus | None = None,
    ) -> tuple[Sequence[ChargingStation], int]:
        logger.debug(
            f'[{self._model.__name__}] Listing stations '
            f'(limit={limit}, offset={offset}, sort={sort}, '
            f'search={search!r}, site_id={site_id}, '
            f'charger_type_id={charger_type_id}, '
            f'lifecycle_status={lifecycle_status})'
        )

        filters: list[ColumnElement[bool]] = []

        if site_id is not None:
            filters.append(ChargingStation.site_id == site_id)

        if charger_type_id is not None:
            filters.append(ChargingStation.charger_type_id == charger_type_id)

        if lifecycle_status is not None:
            filters.append(ChargingStation.lifecycle_status == lifecycle_status)

        if search is not None:
            escaped = escape_like_pattern(search.strip())
            if escaped:
                pattern = f'%{escaped}%'
                filters.append(
                    or_(
                        ChargingStation.station_code.ilike(pattern, escape='\\'),
                        ChargingStation.manufacturer.ilike(pattern, escape='\\'),
                        ChargingStation.model.ilike(pattern, escape='\\'),
                        ChargingStation.serial_number.ilike(pattern, escape='\\'),
                    )
                )

        count_stmt = select(func.count()).select_from(ChargingStation).where(*filters)
        count_result = await self._session.execute(count_stmt)
        total_items = int(count_result.scalar_one())

        if total_items == 0:
            return [], 0

        sort_column = _STATION_SORT_COLUMNS[sort.sort_by]
        primary_order: UnaryExpression[object] = (
            sort_column.asc() if sort.sort_order == 'asc' else sort_column.desc()
        )

        items_stmt = (
            select(ChargingStation)
            .where(*filters)
            .order_by(primary_order, ChargingStation.station_id.asc())
            .limit(limit)
            .offset(offset)
        )
        items_result = await self._session.execute(items_stmt)
        items = list(items_result.scalars().all())

        logger.debug(
            f'[{self._model.__name__}] Retrieved {len(items)} of {total_items} stations'
        )

        return items, total_items
