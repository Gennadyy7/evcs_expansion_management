from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import ColumnElement, UnaryExpression, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from app.core.logging import get_logger
from app.core.query_params import SortParams
from app.core.repositories.sqlalchemy import SQLAlchemyRepository
from app.features.core.models import Program, Site
from app.features.pm.models import NetworkPlan
from app.features.reference.repositories.utils import escape_like_pattern

logger = get_logger(__name__)

_PROGRAM_SORT_COLUMNS: dict[str, InstrumentedAttribute[object]] = {
    'program_id': Program.program_id,
    'program_code': Program.program_code,
    'name_ru': Program.name_ru,
    'period_start': Program.period_start,
    'period_end': Program.period_end,
    'approved_budget_byn': Program.approved_budget_byn,
    'created_at': Program.created_at,
    'updated_at': Program.updated_at,
}


class ProgramRepository(SQLAlchemyRepository[Program, UUID]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Program, session)

    async def get_by_code(self, code: str) -> Program | None:
        logger.debug(f'[{self._model.__name__}] Fetching program by code: {code}')
        stmt = select(Program).where(Program.program_code == code)
        result = await self._session.execute(stmt)
        program = result.scalar_one_or_none()
        if program:
            logger.debug(f'[{self._model.__name__}] Found program with code: {code}')
        else:
            logger.debug(f'[{self._model.__name__}] Program with code {code} not found')
        return program

    async def has_linked_entities(self, program_id: UUID) -> bool:
        logger.debug(
            f'[{self._model.__name__}] Checking linked entities '
            f'for program_id={program_id}'
        )
        site_stmt = select(exists().where(Site.program_id == program_id))
        site_result = await self._session.execute(site_stmt)
        if bool(site_result.scalar()):
            return True

        plan_stmt = select(exists().where(NetworkPlan.program_id == program_id))
        plan_result = await self._session.execute(plan_stmt)
        return bool(plan_result.scalar())

    async def list_paginated(
        self,
        *,
        limit: int,
        offset: int,
        sort: SortParams,
        search: str | None = None,
    ) -> tuple[Sequence[Program], int]:
        logger.debug(
            f'[{self._model.__name__}] Listing programs '
            f'(limit={limit}, offset={offset}, sort={sort}, search={search!r})'
        )
        filters: list[ColumnElement[bool]] = []

        if search is not None:
            escaped = escape_like_pattern(search.strip())
            if escaped:
                pattern = f'%{escaped}%'
                filters.append(
                    or_(
                        Program.program_code.ilike(pattern, escape='\\'),
                        Program.name_ru.ilike(pattern, escape='\\'),
                    )
                )

        count_stmt = select(func.count()).select_from(Program).where(*filters)
        count_result = await self._session.execute(count_stmt)
        total_items = int(count_result.scalar_one())

        if total_items == 0:
            return [], 0

        sort_column = _PROGRAM_SORT_COLUMNS[sort.sort_by]
        primary_order: UnaryExpression[object] = (
            sort_column.asc() if sort.sort_order == 'asc' else sort_column.desc()
        )

        items_stmt = (
            select(Program)
            .where(*filters)
            .order_by(primary_order, Program.program_id.asc())
            .limit(limit)
            .offset(offset)
        )
        items_result = await self._session.execute(items_stmt)
        items = list(items_result.scalars().all())

        logger.debug(
            f'[{self._model.__name__}] Retrieved {len(items)} of {total_items} programs'
        )
        return items, total_items
