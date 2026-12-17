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
    STAGE_EXECUTION_ALLOWED_SORT_COLUMNS,
    STAGE_EXECUTION_DEFAULT_SORT_BY,
    STAGE_EXECUTION_DEFAULT_SORT_ORDER,
    PmErrorCode,
    StageExecutionStatus,
)
from app.features.pm.messages import get_pm_message
from app.features.pm.models import StageExecution
from app.features.pm.schemas.stage_execution import (
    StageExecutionCreate,
    StageExecutionResponse,
    StageExecutionUpdate,
)
from app.unit_of_work.protocol import UnitOfWorkProtocol

logger = get_logger(__name__)


class StageExecutionService:
    def __init__(self, uow: UnitOfWorkProtocol) -> None:
        self._uow = uow

    async def get_stage_execution(
        self, stage_execution_id: UUID
    ) -> StageExecutionResponse:
        stage = await self._get_stage_execution_entity(stage_execution_id)
        return StageExecutionResponse.model_validate(stage)

    async def list_stage_executions(
        self,
        *,
        page: int,
        limit: int | None,
        sort_by: str | None,
        sort_order: str | None,
        search: str | None = None,
        project_id: UUID | None = None,
        stage_no: int | None = None,
        status: StageExecutionStatus | None = None,
    ) -> PaginatedResponse[StageExecutionResponse]:
        pagination = build_pagination_params(page=page, requested_limit=limit)
        sort = resolve_sort_params(
            sort_by=sort_by,
            sort_order=sort_order,
            allowed_columns=STAGE_EXECUTION_ALLOWED_SORT_COLUMNS,
            default_sort_by=STAGE_EXECUTION_DEFAULT_SORT_BY,
            default_sort_order=STAGE_EXECUTION_DEFAULT_SORT_ORDER,
        )
        items, total_items = await self._uow.stage_executions.list_paginated(
            limit=pagination.limit,
            offset=pagination.offset,
            sort=sort,
            search=search,
            project_id=project_id,
            stage_no=stage_no,
            status=status,
        )
        response_items = [StageExecutionResponse.model_validate(item) for item in items]
        return build_paginated_response(
            response_items,
            total_items=total_items,
            page=pagination.page,
            limit=pagination.limit,
        )

    async def create_stage_execution(
        self, payload: StageExecutionCreate
    ) -> StageExecutionResponse:
        existing = await self._uow.stage_executions.get_by_project_stage(
            payload.project_id, payload.stage_no
        )
        if existing is not None:
            self._raise_project_stage_already_exists(
                payload.project_id, payload.stage_no
            )

        await self._validate_references(
            project_id=payload.project_id,
            stage_no=payload.stage_no,
            responsible_organization_id=payload.responsible_organization_id,
        )

        self._validate_dates(
            payload.baseline_start,
            payload.baseline_finish,
            payload.actual_start,
            payload.actual_finish,
        )

        stage = StageExecution(
            project_id=payload.project_id,
            stage_no=payload.stage_no,
            status=payload.status,
            baseline_start=payload.baseline_start,
            baseline_finish=payload.baseline_finish,
            forecast_finish=payload.forecast_finish,
            actual_start=payload.actual_start,
            actual_finish=payload.actual_finish,
            responsible_organization_id=payload.responsible_organization_id,
            gate_approved_at=payload.gate_approved_at,
            gate_approved_by=payload.gate_approved_by,
            comments=payload.comments,
        )
        created = await self._uow.stage_executions.create(stage)
        await self._uow.commit()
        logger.info(
            f'Created stage execution '
            f'stage_execution_id={created.stage_execution_id}, '
            f'project_id={created.project_id}, stage_no={created.stage_no}'
        )
        return StageExecutionResponse.model_validate(created)

    async def update_stage_execution(
        self,
        stage_execution_id: UUID,
        payload: StageExecutionUpdate,
    ) -> StageExecutionResponse:
        stage = await self._get_stage_execution_entity(stage_execution_id)
        update_data = payload.model_dump(exclude_unset=True)
        if not update_data:
            return StageExecutionResponse.model_validate(stage)

        project_id_candidate = update_data.get('project_id')
        new_project_id = (
            stage.project_id if project_id_candidate is None else project_id_candidate
        )
        stage_no_candidate = update_data.get('stage_no')
        new_stage_no = (
            stage.stage_no if stage_no_candidate is None else stage_no_candidate
        )
        if (
            ('project_id' in update_data or 'stage_no' in update_data)
            and new_project_id is not None
            and new_stage_no is not None
            and (new_project_id != stage.project_id or new_stage_no != stage.stage_no)
        ):
            existing = await self._uow.stage_executions.get_by_project_stage(
                new_project_id, new_stage_no
            )
            if (
                existing is not None
                and existing.stage_execution_id != stage_execution_id
            ):
                self._raise_project_stage_already_exists(new_project_id, new_stage_no)

        await self._validate_references(
            project_id=update_data.get('project_id'),
            stage_no=update_data.get('stage_no'),
            responsible_organization_id=update_data.get('responsible_organization_id'),
        )

        stage.project_id = new_project_id
        stage.stage_no = new_stage_no
        if 'status' in update_data and update_data['status'] is not None:
            stage.status = update_data['status']

        simple_fields = (
            'baseline_start',
            'baseline_finish',
            'forecast_finish',
            'actual_start',
            'actual_finish',
            'responsible_organization_id',
            'gate_approved_at',
            'gate_approved_by',
            'comments',
        )
        for field in simple_fields:
            if field in update_data:
                setattr(stage, field, update_data[field])

        self._validate_dates(
            stage.baseline_start,
            stage.baseline_finish,
            stage.actual_start,
            stage.actual_finish,
            stage_execution_id=stage_execution_id,
        )

        updated = await self._uow.stage_executions.update(stage)
        await self._uow.commit()
        logger.info(
            f'Updated stage execution '
            f'stage_execution_id={updated.stage_execution_id}, '
            f'project_id={updated.project_id}, stage_no={updated.stage_no}'
        )
        return StageExecutionResponse.model_validate(updated)

    async def delete_stage_execution(self, stage_execution_id: UUID) -> None:
        stage = await self._get_stage_execution_entity(stage_execution_id)
        if await self._uow.stage_executions.has_linked_entities(stage_execution_id):
            self._raise_in_use(stage_execution_id)
        await self._uow.stage_executions.delete(stage)
        await self._uow.commit()
        logger.info(f'Deleted stage execution stage_execution_id={stage_execution_id}')

    async def _get_stage_execution_entity(
        self, stage_execution_id: UUID
    ) -> StageExecution:
        stage = await self._uow.stage_executions.get_by_id(stage_execution_id)
        if stage is None:
            self._raise_not_found(stage_execution_id)
        return stage

    async def _validate_references(
        self,
        *,
        project_id: UUID | None = None,
        stage_no: int | None = None,
        responsible_organization_id: UUID | None = None,
    ) -> None:
        if project_id is not None:
            project = await self._uow.projects.get_by_id(project_id)
            if project is None:
                self._raise_reference_not_found(
                    PmErrorCode.STAGE_EXECUTION_PROJECT_NOT_FOUND,
                    'project_id',
                    project_id,
                )
        if stage_no is not None:
            project_stage = await self._uow.project_stages.get_by_id(stage_no)
            if project_stage is None:
                self._raise_reference_not_found(
                    PmErrorCode.STAGE_EXECUTION_STAGE_NOT_FOUND,
                    'stage_no',
                    stage_no,
                )
        if responsible_organization_id is not None:
            organization = await self._uow.organizations.get_by_id(
                responsible_organization_id
            )
            if organization is None:
                self._raise_reference_not_found(
                    PmErrorCode.STAGE_EXECUTION_ORGANIZATION_NOT_FOUND,
                    'responsible_organization_id',
                    responsible_organization_id,
                )

    def _validate_dates(
        self,
        baseline_start: date | None,
        baseline_finish: date | None,
        actual_start: date | None,
        actual_finish: date | None,
        stage_execution_id: UUID | None = None,
    ) -> None:
        if (
            baseline_start is not None
            and baseline_finish is not None
            and baseline_finish < baseline_start
        ):
            self._raise_dates_invalid(stage_execution_id=stage_execution_id)
        if (
            actual_start is not None
            and actual_finish is not None
            and actual_finish < actual_start
        ):
            self._raise_dates_invalid(stage_execution_id=stage_execution_id)

    def _raise_not_found(self, stage_execution_id: UUID) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                'code': PmErrorCode.STAGE_EXECUTION_NOT_FOUND,
                'message': get_pm_message(PmErrorCode.STAGE_EXECUTION_NOT_FOUND),
                'stage_execution_id': str(stage_execution_id),
            },
        )

    def _raise_project_stage_already_exists(
        self, project_id: UUID, stage_no: int
    ) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                'code': PmErrorCode.STAGE_EXECUTION_PROJECT_STAGE_ALREADY_EXISTS,
                'message': get_pm_message(
                    PmErrorCode.STAGE_EXECUTION_PROJECT_STAGE_ALREADY_EXISTS
                ),
                'project_id': str(project_id),
                'stage_no': stage_no,
            },
        )

    def _raise_in_use(self, stage_execution_id: UUID) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                'code': PmErrorCode.STAGE_EXECUTION_IN_USE,
                'message': get_pm_message(PmErrorCode.STAGE_EXECUTION_IN_USE),
                'stage_execution_id': str(stage_execution_id),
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

    def _raise_dates_invalid(self, stage_execution_id: UUID | None = None) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                'code': PmErrorCode.STAGE_EXECUTION_DATES_INVALID,
                'message': get_pm_message(PmErrorCode.STAGE_EXECUTION_DATES_INVALID),
                **(
                    {'stage_execution_id': str(stage_execution_id)}
                    if stage_execution_id is not None
                    else {}
                ),
            },
        )
