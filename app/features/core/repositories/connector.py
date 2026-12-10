from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import (
    ColumnElement,
    UnaryExpression,
    exists,
    func,
    select,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from app.core.logging import get_logger
from app.core.query_params import SortParams
from app.core.repositories.sqlalchemy import SQLAlchemyRepository
from app.core.repositories.utils import build_sort_column_mapping
from app.features.core.constants import CONNECTOR_ALLOWED_SORT_COLUMNS
from app.features.core.models import Connector
from app.features.integration.models import ExternalIdentity
from app.features.ops.models import ChargingSession

logger = get_logger(__name__)

_CONNECTOR_SORT_COLUMNS: dict[str, InstrumentedAttribute[object]] = (
    build_sort_column_mapping(Connector, CONNECTOR_ALLOWED_SORT_COLUMNS)
)


class ConnectorRepository(SQLAlchemyRepository[Connector, UUID]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Connector, session)

    async def get_by_evse_and_no(
        self, evse_id: UUID, connector_no: int
    ) -> Connector | None:
        logger.debug(
            f'[{self._model.__name__}] Fetching connector '
            f'by evse_id={evse_id}, connector_no={connector_no}'
        )
        stmt = select(Connector).where(
            Connector.evse_id == evse_id,
            Connector.connector_no == connector_no,
        )
        result = await self._session.execute(stmt)
        connector = result.scalar_one_or_none()
        if connector:
            logger.debug(f'[{self._model.__name__}] Found connector by evse/no')
        else:
            logger.debug(f'[{self._model.__name__}] Connector by evse/no not found')
        return connector

    async def has_linked_entities(self, connector_id: UUID) -> bool:
        logger.debug(
            f'[{self._model.__name__}] Checking linked entities '
            f'for connector_id={connector_id}'
        )
        checks = [
            select(exists().where(ChargingSession.connector_id == connector_id)),
            select(exists().where(ExternalIdentity.connector_id == connector_id)),
        ]
        for stmt in checks:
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
        evse_id: UUID | None = None,
        connector_type_id: int | None = None,
    ) -> tuple[Sequence[Connector], int]:
        logger.debug(
            f'[{self._model.__name__}] Listing connectors '
            f'(limit={limit}, offset={offset}, sort={sort}, '
            f'evse_id={evse_id}, '
            f'connector_type_id={connector_type_id})'
        )
        filters: list[ColumnElement[bool]] = []
        if evse_id is not None:
            filters.append(Connector.evse_id == evse_id)
        if connector_type_id is not None:
            filters.append(Connector.connector_type_id == connector_type_id)
        count_stmt = select(func.count()).select_from(Connector).where(*filters)
        count_result = await self._session.execute(count_stmt)
        total_items = int(count_result.scalar_one())
        if total_items == 0:
            return [], 0
        sort_column = _CONNECTOR_SORT_COLUMNS[sort.sort_by]
        primary_order: UnaryExpression[object] = (
            sort_column.asc() if sort.sort_order == 'asc' else sort_column.desc()
        )
        items_stmt = (
            select(Connector)
            .where(*filters)
            .order_by(
                primary_order,
                Connector.connector_id.asc(),
            )
            .limit(limit)
            .offset(offset)
        )
        items_result = await self._session.execute(items_stmt)
        items = list(items_result.scalars().all())
        logger.debug(
            f'[{self._model.__name__}] Retrieved {len(items)} '
            f'of {total_items} connectors'
        )
        return items, total_items
