from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import (
    ColumnElement,
    UnaryExpression,
    func,
    or_,
    select,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from app.core.logging import get_logger
from app.core.query_params import SortParams
from app.core.repositories.sqlalchemy import SQLAlchemyRepository
from app.core.repositories.utils import (
    build_sort_column_mapping,
    escape_like_pattern,
)
from app.features.core.constants import (
    GRID_CONNECTION_ALLOWED_SORT_COLUMNS,
    GridConnectionStatus,
)
from app.features.core.models import GridConnection

logger = get_logger(__name__)

_GRID_CONNECTION_SORT_COLUMNS: dict[str, InstrumentedAttribute[object]] = (
    build_sort_column_mapping(GridConnection, GRID_CONNECTION_ALLOWED_SORT_COLUMNS)
)


class GridConnectionRepository(SQLAlchemyRepository[GridConnection, UUID]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(GridConnection, session)

    async def list_paginated(
        self,
        *,
        limit: int,
        offset: int,
        sort: SortParams,
        search: str | None = None,
        site_id: UUID | None = None,
        utility_id: UUID | None = None,
        status: GridConnectionStatus | None = None,
    ) -> tuple[Sequence[GridConnection], int]:
        logger.debug(
            f'[{self._model.__name__}] Listing grid connections '
            f'(limit={limit}, offset={offset}, sort={sort}, '
            f'search={search!r}, site_id={site_id}, '
            f'utility_id={utility_id}, status={status})'
        )
        filters: list[ColumnElement[bool]] = []
        if site_id is not None:
            filters.append(GridConnection.site_id == site_id)
        if utility_id is not None:
            filters.append(GridConnection.utility_id == utility_id)
        if status is not None:
            filters.append(GridConnection.status == status)
        if search is not None:
            escaped = escape_like_pattern(search.strip())
            if escaped:
                pattern = f'%{escaped}%'
                filters.append(
                    or_(
                        GridConnection.application_no.ilike(pattern, escape='\\'),
                        GridConnection.technical_conditions_no.ilike(
                            pattern, escape='\\'
                        ),
                    )
                )
        count_stmt = select(func.count()).select_from(GridConnection).where(*filters)
        count_result = await self._session.execute(count_stmt)
        total_items = int(count_result.scalar_one())
        if total_items == 0:
            return [], 0
        sort_column = _GRID_CONNECTION_SORT_COLUMNS[sort.sort_by]
        primary_order: UnaryExpression[object] = (
            sort_column.asc() if sort.sort_order == 'asc' else sort_column.desc()
        )
        items_stmt = (
            select(GridConnection)
            .where(*filters)
            .order_by(
                primary_order,
                GridConnection.grid_connection_id.asc(),
            )
            .limit(limit)
            .offset(offset)
        )
        items_result = await self._session.execute(items_stmt)
        items = list(items_result.scalars().all())
        logger.debug(
            f'[{self._model.__name__}] Retrieved {len(items)} '
            f'of {total_items} grid connections'
        )
        return items, total_items
