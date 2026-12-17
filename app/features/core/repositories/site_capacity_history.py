from collections.abc import Sequence
from datetime import datetime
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
    SITE_CAPACITY_ALLOWED_SORT_COLUMNS,
)
from app.features.core.models import SiteCapacityHistory

logger = get_logger(__name__)

_SITE_CAPACITY_SORT_COLUMNS: dict[str, InstrumentedAttribute[object]] = (
    build_sort_column_mapping(SiteCapacityHistory, SITE_CAPACITY_ALLOWED_SORT_COLUMNS)
)


class SiteCapacityHistoryRepository(SQLAlchemyRepository[SiteCapacityHistory, UUID]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(SiteCapacityHistory, session)

    async def get_overlapping(
        self,
        site_id: UUID,
        valid_from: datetime,
        valid_to: datetime | None,
        exclude_id: UUID | None = None,
    ) -> SiteCapacityHistory | None:
        """Find a record whose validity period overlaps [valid_from, valid_to).

        Mirrors the semantics of the ``site_capacity_no_overlap`` EXCLUDE
        constraint (tstzrange '[)'): a NULL boundary means an open-ended
        period. Two half-open periods overlap iff each starts strictly before
        the other ends; touching boundaries (valid_to == valid_from) do not
        overlap.
        """
        logger.debug(
            f'[{self._model.__name__}] Checking period overlap for '
            f'site_id={site_id}, valid_from={valid_from}, valid_to={valid_to}, '
            f'exclude_id={exclude_id}'
        )
        filters: list[ColumnElement[bool]] = [
            SiteCapacityHistory.site_id == site_id,
            or_(
                SiteCapacityHistory.valid_to.is_(None),
                SiteCapacityHistory.valid_to > valid_from,
            ),
        ]
        if valid_to is not None:
            filters.append(SiteCapacityHistory.valid_from < valid_to)
        if exclude_id is not None:
            filters.append(SiteCapacityHistory.site_capacity_id != exclude_id)
        stmt = select(SiteCapacityHistory).where(*filters).limit(1)
        result = await self._session.execute(stmt)
        overlapping = result.scalar_one_or_none()
        if overlapping:
            logger.debug(
                f'[{self._model.__name__}] Found overlapping record '
                f'site_capacity_id={overlapping.site_capacity_id}'
            )
        return overlapping

    async def list_paginated(
        self,
        *,
        limit: int,
        offset: int,
        sort: SortParams,
        search: str | None = None,
        site_id: UUID | None = None,
        is_current: bool | None = None,
    ) -> tuple[Sequence[SiteCapacityHistory], int]:
        logger.debug(
            f'[{self._model.__name__}] Listing site capacity history '
            f'(limit={limit}, offset={offset}, sort={sort}, '
            f'search={search!r}, site_id={site_id}, is_current={is_current})'
        )
        filters: list[ColumnElement[bool]] = []
        if site_id is not None:
            filters.append(SiteCapacityHistory.site_id == site_id)
        if is_current is not None:
            if is_current:
                filters.append(SiteCapacityHistory.valid_to.is_(None))
            else:
                filters.append(SiteCapacityHistory.valid_to.is_not(None))
        if search is not None:
            escaped = escape_like_pattern(search.strip())
            if escaped:
                pattern = f'%{escaped}%'
                filters.append(
                    SiteCapacityHistory.change_reason.ilike(pattern, escape='\\')
                )
        count_stmt = (
            select(func.count()).select_from(SiteCapacityHistory).where(*filters)
        )
        count_result = await self._session.execute(count_stmt)
        total_items = int(count_result.scalar_one())
        if total_items == 0:
            return [], 0
        sort_column = _SITE_CAPACITY_SORT_COLUMNS[sort.sort_by]
        primary_order: UnaryExpression[object] = (
            sort_column.asc() if sort.sort_order == 'asc' else sort_column.desc()
        )
        items_stmt = (
            select(SiteCapacityHistory)
            .where(*filters)
            .order_by(
                primary_order,
                SiteCapacityHistory.site_capacity_id.asc(),
            )
            .limit(limit)
            .offset(offset)
        )
        items_result = await self._session.execute(items_stmt)
        items = list(items_result.scalars().all())
        logger.debug(
            f'[{self._model.__name__}] Retrieved {len(items)} '
            f'of {total_items} site capacity history records'
        )
        return items, total_items
