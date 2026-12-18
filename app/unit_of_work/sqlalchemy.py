from types import TracebackType
from typing import Self

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.logging import get_logger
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
from app.unit_of_work.protocol import UnitOfWorkProtocol
from app.unit_of_work.repository_descriptor import RepositoryDescriptor

logger = get_logger(__name__)


class SQLAlchemyUnitOfWork(UnitOfWorkProtocol):
    charger_types = RepositoryDescriptor(ChargerTypeRepository)
    charging_stations = RepositoryDescriptor(ChargingStationRepository)
    connector_types = RepositoryDescriptor(ConnectorTypeRepository)
    connectors = RepositoryDescriptor(ConnectorRepository)
    cost_categories = RepositoryDescriptor(CostCategoryRepository)
    evses = RepositoryDescriptor(EvseRepository)
    grid_connections = RepositoryDescriptor(GridConnectionRepository)
    organizations = RepositoryDescriptor(OrganizationRepository)
    permits = RepositoryDescriptor(PermitRepository)
    programs = RepositoryDescriptor(ProgramRepository)
    project_documents = RepositoryDescriptor(ProjectDocumentRepository)
    project_stages = RepositoryDescriptor(ProjectStageRepository)
    projects = RepositoryDescriptor(ProjectRepository)
    regions = RepositoryDescriptor(RegionRepository)
    site_capacity_history = RepositoryDescriptor(SiteCapacityHistoryRepository)
    site_types = RepositoryDescriptor(SiteTypeRepository)
    sites = RepositoryDescriptor(SiteRepository)
    stage_executions = RepositoryDescriptor(StageExecutionRepository)

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory
        self._session: AsyncSession | None = None
        self._committed = False
        logger.debug('SQLAlchemyUnitOfWork initialized with session factory')

    async def __aenter__(self) -> Self:
        logger.debug('Entering UnitOfWork context: opening new database session')
        self._session = self._session_factory()
        assert self._session is not None
        logger.debug(
            f'Database session opened successfully. '
            f'Session ID: {hex(id(self._session))}'
        )
        self._committed = False
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        session_id = hex(id(self._session)) if self._session else 'None'
        logger.debug(f'Exiting UnitOfWork context for Session ID: {session_id}')
        try:
            if exc_type is not None:
                logger.warning(
                    f'Exception detected inside UnitOfWork '
                    f'[Session ID: {session_id}]. '
                    f'Type: {exc_type.__name__}, Value: {exc_val}. '
                    'Triggering rollback.'
                )
                await self.rollback()
            elif not self._committed:
                logger.debug(
                    f'UnitOfWork exiting without commit '
                    f'for Session ID: {session_id}. Triggering rollback.'
                )
                await self.rollback()
        finally:
            assert self._session is not None
            logger.debug(f'Closing database session. Session ID: {session_id}')
            await self._session.close()
            self._session = None
            logger.debug(f'Database session closed. Session ID: {session_id}')

    async def commit(self) -> None:
        if self._session:
            session_id = hex(id(self._session))
            logger.debug(f'Executing SQL COMMIT for Session ID: {session_id}')
            await self._session.commit()
            self._committed = True
            logger.debug(
                f'SQL COMMIT executed successfully for Session ID: {session_id}'
            )
        else:
            logger.warning('Commit attempted on a missing or inactive session')

    async def rollback(self) -> None:
        if self._session:
            session_id = hex(id(self._session))
            logger.debug(f'Executing SQL ROLLBACK for Session ID: {session_id}')
            await self._session.rollback()
            logger.debug(
                f'SQL ROLLBACK executed successfully for Session ID: {session_id}'
            )
        else:
            logger.warning('Rollback attempted on a missing or inactive session')
