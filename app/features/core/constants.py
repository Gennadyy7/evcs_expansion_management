from enum import StrEnum

from app.core.query_params import SortOrder


class SiteStatus(StrEnum):
    CANDIDATE = 'CANDIDATE'
    PLANNED = 'PLANNED'
    IN_PROGRESS = 'IN_PROGRESS'
    BLOCKED = 'BLOCKED'
    COMMISSIONED = 'COMMISSIONED'
    OPERATING = 'OPERATING'
    SUSPENDED = 'SUSPENDED'
    CLOSED = 'CLOSED'


class StationLifecycleStatus(StrEnum):
    PLANNED = 'PLANNED'
    INSTALLED = 'INSTALLED'
    COMMISSIONED = 'COMMISSIONED'
    OPERATING = 'OPERATING'
    RETIRED = 'RETIRED'


class EvseLifecycleStatus(StrEnum):
    PLANNED = 'PLANNED'
    INSTALLED = 'INSTALLED'
    COMMISSIONED = 'COMMISSIONED'
    OPERATING = 'OPERATING'
    RETIRED = 'RETIRED'


class GridConnectionStatus(StrEnum):
    REQUESTED = 'REQUESTED'
    APPROVED = 'APPROVED'
    IN_PROGRESS = 'IN_PROGRESS'
    COMPLETED = 'COMPLETED'
    CANCELLED = 'CANCELLED'


class OrganizationKind(StrEnum):
    OWNER = 'owner'
    CONTRACTOR = 'contractor'
    VENDOR = 'vendor'
    UTILITY = 'utility'
    OTHER = 'other'


class CurrentKind(StrEnum):
    AC = 'AC'
    DC = 'DC'


class CoreErrorCode(StrEnum):
    ORGANIZATION_NOT_FOUND = 'ORGANIZATION_NOT_FOUND'
    ORGANIZATION_REGISTRATION_CODE_ALREADY_EXISTS = (
        'ORGANIZATION_REGISTRATION_CODE_ALREADY_EXISTS'
    )
    ORGANIZATION_IN_USE = 'ORGANIZATION_IN_USE'
    PROGRAM_NOT_FOUND = 'PROGRAM_NOT_FOUND'
    PROGRAM_CODE_ALREADY_EXISTS = 'PROGRAM_CODE_ALREADY_EXISTS'
    PROGRAM_IN_USE = 'PROGRAM_IN_USE'
    PROGRAM_PERIOD_INVALID = 'PROGRAM_PERIOD_INVALID'
    SITE_NOT_FOUND = 'SITE_NOT_FOUND'
    SITE_CODE_ALREADY_EXISTS = 'SITE_CODE_ALREADY_EXISTS'
    SITE_IN_USE = 'SITE_IN_USE'
    SITE_PROGRAM_NOT_FOUND = 'SITE_PROGRAM_NOT_FOUND'
    SITE_REGION_NOT_FOUND = 'SITE_REGION_NOT_FOUND'
    SITE_TYPE_NOT_FOUND = 'SITE_TYPE_NOT_FOUND'
    SITE_LAND_OWNER_NOT_FOUND = 'SITE_LAND_OWNER_NOT_FOUND'
    STATION_NOT_FOUND = 'STATION_NOT_FOUND'
    STATION_CODE_ALREADY_EXISTS = 'STATION_CODE_ALREADY_EXISTS'
    STATION_MANUFACTURER_SERIAL_ALREADY_EXISTS = (
        'STATION_MANUFACTURER_SERIAL_ALREADY_EXISTS'
    )
    STATION_IN_USE = 'STATION_IN_USE'
    STATION_SITE_NOT_FOUND = 'STATION_SITE_NOT_FOUND'
    STATION_CHARGER_TYPE_NOT_FOUND = 'STATION_CHARGER_TYPE_NOT_FOUND'
    STATION_POWER_INVALID = 'STATION_POWER_INVALID'
    STATION_DATES_INVALID = 'STATION_DATES_INVALID'
    EVSE_NOT_FOUND = 'EVSE_NOT_FOUND'
    EVSE_CODE_ALREADY_EXISTS = 'EVSE_CODE_ALREADY_EXISTS'
    EVSE_STATION_POSITION_ALREADY_EXISTS = 'EVSE_STATION_POSITION_ALREADY_EXISTS'
    EVSE_IN_USE = 'EVSE_IN_USE'
    EVSE_STATION_NOT_FOUND = 'EVSE_STATION_NOT_FOUND'
    EVSE_DATES_INVALID = 'EVSE_DATES_INVALID'
    GRID_CONNECTION_NOT_FOUND = 'GRID_CONNECTION_NOT_FOUND'
    GRID_CONNECTION_SITE_NOT_FOUND = 'GRID_CONNECTION_SITE_NOT_FOUND'
    GRID_CONNECTION_UTILITY_NOT_FOUND = 'GRID_CONNECTION_UTILITY_NOT_FOUND'
    CONNECTOR_NOT_FOUND = 'CONNECTOR_NOT_FOUND'
    CONNECTOR_EVSE_NO_ALREADY_EXISTS = 'CONNECTOR_EVSE_NO_ALREADY_EXISTS'
    CONNECTOR_IN_USE = 'CONNECTOR_IN_USE'
    CONNECTOR_EVSE_NOT_FOUND = 'CONNECTOR_EVSE_NOT_FOUND'
    CONNECTOR_TYPE_NOT_FOUND = 'CONNECTOR_TYPE_NOT_FOUND'
    SITE_CAPACITY_NOT_FOUND = 'SITE_CAPACITY_NOT_FOUND'
    SITE_CAPACITY_SITE_NOT_FOUND = 'SITE_CAPACITY_SITE_NOT_FOUND'
    SITE_CAPACITY_PERIOD_INVALID = 'SITE_CAPACITY_PERIOD_INVALID'
    SITE_CAPACITY_PERIOD_OVERLAP = 'SITE_CAPACITY_PERIOD_OVERLAP'


