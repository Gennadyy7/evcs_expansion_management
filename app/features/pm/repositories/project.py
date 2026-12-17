from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import ColumnElement, UnaryExpression, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from app.core.logging import get_logger
from app.core.query_params import SortParams
from app.core.repositories.sqlalchemy import SQLAlchemyRepository
from app.core.repositories.utils import build_sort_column_mapping, escape_like_pattern
from app.features.finance.models import (
    BudgetRevision,
    CapexActual,
    CapexCommitment,
    CapexForecastEac,
    CapexPayment,
)
from app.features.pm.constants import (
    PROJECT_ALLOWED_SORT_COLUMNS,
    ProjectStatus,
    ProjectType,
)
from app.features.pm.models import (
    CommissioningTest,
    ConstructionWork,
    Contract,
    Issue,
    Permit,
    Project,
    ProjectDocument,
    ProjectScope,
    PurchaseOrder,
    StageExecution,
)

logger = get_logger(__name__)

_PROJECT_SORT_COLUMNS: dict[str, InstrumentedAttribute[object]] = (
    build_sort_column_mapping(Project, PROJECT_ALLOWED_SORT_COLUMNS)
)


class ProjectRepository(SQLAlchemyRepository[Project, UUID]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Project, session)

    async def get_by_code(self, project_code: str) -> Project | None:
        logger.debug(
            f'[{self._model.__name__}] Fetching project by code: {project_code}'
        )
        stmt = select(Project).where(Project.project_code == project_code)
        result = await self._session.execute(stmt)
        project = result.scalar_one_or_none()
        if project:
            logger.debug(
                f'[{self._model.__name__}] Found project with code: {project_code}'
            )
        else:
            logger.debug(
                f'[{self._model.__name__}] Project with code {project_code} not found'
            )
        return project

    async def has_linked_entities(self, project_id: UUID) -> bool:
        logger.debug(
            f'[{self._model.__name__}] Checking linked entities for project_id={project_id}'
        )
        checks = [
            select(exists().where(StageExecution.project_id == project_id)),
            select(exists().where(ProjectScope.project_id == project_id)),
            select(exists().where(ProjectDocument.project_id == project_id)),
            select(exists().where(Permit.project_id == project_id)),
            select(exists().where(Contract.project_id == project_id)),
            select(exists().where(PurchaseOrder.project_id == project_id)),
            select(exists().where(ConstructionWork.project_id == project_id)),
            select(exists().where(CommissioningTest.project_id == project_id)),
            select(exists().where(Issue.project_id == project_id)),
            select(exists().where(BudgetRevision.project_id == project_id)),
            select(exists().where(CapexCommitment.project_id == project_id)),
            select(exists().where(CapexActual.project_id == project_id)),
            select(exists().where(CapexPayment.project_id == project_id)),
            select(exists().where(CapexForecastEac.project_id == project_id)),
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
        site_id: UUID | None = None,
        project_type: ProjectType | None = None,
        status: ProjectStatus | None = None,
    ) -> tuple[Sequence[Project], int]:
        logger.debug(
            f'[{self._model.__name__}] Listing projects '
            f'(limit={limit}, offset={offset}, sort={sort}, '
            f'search={search!r}, site_id={site_id}, '
            f'project_type={project_type}, status={status})'
        )
        filters: list[ColumnElement[bool]] = []

        if site_id is not None:
            filters.append(Project.site_id == site_id)
        if project_type is not None:
            filters.append(Project.project_type == project_type)
        if status is not None:
            filters.append(Project.status == status)

        if search is not None:
            escaped = escape_like_pattern(search.strip())
            if escaped:
                pattern = f'%{escaped}%'
                filters.append(
                    or_(
                        Project.project_code.ilike(pattern, escape='\\'),
                        Project.name_ru.ilike(pattern, escape='\\'),
                    )
                )

        count_stmt = select(func.count()).select_from(Project).where(*filters)
        count_result = await self._session.execute(count_stmt)
        total_items = int(count_result.scalar_one())

        if total_items == 0:
            return [], 0

        sort_column = _PROJECT_SORT_COLUMNS[sort.sort_by]
        primary_order: UnaryExpression[object] = (
            sort_column.asc() if sort.sort_order == 'asc' else sort_column.desc()
        )

        items_stmt = (
            select(Project)
            .where(*filters)
            .order_by(primary_order, Project.project_id.asc())
            .limit(limit)
            .offset(offset)
        )
        items_result = await self._session.execute(items_stmt)
        items = list(items_result.scalars().all())

        logger.debug(
            f'[{self._model.__name__}] Retrieved {len(items)} of {total_items} projects'
        )
        return items, total_items
