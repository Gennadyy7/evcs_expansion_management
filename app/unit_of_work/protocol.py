from types import TracebackType
from typing import Protocol, Self

from app.features.core.repositories.charging_station import (
    ChargingStationRepository,
)
from app.features.core.repositories.connector import ConnectorRepository
from app.features.core.repositories.evse import EvseRepository
from app.features.core.repositories.grid_connection import (
    GridConnectionRepository,
)
from app.features.core.repositories.organization import OrganizationRepository
from app.features.core.repositories.program import ProgramRepository
from app.features.core.repositories.site import SiteRepository
from app.features.core.repositories.site_capacity_history import (
    SiteCapacityHistoryRepository,
)
from app.features.pm.repositories.permit import PermitRepository
from app.features.pm.repositories.project import ProjectRepository
from app.features.pm.repositories.project_document import ProjectDocumentRepository
from app.features.pm.repositories.stage_execution import StageExecutionRepository
from app.features.reference.repositories.charger_type import (
    ChargerTypeRepository,
)
from app.features.reference.repositories.connector_type import (
    ConnectorTypeRepository,
)
from app.features.reference.repositories.cost_category import (
    CostCategoryRepository,
)
from app.features.reference.repositories.project_stage import (
    ProjectStageRepository,
)
from app.features.reference.repositories.region import RegionRepository
from app.features.reference.repositories.site_type import SiteTypeRepository


class UnitOfWorkProtocol(Protocol):
    @property
    def charger_types(self) -> ChargerTypeRepository: ...

    @property
    def charging_stations(self) -> ChargingStationRepository: ...

    @property
    def connector_types(self) -> ConnectorTypeRepository: ...

    @property
    def connectors(self) -> ConnectorRepository: ...

    @property
    def cost_categories(self) -> CostCategoryRepository: ...

    @property
    def evses(self) -> EvseRepository: ...

    @property
    def grid_connections(self) -> GridConnectionRepository: ...

    @property
    def organizations(self) -> OrganizationRepository: ...

    @property
    def permits(self) -> PermitRepository: ...

    @property
    def programs(self) -> ProgramRepository: ...

    @property
    def project_documents(self) -> ProjectDocumentRepository: ...

    @property
    def project_stages(self) -> ProjectStageRepository: ...

    @property
    def projects(self) -> ProjectRepository: ...

    @property
    def regions(self) -> RegionRepository: ...

    @property
    def site_capacity_history(self) -> SiteCapacityHistoryRepository: ...

    @property
    def site_types(self) -> SiteTypeRepository: ...

    @property
    def sites(self) -> SiteRepository: ...

    @property
    def stage_executions(self) -> StageExecutionRepository: ...

    async def __aenter__(self) -> Self: ...

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> bool | None: ...

    async def commit(self) -> None: ...

    async def rollback(self) -> None: ...
