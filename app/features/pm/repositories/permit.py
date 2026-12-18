from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import ColumnElement, UnaryExpression, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from app.core.logging import get_logger
from app.core.query_params import SortParams
from app.core.repositories.sqlalchemy import SQLAlchemyRepository
from app.core.repositories.utils import build_sort_column_mapping, escape_like_pattern
from app.features.pm.constants import PERMIT_ALLOWED_SORT_COLUMNS, PermitStatus
from app.features.pm.models import Permit

logger = get_logger(__name__)

_PERMIT_SORT_COLUMNS: dict[str, InstrumentedAttribute[object]] = (
    build_sort_column_mapping(Permit, PERMIT_ALLOWED_SORT_COLUMNS)
)


class PermitRepository(SQLAlchemyRepository[Permit, UUID]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Permit, session)

    async def list_paginated(
        self,
        *,
        limit: int,
        offset: int,
        sort: SortParams,
        search: str | None = None,
        project_id: UUID | None = None,
        permit_type: str | None = None,
        status: PermitStatus | None = None,
        blocking: bool | None = None,
    ) -> tuple[Sequence[Permit], int]:
        logger.debug(
            f'[{self._model.__name__}] Listing permits '
            f'(limit={limit}, offset={offset}, sort={sort}, '
            f'search={search!r}, project_id={project_id}, '
            f'permit_type={permit_type!r}, status={status}, blocking={blocking})'
        )
        filters: list[ColumnElement[bool]] = []

        if project_id is not None:
            filters.append(Permit.project_id == project_id)
        if permit_type is not None:
            filters.append(Permit.permit_type == permit_type)
        if status is not None:
            filters.append(Permit.status == status)
        if blocking is not None:
            filters.append(Permit.blocking == blocking)

        if search is not None:
            escaped = escape_like_pattern(search.strip())
            if escaped:
                pattern = f'%{escaped}%'
                filters.append(
                    or_(
                        Permit.permit_type.ilike(pattern, escape='\\'),
                        Permit.issuing_authority.ilike(pattern, escape='\\'),
                    )
                )

        count_stmt = select(func.count()).select_from(Permit).where(*filters)
        count_result = await self._session.execute(count_stmt)
        total_items = int(count_result.scalar_one())

        if total_items == 0:
            return [], 0

        sort_column = _PERMIT_SORT_COLUMNS[sort.sort_by]
        primary_order: UnaryExpression[object] = (
            sort_column.asc() if sort.sort_order == 'asc' else sort_column.desc()
        )

        items_stmt = (
            select(Permit)
            .where(*filters)
            .order_by(primary_order, Permit.permit_id.asc())
            .limit(limit)
            .offset(offset)
        )
        items_result = await self._session.execute(items_stmt)
        items = list(items_result.scalars().all())

        logger.debug(
            f'[{self._model.__name__}] Retrieved {len(items)} of {total_items} permits'
        )
        return items, total_items
