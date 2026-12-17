from typing import Annotated

from fastapi import Depends

from app.core.dependencies import UnitOfWorkDep
from app.features.core.services.charging_station_service import (
    ChargingStationService,
)
from app.features.core.services.connector_service import ConnectorService
from app.features.core.services.evse_service import EvseService
from app.features.core.services.grid_connection_service import (
    GridConnectionService,
)
from app.features.core.services.organization_service import (
    OrganizationService,
)
from app.features.core.services.program_service import ProgramService
from app.features.core.services.site_capacity_history_service import (
    SiteCapacityHistoryService,
)
from app.features.core.services.site_service import SiteService


def get_organization_service(uow: UnitOfWorkDep) -> OrganizationService:
    return OrganizationService(uow)


OrganizationServiceDep = Annotated[
    OrganizationService, Depends(get_organization_service)
]


def get_program_service(uow: UnitOfWorkDep) -> ProgramService:
    return ProgramService(uow)


ProgramServiceDep = Annotated[ProgramService, Depends(get_program_service)]


def get_site_service(uow: UnitOfWorkDep) -> SiteService:
    return SiteService(uow)


SiteServiceDep = Annotated[SiteService, Depends(get_site_service)]


def get_charging_station_service(
    uow: UnitOfWorkDep,
) -> ChargingStationService:
    return ChargingStationService(uow)


ChargingStationServiceDep = Annotated[
    ChargingStationService, Depends(get_charging_station_service)
]


def get_evse_service(uow: UnitOfWorkDep) -> EvseService:
    return EvseService(uow)


EvseServiceDep = Annotated[EvseService, Depends(get_evse_service)]


def get_grid_connection_service(
    uow: UnitOfWorkDep,
) -> GridConnectionService:
    return GridConnectionService(uow)


GridConnectionServiceDep = Annotated[
    GridConnectionService, Depends(get_grid_connection_service)
]


def get_connector_service(uow: UnitOfWorkDep) -> ConnectorService:
    return ConnectorService(uow)


ConnectorServiceDep = Annotated[ConnectorService, Depends(get_connector_service)]


def get_site_capacity_history_service(
    uow: UnitOfWorkDep,
) -> SiteCapacityHistoryService:
    return SiteCapacityHistoryService(uow)


SiteCapacityHistoryServiceDep = Annotated[
    SiteCapacityHistoryService, Depends(get_site_capacity_history_service)
]
