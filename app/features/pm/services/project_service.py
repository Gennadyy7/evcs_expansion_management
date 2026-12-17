from datetime import date
from typing import NoReturn
from uuid import UUID

from fastapi import HTTPException, status

from app.core.logging import get_logger
from app.core.pagination import (
    PaginatedResponse,
    build_paginated_response,
    build_pagination_params,
)
from app.core.query_params import resolve_sort_params
from app.features.pm.constants import (
    PROJECT_ALLOWED_SORT_COLUMNS,
    PROJECT_DEFAULT_SORT_BY,
    PROJECT_DEFAULT_SORT_ORDER,
    PmErrorCode,
    ProjectStatus,
    ProjectType,
)
from app.features.pm.messages import get_pm_message
from app.features.pm.models import Project
from app.features.pm.schemas.project import (
    ProjectCreate,
    ProjectResponse,
    ProjectUpdate,
)
from app.unit_of_work.protocol import UnitOfWorkProtocol

logger = get_logger(__name__)


class ProjectService:
    def __init__(self, uow: UnitOfWorkProtocol) -> None:
        self._uow = uow

    async def get_project(self, project_id: UUID) -> ProjectResponse:
        project = await self._get_project_entity(project_id)
        return ProjectResponse.model_validate(project)

    async def list_projects(
        self,
        *,
        page: int,
        limit: int | None,
        sort_by: str | None,
        sort_order: str | None,
        search: str | None = None,
        site_id: UUID | None = None,
        project_type: ProjectType | None = None,
        status: ProjectStatus | None = None,
    ) -> PaginatedResponse[ProjectResponse]:
        pagination = build_pagination_params(page=page, requested_limit=limit)
        sort = resolve_sort_params(
            sort_by=sort_by,
            sort_order=sort_order,
            allowed_columns=PROJECT_ALLOWED_SORT_COLUMNS,
            default_sort_by=PROJECT_DEFAULT_SORT_BY,
            default_sort_order=PROJECT_DEFAULT_SORT_ORDER,
        )
        items, total_items = await self._uow.projects.list_paginated(
            limit=pagination.limit,
            offset=pagination.offset,
            sort=sort,
            search=search,
            site_id=site_id,
            project_type=project_type,
            status=status,
        )
        response_items = [ProjectResponse.model_validate(item) for item in items]
        return build_paginated_response(
            response_items,
            total_items=total_items,
            page=pagination.page,
            limit=pagination.limit,
        )

    async def create_project(self, payload: ProjectCreate) -> ProjectResponse:
        existing = await self._uow.projects.get_by_code(payload.project_code)
        if existing is not None:
            self._raise_code_already_exists(payload.project_code)

        await self._validate_references(site_id=payload.site_id)

        self._validate_dates(payload.baseline_start, payload.baseline_finish)

        project = Project(
            site_id=payload.site_id,
            project_code=payload.project_code,
            project_type=payload.project_type,
            name_ru=payload.name_ru,
            project_manager_user_id=payload.project_manager_user_id,
            baseline_start=payload.baseline_start,
            baseline_finish=payload.baseline_finish,
            forecast_finish=payload.forecast_finish,
            actual_finish=payload.actual_finish,
            status=payload.status,
        )
        created = await self._uow.projects.create(project)
        await self._uow.commit()
        logger.info(
            f'Created project project_id={created.project_id}, '
            f'project_code={created.project_code!r}'
        )
        return ProjectResponse.model_validate(created)

    async def update_project(
        self,
        project_id: UUID,
        payload: ProjectUpdate,
    ) -> ProjectResponse:
        project = await self._get_project_entity(project_id)
        update_data = payload.model_dump(exclude_unset=True)

        if not update_data:
            return ProjectResponse.model_validate(project)

        if 'project_code' in update_data and update_data['project_code'] is not None:
            new_code = str(update_data['project_code'])
            if new_code != project.project_code:
                existing = await self._uow.projects.get_by_code(new_code)
                if existing is not None and existing.project_id != project_id:
                    self._raise_code_already_exists(new_code)
            project.project_code = new_code

        if 'name_ru' in update_data and update_data['name_ru'] is not None:
            project.name_ru = str(update_data['name_ru'])

        await self._validate_references(site_id=update_data.get('site_id'))

        if 'site_id' in update_data and update_data['site_id'] is not None:
            project.site_id = update_data['site_id']

        if 'project_type' in update_data and update_data['project_type'] is not None:
            project.project_type = update_data['project_type']

        if 'status' in update_data and update_data['status'] is not None:
            project.status = update_data['status']

        simple_fields = (
            'project_manager_user_id',
            'baseline_start',
            'baseline_finish',
            'forecast_finish',
            'actual_finish',
        )
        for field in simple_fields:
            if field in update_data:
                setattr(project, field, update_data[field])

        self._validate_dates(
            project.baseline_start,
            project.baseline_finish,
            project_id=project_id,
        )

        updated = await self._uow.projects.update(project)
        await self._uow.commit()
        logger.info(
            f'Updated project project_id={updated.project_id}, '
            f'project_code={updated.project_code!r}'
        )
        return ProjectResponse.model_validate(updated)

    async def delete_project(self, project_id: UUID) -> None:
        project = await self._get_project_entity(project_id)

        if await self._uow.projects.has_linked_entities(project_id):
            self._raise_in_use(project_id)

        await self._uow.projects.delete(project)
        await self._uow.commit()
        logger.info(
            f'Deleted project project_id={project_id}, '
            f'project_code={project.project_code!r}'
        )

    async def _get_project_entity(self, project_id: UUID) -> Project:
        project = await self._uow.projects.get_by_id(project_id)
        if project is None:
            self._raise_not_found(project_id)
        return project

    async def _validate_references(
        self,
        *,
        site_id: UUID | None = None,
    ) -> None:
        if site_id is not None:
            site = await self._uow.sites.get_by_id(site_id)
            if site is None:
                self._raise_reference_not_found(
                    PmErrorCode.PROJECT_SITE_NOT_FOUND,
                    'site_id',
                    site_id,
                )

    def _validate_dates(
        self,
        baseline_start: date | None,
        baseline_finish: date | None,
        project_id: UUID | None = None,
    ) -> None:
        if (
            baseline_start is not None
            and baseline_finish is not None
            and baseline_finish < baseline_start
        ):
            self._raise_dates_invalid(project_id=project_id)

    def _raise_not_found(self, project_id: UUID) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                'code': PmErrorCode.PROJECT_NOT_FOUND,
                'message': get_pm_message(PmErrorCode.PROJECT_NOT_FOUND),
                'project_id': str(project_id),
            },
        )

    def _raise_code_already_exists(self, project_code: str) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                'code': PmErrorCode.PROJECT_CODE_ALREADY_EXISTS,
                'message': get_pm_message(PmErrorCode.PROJECT_CODE_ALREADY_EXISTS),
                'project_code': project_code,
            },
        )

    def _raise_in_use(self, project_id: UUID) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                'code': PmErrorCode.PROJECT_IN_USE,
                'message': get_pm_message(PmErrorCode.PROJECT_IN_USE),
                'project_id': str(project_id),
            },
        )

    def _raise_reference_not_found(
        self,
        code: PmErrorCode,
        field_name: str,
        field_value: object,
    ) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                'code': code,
                'message': get_pm_message(code),
                field_name: str(field_value),
            },
        )

    def _raise_dates_invalid(self, project_id: UUID | None = None) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                'code': PmErrorCode.PROJECT_DATES_INVALID,
                'message': get_pm_message(PmErrorCode.PROJECT_DATES_INVALID),
                **({'project_id': str(project_id)} if project_id is not None else {}),
            },
        )
