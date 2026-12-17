from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Path, Query, Response, status

from app.core.pagination import PageLimitQuery, PaginatedResponse
from app.features.core.constants import (
    CurrentKind,
    EvseLifecycleStatus,
    GridConnectionStatus,
    OrganizationKind,
    SiteStatus,
    StationLifecycleStatus,
)
from app.features.core.dependencies import (
    ChargingStationServiceDep,
    ConnectorServiceDep,
    EvseServiceDep,
    GridConnectionServiceDep,
    OrganizationServiceDep,
    ProgramServiceDep,
    SiteCapacityHistoryServiceDep,
    SiteServiceDep,
)
from app.features.core.schemas.charging_station import (
    ChargingStationCreate,
    ChargingStationResponse,
    ChargingStationUpdate,
)
from app.features.core.schemas.connector import (
    ConnectorCreate,
    ConnectorResponse,
    ConnectorUpdate,
)
from app.features.core.schemas.evse import (
    EvseCreate,
    EvseResponse,
    EvseUpdate,
)
from app.features.core.schemas.grid_connection import (
    GridConnectionCreate,
    GridConnectionResponse,
    GridConnectionUpdate,
)
from app.features.core.schemas.organization import (
    OrganizationCreate,
    OrganizationResponse,
    OrganizationUpdate,
)
from app.features.core.schemas.program import (
    ProgramCreate,
    ProgramResponse,
    ProgramUpdate,
)
from app.features.core.schemas.site import (
    SiteCreate,
    SiteResponse,
    SiteUpdate,
)
from app.features.core.schemas.site_capacity_history import (
    SiteCapacityHistoryCreate,
    SiteCapacityHistoryResponse,
    SiteCapacityHistoryUpdate,
)

router = APIRouter(prefix='/core')

_ORGANIZATIONS_TAG = 'Core: Organizations'
_PROGRAMS_TAG = 'Core: Programs'
_SITES_TAG = 'Core: Sites'
_STATIONS_TAG = 'Core: Charging Stations'
_EVSES_TAG = 'Core: EVSEs'
_GRID_CONNECTIONS_TAG = 'Core: Grid Connections'
_CONNECTORS_TAG = 'Core: Connectors'
_SITE_CAPACITY_HISTORY_TAG = 'Core: Site Capacity History'


# Organizations


