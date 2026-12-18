from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import ColumnElement, UnaryExpression, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from app.core.logging import get_logger
from app.core.query_params import SortParams
from app.core.repositories.sqlalchemy import SQLAlchemyRepository
from app.core.repositories.utils import build_sort_column_mapping, escape_like_pattern
from app.features.pm.constants import PROJECT_DOCUMENT_ALLOWED_SORT_COLUMNS
from app.features.pm.models import (
    CommissioningTest,
    Delivery,
    Permit,
    ProjectDocument,
)

logger = get_logger(__name__)

_PROJECT_DOCUMENT_SORT_COLUMNS: dict[str, InstrumentedAttribute[object]] = (
    build_sort_column_mapping(ProjectDocument, PROJECT_DOCUMENT_ALLOWED_SORT_COLUMNS)
)


class ProjectDocumentRepository(SQLAlchemyRepository[ProjectDocument, UUID]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(ProjectDocument, session)

    async def has_linked_entities(self, document_id: UUID) -> bool:
        logger.debug(
            f'[{self._model.__name__}] Checking linked entities '
            f'for document_id={document_id}'
        )
        checks = [
            select(exists().where(Permit.document_id == document_id)),
            select(exists().where(Delivery.acceptance_document_id == document_id)),
            select(exists().where(CommissioningTest.document_id == document_id)),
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
        stage_execution_id: UUID | None = None,
        doc_type: str | None = None,
        is_mandatory: bool | None = None,
        accepted: bool | None = None,
    ) -> tuple[Sequence[ProjectDocument], int]:
        logger.debug(
            f'[{self._model.__name__}] Listing project documents '
            f'(limit={limit}, offset={offset}, sort={sort}, '
            f'search={search!r}, project_id={project_id}, '
            f'stage_execution_id={stage_execution_id}, doc_type={doc_type!r}, '
            f'is_mandatory={is_mandatory}, accepted={accepted})'
        )
        filters: list[ColumnElement[bool]] = []

        if project_id is not None:
            filters.append(ProjectDocument.project_id == project_id)
        if stage_execution_id is not None:
            filters.append(ProjectDocument.stage_execution_id == stage_execution_id)
        if doc_type is not None:
            filters.append(ProjectDocument.doc_type == doc_type)
        if is_mandatory is not None:
            filters.append(ProjectDocument.is_mandatory == is_mandatory)
        if accepted is not None:
            filters.append(ProjectDocument.accepted == accepted)

        if search is not None:
            escaped = escape_like_pattern(search.strip())
            if escaped:
                pattern = f'%{escaped}%'
                filters.append(
                    or_(
                        ProjectDocument.doc_number.ilike(pattern, escape='\\'),
                        ProjectDocument.doc_type.ilike(pattern, escape='\\'),
                    )
                )

        count_stmt = select(func.count()).select_from(ProjectDocument).where(*filters)
        count_result = await self._session.execute(count_stmt)
        total_items = int(count_result.scalar_one())

        if total_items == 0:
            return [], 0

        sort_column = _PROJECT_DOCUMENT_SORT_COLUMNS[sort.sort_by]
        primary_order: UnaryExpression[object] = (
            sort_column.asc() if sort.sort_order == 'asc' else sort_column.desc()
        )

        items_stmt = (
            select(ProjectDocument)
            .where(*filters)
            .order_by(primary_order, ProjectDocument.document_id.asc())
            .limit(limit)
            .offset(offset)
        )
        items_result = await self._session.execute(items_stmt)
        items = list(items_result.scalars().all())

        logger.debug(
            f'[{self._model.__name__}] Retrieved {len(items)} '
            f'of {total_items} project documents'
        )
        return items, total_items
