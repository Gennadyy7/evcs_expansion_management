from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import ColumnElement, UnaryExpression, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from app.core.logging import get_logger
from app.core.query_params import SortParams
from app.core.repositories.sqlalchemy import SQLAlchemyRepository
from app.features.core.constants import SiteStatus
from app.features.core.models import (
    ChargingStation,
    GridConnection,
    Site,
    SiteCapacityHistory,
)
from app.features.finance.models import OpexEntry, RevenueEntry
from app.features.integration.models import ExternalIdentity
from app.features.pm.models import Project
from app.features.reference.repositories.utils import escape_like_pattern

logger = get_logger(__name__)

_SITE_SORT_COLUMNS: dict[str, InstrumentedAttribute[object]] = {
    'site_id': Site.site_id,
    'site_code': Site.site_code,
    'name_ru': Site.name_ru,
    'site_status': Site.site_status,
    'investment_priority': Site.investment_priority,
    'planned_go_live': Site.planned_go_live,
    'actual_go_live': Site.actual_go_live,
    'created_at': Site.created_at,
    'updated_at': Site.updated_at,
}


class SiteRepository(SQLAlchemyRepository[Site, UUID]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Site, session)

    async def get_by_code(self, site_code: str) -> Site | None:
        logger.debug(f'[{self._model.__name__}] Fetching site by code: {site_code}')
        stmt = select(Site).where(Site.site_code == site_code)
        result = await self._session.execute(stmt)
        site = result.scalar_one_or_none()
        if site:
            logger.debug(f'[{self._model.__name__}] Found site with code: {site_code}')
        else:
            logger.debug(
                f'[{self._model.__name__}] Site with code {site_code} not found'
            )
        return site

    async def has_linked_entities(self, site_id: UUID) -> bool:
        logger.debug(
            f'[{self._model.__name__}] Checking linked entities for site_id={site_id}'
        )
        checks = [
            select(exists().where(ChargingStation.site_id == site_id)),
            select(exists().where(GridConnection.site_id == site_id)),
            select(exists().where(SiteCapacityHistory.site_id == site_id)),
            select(exists().where(Project.site_id == site_id)),
            select(exists().where(OpexEntry.site_id == site_id)),
            select(exists().where(RevenueEntry.site_id == site_id)),
            select(exists().where(ExternalIdentity.site_id == site_id)),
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
        search: str | None = None,
        region_id: int | None = None,
        site_type_id: int | None = None,
        site_status: SiteStatus | None = None,
        program_id: UUID | None = None,
        investment_priority: int | None = None,
    ) -> tuple[Sequence[Site], int]:
        logger.debug(
            f'[{self._model.__name__}] Listing sites '
            f'(limit={limit}, offset={offset}, sort={sort}, '
            f'search={search!r}, region_id={region_id}, '
            f'site_type_id={site_type_id}, site_status={site_status}, '
            f'program_id={program_id}, '
            f'investment_priority={investment_priority})'
        )
        filters: list[ColumnElement[bool]] = []

        if region_id is not None:
            filters.append(Site.region_id == region_id)
        if site_type_id is not None:
            filters.append(Site.site_type_id == site_type_id)
        if site_status is not None:
            filters.append(Site.site_status == site_status)
        if program_id is not None:
            filters.append(Site.program_id == program_id)
        if investment_priority is not None:
            filters.append(Site.investment_priority == investment_priority)

        if search is not None:
            escaped = escape_like_pattern(search.strip())
            if escaped:
                pattern = f'%{escaped}%'
                filters.append(
                    or_(
                        Site.site_code.ilike(pattern, escape='\\'),
                        Site.name_ru.ilike(pattern, escape='\\'),
                        Site.address_ru.ilike(pattern, escape='\\'),
                    )
                )

        count_stmt = select(func.count()).select_from(Site).where(*filters)
        count_result = await self._session.execute(count_stmt)
        total_items = int(count_result.scalar_one())

        if total_items == 0:
            return [], 0

        sort_column = _SITE_SORT_COLUMNS[sort.sort_by]
        primary_order: UnaryExpression[object] = (
            sort_column.asc() if sort.sort_order == 'asc' else sort_column.desc()
        )

        items_stmt = (
            select(Site)
            .where(*filters)
            .order_by(primary_order, Site.site_id.asc())
            .limit(limit)
            .offset(offset)
        )
        items_result = await self._session.execute(items_stmt)
        items = list(items_result.scalars().all())

        logger.debug(
            f'[{self._model.__name__}] Retrieved {len(items)} of {total_items} sites'
        )
        return items, total_items
