from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import (
    ColumnElement,
    UnaryExpression,
    and_,
    exists,
    func,
    select,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from app.core.logging import get_logger
from app.core.query_params import SortParams
from app.core.repositories.sqlalchemy import SQLAlchemyRepository
from app.features.core.constants import CurrentKind, EvseLifecycleStatus
from app.features.core.models import Connector, Evse
from app.features.integration.models import ExternalIdentity
from app.features.ops.models import Alarm, ChargingSession, EvseDaily, Outage
from app.features.pm.models import CommissioningTest
from app.features.reference.repositories.utils import escape_like_pattern

logger = get_logger(__name__)

_EVSE_SORT_COLUMNS: dict[str, InstrumentedAttribute[object]] = {
    'evse_id': Evse.evse_id,
    'evse_code': Evse.evse_code,
    'position_number': Evse.position_number,
    'nominal_power_kw': Evse.nominal_power_kw,
    'current_kind': Evse.current_kind,
    'commissioned_at': Evse.commissioned_at,
    'retired_at': Evse.retired_at,
    'lifecycle_status': Evse.lifecycle_status,
    'created_at': Evse.created_at,
    'updated_at': Evse.updated_at,
}


class EvseRepository(SQLAlchemyRepository[Evse, UUID]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Evse, session)

    async def get_by_code(self, evse_code: str) -> Evse | None:
        logger.debug(f'[{self._model.__name__}] Fetching EVSE by code: {evse_code}')
        stmt = select(Evse).where(Evse.evse_code == evse_code)
        result = await self._session.execute(stmt)
        evse = result.scalar_one_or_none()
        if evse:
            logger.debug(f'[{self._model.__name__}] Found EVSE with code: {evse_code}')
        else:
            logger.debug(
                f'[{self._model.__name__}] EVSE with code {evse_code} not found'
            )
        return evse

    async def get_by_station_and_position(
        self, station_id: UUID, position_number: int
    ) -> Evse | None:
        logger.debug(
            f'[{self._model.__name__}] Fetching EVSE '
            f'by station_id={station_id}, position={position_number}'
        )
        stmt = select(Evse).where(
            Evse.station_id == station_id,
            Evse.position_number == position_number,
        )
        result = await self._session.execute(stmt)
        evse = result.scalar_one_or_none()
        if evse:
            logger.debug(f'[{self._model.__name__}] Found EVSE by station/position')
        else:
            logger.debug(f'[{self._model.__name__}] EVSE by station/position not found')
        return evse

    async def has_linked_entities(self, evse_id: UUID) -> bool:
        logger.debug(
            f'[{self._model.__name__}] Checking linked entities for evse_id={evse_id}'
        )
        direct_checks = [
            select(exists().where(Connector.evse_id == evse_id)),
            select(exists().where(CommissioningTest.evse_id == evse_id)),
            select(exists().where(ChargingSession.evse_id == evse_id)),
            select(exists().where(Outage.evse_id == evse_id)),
            select(exists().where(EvseDaily.evse_id == evse_id)),
            select(exists().where(Alarm.evse_id == evse_id)),
            select(exists().where(ExternalIdentity.evse_id == evse_id)),
        ]
        for stmt in direct_checks:
            result = await self._session.execute(stmt)
            if bool(result.scalar()):
                return True

        connector_checks = [
            select(
                exists().where(
                    and_(
                        ChargingSession.connector_id == Connector.connector_id,
                        Connector.evse_id == evse_id,
                    )
                )
            ),
            select(
                exists().where(
                    and_(
                        ExternalIdentity.connector_id == Connector.connector_id,
                        Connector.evse_id == evse_id,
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
        station_id: UUID | None = None,
        current_kind: CurrentKind | None = None,
        lifecycle_status: EvseLifecycleStatus | None = None,
    ) -> tuple[Sequence[Evse], int]:
        logger.debug(
            f'[{self._model.__name__}] Listing EVSEs '
            f'(limit={limit}, offset={offset}, sort={sort}, '
            f'search={search!r}, station_id={station_id}, '
            f'current_kind={current_kind}, '
            f'lifecycle_status={lifecycle_status})'
        )
        filters: list[ColumnElement[bool]] = []

        if station_id is not None:
            filters.append(Evse.station_id == station_id)

        if current_kind is not None:
            filters.append(Evse.current_kind == current_kind)

        if lifecycle_status is not None:
            filters.append(Evse.lifecycle_status == lifecycle_status)

        if search is not None:
            escaped = escape_like_pattern(search.strip())
            if escaped:
                pattern = f'%{escaped}%'
                filters.append(
                    Evse.evse_code.ilike(pattern, escape='\\'),
                )

        count_stmt = select(func.count()).select_from(Evse).where(*filters)
        count_result = await self._session.execute(count_stmt)
        total_items = int(count_result.scalar_one())

        if total_items == 0:
            return [], 0

        sort_column = _EVSE_SORT_COLUMNS[sort.sort_by]
        primary_order: UnaryExpression[object] = (
            sort_column.asc() if sort.sort_order == 'asc' else sort_column.desc()
        )

        items_stmt = (
            select(Evse)
            .where(*filters)
            .order_by(primary_order, Evse.evse_id.asc())
            .limit(limit)
            .offset(offset)
        )
        items_result = await self._session.execute(items_stmt)
        items = list(items_result.scalars().all())

        logger.debug(
            f'[{self._model.__name__}] Retrieved {len(items)} of {total_items} EVSEs'
        )
        return items, total_items
