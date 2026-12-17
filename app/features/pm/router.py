from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Path, Query, Response, status

from app.core.pagination import PageLimitQuery, PaginatedResponse
from app.features.pm.constants import ProjectStatus, ProjectType, StageExecutionStatus
from app.features.pm.dependencies import ProjectServiceDep, StageExecutionServiceDep
from app.features.pm.schemas.project import (
    ProjectCreate,
    ProjectResponse,
    ProjectUpdate,
)
from app.features.pm.schemas.stage_execution import (
    StageExecutionCreate,
    StageExecutionResponse,
    StageExecutionUpdate,
)

router = APIRouter(prefix='/pm')

_PROJECTS_TAG = 'PM: Projects'
_STAGE_EXECUTIONS_TAG = 'PM: Stage Executions'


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


# Stage Executions


@router.get(
    '/stage-executions',
    response_model=PaginatedResponse[StageExecutionResponse],
    tags=[_STAGE_EXECUTIONS_TAG],
    summary='List stage executions with pagination, sorting, search and filtering',
)
async def list_stage_executions(
    service: StageExecutionServiceDep,
    page: Annotated[int, Query(ge=1, description='Page number')] = 1,
    limit: PageLimitQuery = None,
    sort_by: Annotated[
        str | None,
        Query(
            description=(
                'Sort field (stage_execution_id, stage_no, status, baseline_start, '
                'baseline_finish, forecast_finish, actual_start, actual_finish, '
                'gate_approved_at, created_at, updated_at)'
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
            description='Search by stage comments',
        ),
    ] = None,
    project_id: Annotated[
        UUID | None,
        Query(description='Filter by project ID'),
    ] = None,
    stage_no: Annotated[
        int | None,
        Query(ge=0, description='Filter by stage number'),
    ] = None,
    status: Annotated[
        StageExecutionStatus | None,
        Query(description='Filter by stage status'),
    ] = None,
) -> PaginatedResponse[StageExecutionResponse]:
    return await service.list_stage_executions(
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        search=search,
        project_id=project_id,
        stage_no=stage_no,
        status=status,
    )


@router.get(
    '/stage-executions/{stage_execution_id}',
    response_model=StageExecutionResponse,
    tags=[_STAGE_EXECUTIONS_TAG],
    summary='Get stage execution by ID',
)
async def get_stage_execution(
    service: StageExecutionServiceDep,
    stage_execution_id: Annotated[
        UUID, Path(description='Unique stage execution identifier')
    ],
) -> StageExecutionResponse:
    return await service.get_stage_execution(stage_execution_id)


@router.post(
    '/stage-executions',
    response_model=StageExecutionResponse,
    status_code=status.HTTP_201_CREATED,
    tags=[_STAGE_EXECUTIONS_TAG],
    summary='Create a new stage execution',
)
async def create_stage_execution(
    service: StageExecutionServiceDep,
    payload: StageExecutionCreate,
) -> StageExecutionResponse:
    return await service.create_stage_execution(payload)


@router.patch(
    '/stage-executions/{stage_execution_id}',
    response_model=StageExecutionResponse,
    tags=[_STAGE_EXECUTIONS_TAG],
    summary='Partially update a stage execution',
)
async def update_stage_execution(
    service: StageExecutionServiceDep,
    stage_execution_id: Annotated[
        UUID, Path(description='Unique stage execution identifier')
    ],
    payload: StageExecutionUpdate,
) -> StageExecutionResponse:
    return await service.update_stage_execution(stage_execution_id, payload)


@router.delete(
    '/stage-executions/{stage_execution_id}',
    status_code=status.HTTP_204_NO_CONTENT,
    tags=[_STAGE_EXECUTIONS_TAG],
    summary='Delete a stage execution',
)
async def delete_stage_execution(
    service: StageExecutionServiceDep,
    stage_execution_id: Annotated[
        UUID, Path(description='Unique stage execution identifier')
    ],
) -> Response:
    await service.delete_stage_execution(stage_execution_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