@router.get(
    '/organizations',
    response_model=PaginatedResponse[OrganizationResponse],
    tags=[_ORGANIZATIONS_TAG],
    summary=('List organizations with pagination, sorting, search and filtering'),
)
async def list_organizations(
    service: OrganizationServiceDep,
    page: Annotated[int, Query(ge=1, description='Page number')] = 1,
    limit: PageLimitQuery = None,
    sort_by: Annotated[
        str | None,
        Query(
            description=(
                'Sort field (organization_id, legal_name, '
                'registration_code, organization_kind, '
                'created_at, updated_at)'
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
            description='Search by legal name or registration code',
        ),
    ] = None,
    organization_kind: Annotated[
        OrganizationKind | None,
        Query(
            description=(
                'Filter by organization kind '
                '(owner, contractor, vendor, utility, other)'
            )
        ),
    ] = None,
) -> PaginatedResponse[OrganizationResponse]:
    return await service.list_organizations(
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        search=search,
        organization_kind=organization_kind,
    )


@router.get(
    '/organizations/{organization_id}',
    response_model=OrganizationResponse,
    tags=[_ORGANIZATIONS_TAG],
    summary='Get organization by ID',
)
async def get_organization(
    service: OrganizationServiceDep,
    organization_id: Annotated[
        UUID, Path(description='Unique organization identifier')
    ],
) -> OrganizationResponse:
    return await service.get_organization(organization_id)


@router.post(
    '/organizations',
    response_model=OrganizationResponse,
    status_code=status.HTTP_201_CREATED,
    tags=[_ORGANIZATIONS_TAG],
    summary='Create a new organization',
)
async def create_organization(
    service: OrganizationServiceDep,
    payload: OrganizationCreate,
) -> OrganizationResponse:
    return await service.create_organization(payload)


@router.patch(
    '/organizations/{organization_id}',
    response_model=OrganizationResponse,
    tags=[_ORGANIZATIONS_TAG],
    summary='Partially update an organization',
)
async def update_organization(
    service: OrganizationServiceDep,
    organization_id: Annotated[
        UUID, Path(description='Unique organization identifier')
    ],
    payload: OrganizationUpdate,
) -> OrganizationResponse:
    return await service.update_organization(organization_id, payload)


@router.delete(
    '/organizations/{organization_id}',
    status_code=status.HTTP_204_NO_CONTENT,
    tags=[_ORGANIZATIONS_TAG],
    summary='Delete an organization',
)
async def delete_organization(
    service: OrganizationServiceDep,
    organization_id: Annotated[
        UUID, Path(description='Unique organization identifier')
    ],
) -> Response:
    await service.delete_organization(organization_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Programs


@router.get(
    '/programs',
    response_model=PaginatedResponse[ProgramResponse],
    tags=[_PROGRAMS_TAG],
    summary='List programs with pagination, sorting and search',
)
async def list_programs(
    service: ProgramServiceDep,
    page: Annotated[int, Query(ge=1, description='Page number')] = 1,
    limit: PageLimitQuery = None,
    sort_by: Annotated[
        str | None,
        Query(
            description=(
                'Sort field (program_id, program_code, name_ru, '
                'period_start, period_end, approved_budget_byn, '
                'created_at, updated_at)'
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
            description='Search by program code or name',
        ),
    ] = None,
) -> PaginatedResponse[ProgramResponse]:
    return await service.list_programs(
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        search=search,
    )


@router.get(
    '/programs/{program_id}',
    response_model=ProgramResponse,
    tags=[_PROGRAMS_TAG],
    summary='Get program by ID',
)
async def get_program(
    service: ProgramServiceDep,
    program_id: Annotated[UUID, Path(description='Unique program identifier')],
) -> ProgramResponse:
    return await service.get_program(program_id)


@router.post(
    '/programs',
    response_model=ProgramResponse,
    status_code=status.HTTP_201_CREATED,
    tags=[_PROGRAMS_TAG],
    summary='Create a new program',
)
async def create_program(
    service: ProgramServiceDep,
    payload: ProgramCreate,
) -> ProgramResponse:
    return await service.create_program(payload)


@router.patch(
    '/programs/{program_id}',
    response_model=ProgramResponse,
    tags=[_PROGRAMS_TAG],
    summary='Partially update a program',
)
async def update_program(
    service: ProgramServiceDep,
    program_id: Annotated[UUID, Path(description='Unique program identifier')],
    payload: ProgramUpdate,
) -> ProgramResponse:
    return await service.update_program(program_id, payload)


@router.delete(
    '/programs/{program_id}',
    status_code=status.HTTP_204_NO_CONTENT,
    tags=[_PROGRAMS_TAG],
    summary='Delete a program',
)
async def delete_program(
    service: ProgramServiceDep,
    program_id: Annotated[UUID, Path(description='Unique program identifier')],
) -> Response:
    await service.delete_program(program_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Sites


@router.get(
    '/sites',
    response_model=PaginatedResponse[SiteResponse],
    tags=[_SITES_TAG],
    summary='List sites with pagination, sorting, search and filtering',
)
async def list_sites(
    service: SiteServiceDep,
    page: Annotated[int, Query(ge=1, description='Page number')] = 1,
    limit: PageLimitQuery = None,
    sort_by: Annotated[
        str | None,
        Query(
            description=(
                'Sort field (site_id, site_code, name_ru, site_status, '
                'investment_priority, planned_go_live, actual_go_live, '
                'created_at, updated_at)'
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
            description='Search by site code, name or address',
        ),
    ] = None,
    region_id: Annotated[
        int | None,
        Query(gt=0, description='Filter by region ID'),
    ] = None,
    site_type_id: Annotated[
        int | None,
        Query(gt=0, description='Filter by site type ID'),
    ] = None,
    site_status: Annotated[
        SiteStatus | None,
        Query(description='Filter by site lifecycle status'),
    ] = None,
    program_id: Annotated[
        UUID | None,
        Query(description='Filter by program ID'),
    ] = None,
    investment_priority: Annotated[
        int | None,
        Query(ge=1, le=3, description='Filter by investment priority (1-3)'),
    ] = None,
) -> PaginatedResponse[SiteResponse]:
    return await service.list_sites(
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        search=search,
        region_id=region_id,
        site_type_id=site_type_id,
        site_status=site_status,
        program_id=program_id,
        investment_priority=investment_priority,
    )


@router.get(
    '/sites/{site_id}',
    response_model=SiteResponse,
    tags=[_SITES_TAG],
    summary='Get site by ID',
)
async def get_site(
    service: SiteServiceDep,
    site_id: Annotated[UUID, Path(description='Unique site identifier')],
) -> SiteResponse:
    return await service.get_site(site_id)


@router.post(
    '/sites',
    response_model=SiteResponse,
    status_code=status.HTTP_201_CREATED,
    tags=[_SITES_TAG],
    summary='Create a new site',
)
async def create_site(
    service: SiteServiceDep,
    payload: SiteCreate,
) -> SiteResponse:
    return await service.create_site(payload)


@router.patch(
    '/sites/{site_id}',
    response_model=SiteResponse,
    tags=[_SITES_TAG],
    summary='Partially update a site',
)
async def update_site(
    service: SiteServiceDep,
    site_id: Annotated[UUID, Path(description='Unique site identifier')],
    payload: SiteUpdate,
) -> SiteResponse:
    return await service.update_site(site_id, payload)


@router.delete(
    '/sites/{site_id}',
    status_code=status.HTTP_204_NO_CONTENT,
    tags=[_SITES_TAG],
    summary='Delete a site',
)
async def delete_site(
    service: SiteServiceDep,
    site_id: Annotated[UUID, Path(description='Unique site identifier')],
) -> Response:
    await service.delete_site(site_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Charging Stations


@router.get(
    '/charging-stations',
    response_model=PaginatedResponse[ChargingStationResponse],
    tags=[_STATIONS_TAG],
    summary=('List charging stations with pagination, sorting, search and filtering'),
)
async def list_stations(
    service: ChargingStationServiceDep,
    page: Annotated[int, Query(ge=1, description='Page number')] = 1,
    limit: PageLimitQuery = None,
    sort_by: Annotated[
        str | None,
        Query(
            description=(
                'Sort field (station_id, station_code, '
                'rated_total_power_kw, installed_at, commissioned_at, '
                'retired_at, lifecycle_status, created_at, updated_at)'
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
            description=(
                'Search by station code, manufacturer, model or serial number'
            ),
        ),
    ] = None,
    site_id: Annotated[
        UUID | None,
        Query(description='Filter by site ID'),
    ] = None,
    charger_type_id: Annotated[
        int | None,
        Query(gt=0, description='Filter by charger type ID'),
    ] = None,
    lifecycle_status: Annotated[
        StationLifecycleStatus | None,
        Query(description='Filter by station lifecycle status'),
    ] = None,
) -> PaginatedResponse[ChargingStationResponse]:
    return await service.list_stations(
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        search=search,
        site_id=site_id,
        charger_type_id=charger_type_id,
        lifecycle_status=lifecycle_status,
    )


@router.get(
    '/charging-stations/{station_id}',
    response_model=ChargingStationResponse,
    tags=[_STATIONS_TAG],
    summary='Get charging station by ID',
)
async def get_station(
    service: ChargingStationServiceDep,
    station_id: Annotated[UUID, Path(description='Unique charging station identifier')],
) -> ChargingStationResponse:
    return await service.get_station(station_id)


@router.post(
    '/charging-stations',
    response_model=ChargingStationResponse,
    status_code=status.HTTP_201_CREATED,
    tags=[_STATIONS_TAG],
    summary='Create a new charging station',
)
async def create_station(
    service: ChargingStationServiceDep,
    payload: ChargingStationCreate,
) -> ChargingStationResponse:
    return await service.create_station(payload)


@router.patch(
    '/charging-stations/{station_id}',
    response_model=ChargingStationResponse,
    tags=[_STATIONS_TAG],
    summary='Partially update a charging station',
)
async def update_station(
    service: ChargingStationServiceDep,
    station_id: Annotated[UUID, Path(description='Unique charging station identifier')],
    payload: ChargingStationUpdate,
) -> ChargingStationResponse:
    return await service.update_station(station_id, payload)


@router.delete(
    '/charging-stations/{station_id}',
    status_code=status.HTTP_204_NO_CONTENT,
    tags=[_STATIONS_TAG],
    summary='Delete a charging station',
)
async def delete_station(
    service: ChargingStationServiceDep,
    station_id: Annotated[UUID, Path(description='Unique charging station identifier')],
) -> Response:
    await service.delete_station(station_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# EVSEs


@router.get(
    '/evses',
    response_model=PaginatedResponse[EvseResponse],
    tags=[_EVSES_TAG],
    summary='List EVSEs with pagination, sorting, search and filtering',
)
async def list_evses(
    service: EvseServiceDep,
    page: Annotated[int, Query(ge=1, description='Page number')] = 1,
    limit: PageLimitQuery = None,
    sort_by: Annotated[
        str | None,
        Query(
            description=(
                'Sort field (evse_id, evse_code, position_number, '
                'nominal_power_kw, current_kind, commissioned_at, '
                'retired_at, lifecycle_status, created_at, updated_at)'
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
            description='Search by EVSE code',
        ),
    ] = None,
    station_id: Annotated[
        UUID | None,
        Query(description='Filter by station ID'),
    ] = None,
    current_kind: Annotated[
        CurrentKind | None,
        Query(description='Filter by current kind (AC, DC)'),
    ] = None,
    lifecycle_status: Annotated[
        EvseLifecycleStatus | None,
        Query(description='Filter by EVSE lifecycle status'),
    ] = None,
) -> PaginatedResponse[EvseResponse]:
    return await service.list_evses(
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        search=search,
        station_id=station_id,
        current_kind=current_kind,
        lifecycle_status=lifecycle_status,
    )


@router.get(
    '/evses/{evse_id}',
    response_model=EvseResponse,
    tags=[_EVSES_TAG],
    summary='Get EVSE by ID',
)
async def get_evse(
    service: EvseServiceDep,
    evse_id: Annotated[UUID, Path(description='Unique EVSE identifier')],
) -> EvseResponse:
    return await service.get_evse(evse_id)


@router.post(
    '/evses',
    response_model=EvseResponse,
    status_code=status.HTTP_201_CREATED,
    tags=[_EVSES_TAG],
    summary='Create a new EVSE',
)
async def create_evse(
    service: EvseServiceDep,
    payload: EvseCreate,
) -> EvseResponse:
    return await service.create_evse(payload)


@router.patch(
    '/evses/{evse_id}',
    response_model=EvseResponse,
    tags=[_EVSES_TAG],
    summary='Partially update an EVSE',
)
async def update_evse(
    service: EvseServiceDep,
    evse_id: Annotated[UUID, Path(description='Unique EVSE identifier')],
    payload: EvseUpdate,
) -> EvseResponse:
    return await service.update_evse(evse_id, payload)


@router.delete(
    '/evses/{evse_id}',
    status_code=status.HTTP_204_NO_CONTENT,
    tags=[_EVSES_TAG],
    summary='Delete an EVSE',
)
async def delete_evse(
    service: EvseServiceDep,
    evse_id: Annotated[UUID, Path(description='Unique EVSE identifier')],
) -> Response:
    await service.delete_evse(evse_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Grid Connections


@router.get(
    '/grid-connections',
    response_model=PaginatedResponse[GridConnectionResponse],
    tags=[_GRID_CONNECTIONS_TAG],
    summary=('List grid connections with pagination, sorting, search and filtering'),
)
async def list_grid_connections(
    service: GridConnectionServiceDep,
    page: Annotated[int, Query(ge=1, description='Page number')] = 1,
    limit: PageLimitQuery = None,
    sort_by: Annotated[
        str | None,
        Query(
            description=(
                'Sort field (grid_connection_id, application_no, '
                'technical_conditions_no, requested_power_kw, '
                'contracted_power_kw, approved_power_kw, '
                'planned_energization_date, actual_energization_date, '
                'status, created_at, updated_at)'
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
            description=('Search by application number or technical conditions number'),
        ),
    ] = None,
    site_id: Annotated[
        UUID | None,
        Query(description='Filter by site ID'),
    ] = None,
    utility_id: Annotated[
        UUID | None,
        Query(description='Filter by utility organization ID'),
    ] = None,
    status: Annotated[
        GridConnectionStatus | None,
        Query(description='Filter by grid connection status'),
    ] = None,
) -> PaginatedResponse[GridConnectionResponse]:
    return await service.list_grid_connections(
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        search=search,
        site_id=site_id,
        utility_id=utility_id,
        status=status,
    )


@router.get(
    '/grid-connections/{grid_connection_id}',
    response_model=GridConnectionResponse,
    tags=[_GRID_CONNECTIONS_TAG],
    summary='Get grid connection by ID',
)
async def get_grid_connection(
    service: GridConnectionServiceDep,
    grid_connection_id: Annotated[
        UUID, Path(description='Unique grid connection identifier')
    ],
) -> GridConnectionResponse:
    return await service.get_grid_connection(grid_connection_id)


@router.post(
    '/grid-connections',
    response_model=GridConnectionResponse,
    status_code=status.HTTP_201_CREATED,
    tags=[_GRID_CONNECTIONS_TAG],
    summary='Create a new grid connection',
)
async def create_grid_connection(
    service: GridConnectionServiceDep,
    payload: GridConnectionCreate,
) -> GridConnectionResponse:
    return await service.create_grid_connection(payload)


@router.patch(
    '/grid-connections/{grid_connection_id}',
    response_model=GridConnectionResponse,
    tags=[_GRID_CONNECTIONS_TAG],
    summary='Partially update a grid connection',
)
async def update_grid_connection(
    service: GridConnectionServiceDep,
    grid_connection_id: Annotated[
        UUID, Path(description='Unique grid connection identifier')
    ],
    payload: GridConnectionUpdate,
) -> GridConnectionResponse:
    return await service.update_grid_connection(grid_connection_id, payload)


@router.delete(
    '/grid-connections/{grid_connection_id}',
    status_code=status.HTTP_204_NO_CONTENT,
    tags=[_GRID_CONNECTIONS_TAG],
    summary='Delete a grid connection',
)
async def delete_grid_connection(
    service: GridConnectionServiceDep,
    grid_connection_id: Annotated[
        UUID, Path(description='Unique grid connection identifier')
    ],
) -> Response:
    await service.delete_grid_connection(grid_connection_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Connectors


@router.get(
    '/connectors',
    response_model=PaginatedResponse[ConnectorResponse],
    tags=[_CONNECTORS_TAG],
    summary='List connectors with pagination, sorting and filtering',
)
async def list_connectors(
    service: ConnectorServiceDep,
    page: Annotated[int, Query(ge=1, description='Page number')] = 1,
    limit: PageLimitQuery = None,
    sort_by: Annotated[
        str | None,
        Query(
            description=(
                'Sort field (connector_id, connector_no, '
                'rated_power_kw, created_at, updated_at)'
            )
        ),
    ] = None,
    sort_order: Annotated[
        str | None,
        Query(description='Sort direction (asc, desc)'),
    ] = None,
    evse_id: Annotated[
        UUID | None,
        Query(description='Filter by EVSE ID'),
    ] = None,
    connector_type_id: Annotated[
        int | None,
        Query(gt=0, description='Filter by connector type ID'),
    ] = None,
) -> PaginatedResponse[ConnectorResponse]:
    return await service.list_connectors(
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        evse_id=evse_id,
        connector_type_id=connector_type_id,
    )


@router.get(
    '/connectors/{connector_id}',
    response_model=ConnectorResponse,
    tags=[_CONNECTORS_TAG],
    summary='Get connector by ID',
)
async def get_connector(
    service: ConnectorServiceDep,
    connector_id: Annotated[UUID, Path(description='Unique connector identifier')],
) -> ConnectorResponse:
    return await service.get_connector(connector_id)


@router.post(
    '/connectors',
    response_model=ConnectorResponse,
    status_code=status.HTTP_201_CREATED,
    tags=[_CONNECTORS_TAG],
    summary='Create a new connector',
)
async def create_connector(
    service: ConnectorServiceDep,
    payload: ConnectorCreate,
) -> ConnectorResponse:
    return await service.create_connector(payload)


@router.patch(
    '/connectors/{connector_id}',
    response_model=ConnectorResponse,
    tags=[_CONNECTORS_TAG],
    summary='Partially update a connector',
)
async def update_connector(
    service: ConnectorServiceDep,
    connector_id: Annotated[UUID, Path(description='Unique connector identifier')],
    payload: ConnectorUpdate,
) -> ConnectorResponse:
    return await service.update_connector(connector_id, payload)


@router.delete(
    '/connectors/{connector_id}',
    status_code=status.HTTP_204_NO_CONTENT,
    tags=[_CONNECTORS_TAG],
    summary='Delete a connector',
)
async def delete_connector(
    service: ConnectorServiceDep,
    connector_id: Annotated[UUID, Path(description='Unique connector identifier')],
) -> Response:
    await service.delete_connector(connector_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Site Capacity History


@router.get(
    '/site-capacity-history',
    response_model=PaginatedResponse[SiteCapacityHistoryResponse],
    tags=[_SITE_CAPACITY_HISTORY_TAG],
    summary=(
        'List site capacity history with pagination, sorting, search and filtering'
    ),
)
async def list_site_capacity_history(
    service: SiteCapacityHistoryServiceDep,
    page: Annotated[int, Query(ge=1, description='Page number')] = 1,
    limit: PageLimitQuery = None,
    sort_by: Annotated[
        str | None,
        Query(
            description=(
                'Sort field (site_capacity_id, valid_from, valid_to, '
                'installed_station_power_kw, simultaneous_power_limit_kw, '
                'grid_limit_kw, ports_count, created_at, updated_at)'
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
            description='Search by capacity change reason',
        ),
    ] = None,
    site_id: Annotated[
        UUID | None,
        Query(description='Filter by site ID'),
    ] = None,
    is_current: Annotated[
        bool | None,
        Query(description='Filter by current records (valid_to is null)'),
    ] = None,
) -> PaginatedResponse[SiteCapacityHistoryResponse]:
    return await service.list_site_capacity_history(
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        search=search,
        site_id=site_id,
        is_current=is_current,
    )


@router.get(
    '/site-capacity-history/{site_capacity_id}',
    response_model=SiteCapacityHistoryResponse,
    tags=[_SITE_CAPACITY_HISTORY_TAG],
    summary='Get site capacity history record by ID',
)
async def get_site_capacity_history(
    service: SiteCapacityHistoryServiceDep,
    site_capacity_id: Annotated[
        UUID, Path(description='Unique capacity history record identifier')
    ],
) -> SiteCapacityHistoryResponse:
    return await service.get_site_capacity_history(site_capacity_id)


@router.post(
    '/site-capacity-history',
    response_model=SiteCapacityHistoryResponse,
    status_code=status.HTTP_201_CREATED,
    tags=[_SITE_CAPACITY_HISTORY_TAG],
    summary='Create a new site capacity history record',
)
async def create_site_capacity_history(
    service: SiteCapacityHistoryServiceDep,
    payload: SiteCapacityHistoryCreate,
) -> SiteCapacityHistoryResponse:
    return await service.create_site_capacity_history(payload)


@router.patch(
    '/site-capacity-history/{site_capacity_id}',
    response_model=SiteCapacityHistoryResponse,
    tags=[_SITE_CAPACITY_HISTORY_TAG],
    summary='Partially update a site capacity history record',
)
async def update_site_capacity_history(
    service: SiteCapacityHistoryServiceDep,
    site_capacity_id: Annotated[
        UUID, Path(description='Unique capacity history record identifier')
    ],
    payload: SiteCapacityHistoryUpdate,
) -> SiteCapacityHistoryResponse:
    return await service.update_site_capacity_history(site_capacity_id, payload)


@router.delete(
    '/site-capacity-history/{site_capacity_id}',
    status_code=status.HTTP_204_NO_CONTENT,
    tags=[_SITE_CAPACITY_HISTORY_TAG],
    summary='Delete a site capacity history record',
)
async def delete_site_capacity_history(
    service: SiteCapacityHistoryServiceDep,
    site_capacity_id: Annotated[
        UUID, Path(description='Unique capacity history record identifier')
    ],
) -> Response:
    await service.delete_site_capacity_history(site_capacity_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
