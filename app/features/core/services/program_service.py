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
from app.core.unit_of_work.protocol import UnitOfWorkProtocol
from app.features.core.constants import (
    PROGRAM_ALLOWED_SORT_COLUMNS,
    PROGRAM_DEFAULT_SORT_BY,
    PROGRAM_DEFAULT_SORT_ORDER,
    CoreErrorCode,
)
from app.features.core.messages import get_core_message
from app.features.core.models import Program
from app.features.core.schemas.program import (
    ProgramCreate,
    ProgramResponse,
    ProgramUpdate,
)

logger = get_logger(__name__)


class ProgramService:
    def __init__(self, uow: UnitOfWorkProtocol) -> None:
        self._uow = uow

    async def get_program(self, program_id: UUID) -> ProgramResponse:
        program = await self._get_program_entity(program_id)
        return ProgramResponse.model_validate(program)

    async def list_programs(
        self,
        *,
        page: int,
        limit: int | None,
        sort_by: str | None,
        sort_order: str | None,
        search: str | None = None,
    ) -> PaginatedResponse[ProgramResponse]:
        pagination = build_pagination_params(page=page, requested_limit=limit)
        sort = resolve_sort_params(
            sort_by=sort_by,
            sort_order=sort_order,
            allowed_columns=PROGRAM_ALLOWED_SORT_COLUMNS,
            default_sort_by=PROGRAM_DEFAULT_SORT_BY,
            default_sort_order=PROGRAM_DEFAULT_SORT_ORDER,
        )
        items, total_items = await self._uow.programs.list_paginated(
            limit=pagination.limit,
            offset=pagination.offset,
            sort=sort,
            search=search,
        )
        response_items = [ProgramResponse.model_validate(item) for item in items]
        return build_paginated_response(
            response_items,
            total_items=total_items,
            page=pagination.page,
            limit=pagination.limit,
        )

    async def create_program(self, payload: ProgramCreate) -> ProgramResponse:
        existing = await self._uow.programs.get_by_code(payload.program_code)
        if existing is not None:
            self._raise_code_already_exists(payload.program_code)

        if (
            payload.period_start is not None
            and payload.period_end is not None
            and payload.period_end < payload.period_start
        ):
            self._raise_period_invalid()

        program = Program(
            program_code=payload.program_code,
            name_ru=payload.name_ru,
            period_start=payload.period_start,
            period_end=payload.period_end,
            approved_budget_byn=payload.approved_budget_byn,
        )
        created = await self._uow.programs.create(program)
        await self._uow.commit()
        logger.info(
            f'Created program '
            f'program_id={created.program_id}, '
            f'program_code={created.program_code!r}'
        )
        return ProgramResponse.model_validate(created)

    async def update_program(
        self,
        program_id: UUID,
        payload: ProgramUpdate,
    ) -> ProgramResponse:
        program = await self._get_program_entity(program_id)
        update_data = payload.model_dump(exclude_unset=True)

        if not update_data:
            return ProgramResponse.model_validate(program)

        if 'program_code' in update_data and update_data['program_code'] is not None:
            new_code = str(update_data['program_code'])
            if new_code != program.program_code:
                existing = await self._uow.programs.get_by_code(new_code)
                if existing is not None and existing.program_id != program_id:
                    self._raise_code_already_exists(new_code)
            program.program_code = new_code

        if 'name_ru' in update_data and update_data['name_ru'] is not None:
            program.name_ru = str(update_data['name_ru'])

        if 'period_start' in update_data:
            program.period_start = update_data['period_start']

        if 'period_end' in update_data:
            program.period_end = update_data['period_end']

        if 'approved_budget_byn' in update_data:
            program.approved_budget_byn = update_data['approved_budget_byn']

        if (
            program.period_start is not None
            and program.period_end is not None
            and program.period_end < program.period_start
        ):
            self._raise_period_invalid(program_id)

        updated = await self._uow.programs.update(program)
        await self._uow.commit()
        logger.info(
            f'Updated program '
            f'program_id={updated.program_id}, '
            f'program_code={updated.program_code!r}'
        )
        return ProgramResponse.model_validate(updated)

    async def delete_program(self, program_id: UUID) -> None:
        program = await self._get_program_entity(program_id)

        if await self._uow.programs.has_linked_entities(program_id):
            self._raise_in_use(program_id)

        await self._uow.programs.delete(program)
        await self._uow.commit()
        logger.info(
            f'Deleted program '
            f'program_id={program_id}, '
            f'program_code={program.program_code!r}'
        )

    async def _get_program_entity(self, program_id: UUID) -> Program:
        program = await self._uow.programs.get_by_id(program_id)
        if program is None:
            self._raise_not_found(program_id)
        return program

    def _raise_not_found(self, program_id: UUID) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                'code': CoreErrorCode.PROGRAM_NOT_FOUND,
                'message': get_core_message(CoreErrorCode.PROGRAM_NOT_FOUND),
                'program_id': str(program_id),
            },
        )

    def _raise_code_already_exists(self, program_code: str) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                'code': CoreErrorCode.PROGRAM_CODE_ALREADY_EXISTS,
                'message': get_core_message(CoreErrorCode.PROGRAM_CODE_ALREADY_EXISTS),
                'program_code': program_code,
            },
        )

    def _raise_period_invalid(self, program_id: UUID | None = None) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                'code': CoreErrorCode.PROGRAM_PERIOD_INVALID,
                'message': get_core_message(CoreErrorCode.PROGRAM_PERIOD_INVALID),
                **({'program_id': str(program_id)} if program_id is not None else {}),
            },
        )

    def _raise_in_use(self, program_id: UUID) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                'code': CoreErrorCode.PROGRAM_IN_USE,
                'message': get_core_message(CoreErrorCode.PROGRAM_IN_USE),
                'program_id': str(program_id),
            },
        )
