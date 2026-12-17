from typing import Annotated

from fastapi import Depends

from app.core.dependencies import UnitOfWorkDep
from app.features.pm.services.project_service import ProjectService
from app.features.pm.services.stage_execution_service import StageExecutionService


def get_project_service(uow: UnitOfWorkDep) -> ProjectService:
    return ProjectService(uow)


ProjectServiceDep = Annotated[ProjectService, Depends(get_project_service)]


def get_stage_execution_service(uow: UnitOfWorkDep) -> StageExecutionService:
    return StageExecutionService(uow)


StageExecutionServiceDep = Annotated[
    StageExecutionService, Depends(get_stage_execution_service)
]