ORGANIZATION_ALLOWED_SORT_COLUMNS: frozenset[str] = frozenset(
    {
        'organization_id',
        'legal_name',
        'registration_code',
        'organization_kind',
        'created_at',
        'updated_at',
    }
)
ORGANIZATION_DEFAULT_SORT_BY: str = 'legal_name'
ORGANIZATION_DEFAULT_SORT_ORDER: SortOrder = 'asc'

PROGRAM_ALLOWED_SORT_COLUMNS: frozenset[str] = frozenset(
    {
        'program_id',
        'program_code',
        'name_ru',
        'period_start',
        'period_end',
        'approved_budget_byn',
        'created_at',
        'updated_at',
    }
)
PROGRAM_DEFAULT_SORT_BY: str = 'program_code'
PROGRAM_DEFAULT_SORT_ORDER: SortOrder = 'asc'

SITE_ALLOWED_SORT_COLUMNS: frozenset[str] = frozenset(
    {
        'site_id',
        'site_code',
        'name_ru',
        'site_status',
        'investment_priority',
        'planned_go_live',
        'actual_go_live',
        'created_at',
        'updated_at',
    }
)
SITE_DEFAULT_SORT_BY: str = 'site_code'
SITE_DEFAULT_SORT_ORDER: SortOrder = 'asc'

STATION_ALLOWED_SORT_COLUMNS: frozenset[str] = frozenset(
    {
        'station_id',
        'station_code',
        'rated_total_power_kw',
        'installed_at',
        'commissioned_at',
        'retired_at',
        'lifecycle_status',
        'created_at',
        'updated_at',
    }
)
STATION_DEFAULT_SORT_BY: str = 'station_code'
STATION_DEFAULT_SORT_ORDER: SortOrder = 'asc'

EVSE_ALLOWED_SORT_COLUMNS: frozenset[str] = frozenset(
    {
        'evse_id',
        'evse_code',
        'position_number',
        'nominal_power_kw',
        'current_kind',
        'commissioned_at',
        'retired_at',
        'lifecycle_status',
        'created_at',
        'updated_at',
    }
)
EVSE_DEFAULT_SORT_BY: str = 'evse_code'
EVSE_DEFAULT_SORT_ORDER: SortOrder = 'asc'

GRID_CONNECTION_ALLOWED_SORT_COLUMNS: frozenset[str] = frozenset(
    {
        'grid_connection_id',
        'application_no',
        'technical_conditions_no',
        'requested_power_kw',
        'contracted_power_kw',
        'approved_power_kw',
        'planned_energization_date',
        'actual_energization_date',
        'status',
        'created_at',
        'updated_at',
    }
)
GRID_CONNECTION_DEFAULT_SORT_BY: str = 'created_at'
GRID_CONNECTION_DEFAULT_SORT_ORDER: SortOrder = 'desc'

CONNECTOR_ALLOWED_SORT_COLUMNS: frozenset[str] = frozenset(
    {
        'connector_id',
        'connector_no',
        'rated_power_kw',
        'created_at',
        'updated_at',
    }
)
CONNECTOR_DEFAULT_SORT_BY: str = 'connector_no'
CONNECTOR_DEFAULT_SORT_ORDER: SortOrder = 'asc'

SITE_CAPACITY_ALLOWED_SORT_COLUMNS: frozenset[str] = frozenset(
    {
        'site_capacity_id',
        'valid_from',
        'valid_to',
        'installed_station_power_kw',
        'simultaneous_power_limit_kw',
        'grid_limit_kw',
        'ports_count',
        'created_at',
        'updated_at',
    }
)
# Temporal entity: order by business time (valid_from), newest first, matching
# the ix_capacity_site_valid index, rather than the technical created_at used
# by code-less siblings such as grid_connection.
SITE_CAPACITY_DEFAULT_SORT_BY: str = 'valid_from'
SITE_CAPACITY_DEFAULT_SORT_ORDER: SortOrder = 'desc'
