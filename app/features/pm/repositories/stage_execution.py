from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import ColumnElement, UnaryExpression, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from app.core.logging import get_logger
from app.core.query_params import SortParams
from app.core.repositories.sqlalchemy import SQLAlchemyRepository
from app.core.repositories.utils import build_sort_column_mapping, escape_like_pattern
from app.features.pm.constants import (
    STAGE_EXECUTION_ALLOWED_SORT_COLUMNS,
    StageExecutionStatus,
)
from app.features.pm.models import (
    Issue,
    ProjectDocument,
    StageDependency,
    StageExecution,
)

logger = get_logger(__name__)

_STAGE_EXECUTION_SORT_COLUMNS: dict[str, InstrumentedAttribute[object]] = (
    build_sort_column_mapping(StageExecution, STAGE_EXECUTION_ALLOWED_SORT_COLUMNS)
)


class StageExecutionRepository(SQLAlchemyRepository[StageExecution, UUID]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(StageExecution, session)

    async def get_by_project_stage(
        self, project_id: UUID, stage_no: int
    ) -> StageExecution | None:
        logger.debug(
            f'[{self._model.__name__}] Fetching stage by '
            f'project_id={project_id}, stage_no={stage_no}'
        )
        stmt = select(StageExecution).where(
            StageExecution.project_id == project_id,
            StageExecution.stage_no == stage_no,
        )
        result = await self._session.execute(stmt)
        stage = result.scalar_one_or_none()
        if stage:
            logger.debug(
                f'[{self._model.__name__}] Found stage '
                f'stage_execution_id={stage.stage_execution_id}'
            )
        else:
            logger.debug(
                f'[{self._model.__name__}] Stage for project_id={project_id}, '
                f'stage_no={stage_no} not found'
            )
        return stage

    async def has_linked_entities(self, stage_execution_id: UUID) -> bool:
        logger.debug(
            f'[{self._model.__name__}] Checking linked entities '
            f'for stage_execution_id={stage_execution_id}'
        )
        checks = [
            select(
                exists().where(
                    or_(
                        StageDependency.predecessor_stage_id == stage_execution_id,
                        StageDependency.successor_stage_id == stage_execution_id,
                    )
                )
            ),
            select(
                exists().where(ProjectDocument.stage_execution_id == stage_execution_id)
            ),
            select(exists().where(Issue.stage_execution_id == stage_execution_id)),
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
        project_id: UUID | None = None,
        stage_no: int | None = None,
        status: StageExecutionStatus | None = None,
    ) -> tuple[Sequence[StageExecution], int]:
        logger.debug(
            f'[{self._model.__name__}] Listing stage executions '
            f'(limit={limit}, offset={offset}, sort={sort}, '
            f'search={search!r}, project_id={project_id}, '
            f'stage_no={stage_no}, status={status})'
        )
        filters: list[ColumnElement[bool]] = []

        if project_id is not None:
            filters.append(StageExecution.project_id == project_id)
        if stage_no is not None:
            filters.append(StageExecution.stage_no == stage_no)
        if status is not None:
            filters.append(StageExecution.status == status)

        if search is not None:
            escaped = escape_like_pattern(search.strip())
            if escaped:
                pattern = f'%{escaped}%'
                filters.append(StageExecution.comments.ilike(pattern, escape='\\'))

        count_stmt = select(func.count()).select_from(StageExecution).where(*filters)
        count_result = await self._session.execute(count_stmt)
        total_items = int(count_result.scalar_one())

        if total_items == 0:
            return [], 0

        sort_column = _STAGE_EXECUTION_SORT_COLUMNS[sort.sort_by]
        primary_order: UnaryExpression[object] = (
            sort_column.asc() if sort.sort_order == 'asc' else sort_column.desc()
        )

        items_stmt = (
            select(StageExecution)
            .where(*filters)
            .order_by(primary_order, StageExecution.stage_execution_id.asc())
            .limit(limit)
            .offset(offset)
        )
        items_result = await self._session.execute(items_stmt)
        items = list(items_result.scalars().all())

        logger.debug(
            f'[{self._model.__name__}] Retrieved {len(items)} '
            f'of {total_items} stage executions'
        )
        return items, total_items
