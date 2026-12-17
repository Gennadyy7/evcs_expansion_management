from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Path, Query, Response, status

from app.core.pagination import PageLimitQuery, PaginatedResponse
from app.features.pm.constants import ProjectStatus, ProjectType
from app.features.pm.dependencies import ProjectServiceDep
from app.features.pm.schemas.project import (
    ProjectCreate,
    ProjectResponse,
    ProjectUpdate,
)

router = APIRouter(prefix='/pm')

_PROJECTS_TAG = 'PM: Projects'


# Projects


@router.get(
    '/projects',
    response_model=PaginatedResponse[ProjectResponse],
    tags=[_PROJECTS_TAG],
    summary='List projects with pagination, sorting, search and filtering',
)
async def list_projects(
    service: ProjectServiceDep,
    page: Annotated[int, Query(ge=1, description='Page number')] = 1,
    limit: PageLimitQuery = None,
    sort_by: Annotated[
        str | None,
        Query(
            description=(
                'Sort field (project_id, project_code, project_type, name_ru, '
                'status, baseline_start, baseline_finish, forecast_finish, '
                'actual_finish, created_at, updated_at)'
            )
        ),
    ] = None,
    sort_order: Annotated[
        str | None,
        Query(description='Sort direction (asc, desc)'),
    ] = None,
    search: Annotated[
        str | None,
        Query(
            min_length=1,
            max_length=100,
            description='Search by project code or name',
        ),
    ] = None,
    site_id: Annotated[
        UUID | None,
        Query(description='Filter by site ID'),
    ] = None,
    project_type: Annotated[
        ProjectType | None,
        Query(description='Filter by project type'),
    ] = None,
    status: Annotated[
        ProjectStatus | None,
        Query(description='Filter by project status'),
    ] = None,
) -> PaginatedResponse[ProjectResponse]:
    return await service.list_projects(
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        search=search,
        site_id=site_id,
        project_type=project_type,
        status=status,
    )


@router.get(
    '/projects/{project_id}',
    response_model=ProjectResponse,
    tags=[_PROJECTS_TAG],
    summary='Get project by ID',
)
async def get_project(
    service: ProjectServiceDep,
    project_id: Annotated[UUID, Path(description='Unique project identifier')],
) -> ProjectResponse:
    return await service.get_project(project_id)


@router.post(
    '/projects',
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    tags=[_PROJECTS_TAG],
    summary='Create a new project',
)
async def create_project(
    service: ProjectServiceDep,
    payload: ProjectCreate,
) -> ProjectResponse:
    return await service.create_project(payload)


@router.patch(
    '/projects/{project_id}',
    response_model=ProjectResponse,
    tags=[_PROJECTS_TAG],
    summary='Partially update a project',
)
async def update_project(
    service: ProjectServiceDep,
    project_id: Annotated[UUID, Path(description='Unique project identifier')],
    payload: ProjectUpdate,
) -> ProjectResponse:
    return await service.update_project(project_id, payload)


@router.delete(
    '/projects/{project_id}',
    status_code=status.HTTP_204_NO_CONTENT,
    tags=[_PROJECTS_TAG],
    summary='Delete a project',
)
async def delete_project(
    service: ProjectServiceDep,
    project_id: Annotated[UUID, Path(description='Unique project identifier')],
) -> Response:
    await service.delete_project(project_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
