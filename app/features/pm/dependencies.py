from typing import Annotated

from fastapi import Depends

from app.core.dependencies import UnitOfWorkDep
from app.features.pm.services.permit_service import PermitService
from app.features.pm.services.project_document_service import ProjectDocumentService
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


def get_project_document_service(uow: UnitOfWorkDep) -> ProjectDocumentService:
    return ProjectDocumentService(uow)


ProjectDocumentServiceDep = Annotated[
    ProjectDocumentService, Depends(get_project_document_service)
]


def get_permit_service(uow: UnitOfWorkDep) -> PermitService:
    return PermitService(uow)


PermitServiceDep = Annotated[PermitService, Depends(get_permit_service)]
