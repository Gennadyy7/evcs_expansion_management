from typing import Annotated

from fastapi import Depends

from app.core.dependencies import UnitOfWorkDep
from app.features.pm.services.project_service import ProjectService


def get_project_service(uow: UnitOfWorkDep) -> ProjectService:
    return ProjectService(uow)


ProjectServiceDep = Annotated[ProjectService, Depends(get_project_service)]
