from enum import StrEnum

from app.core.query_params import SortOrder


class ProjectType(StrEnum):
    NEW_BUILD = 'NEW_BUILD'
    EXPANSION = 'EXPANSION'
    UPGRADE = 'UPGRADE'
    RELOCATION = 'RELOCATION'
    REPLACEMENT = 'REPLACEMENT'


class ProjectStatus(StrEnum):
    PLANNED = 'PLANNED'
    ACTIVE = 'ACTIVE'
    BLOCKED = 'BLOCKED'
    ON_HOLD = 'ON_HOLD'
    COMPLETED = 'COMPLETED'
    CANCELLED = 'CANCELLED'


class ApprovalStatus(StrEnum):
    DRAFT = 'DRAFT'
    APPROVED = 'APPROVED'
    SUPERSEDED = 'SUPERSEDED'


class PlanScenario(StrEnum):
    BASE = 'BASE'
    OPTIMISTIC = 'OPTIMISTIC'
    PESSIMISTIC = 'PESSIMISTIC'


class StageExecutionStatus(StrEnum):
    NOT_STARTED = 'NOT_STARTED'
    IN_PROGRESS = 'IN_PROGRESS'
    AWAITING_INPUT = 'AWAITING_INPUT'
    BLOCKED = 'BLOCKED'
    READY_FOR_GATE = 'READY_FOR_GATE'
    APPROVED = 'APPROVED'
    APPROVED_CONDITIONS = 'APPROVED_CONDITIONS'
    REWORK = 'REWORK'
    CANCELLED = 'CANCELLED'


class ContractType(StrEnum):
    SUPPLY = 'SUPPLY'
    CONSTRUCTION = 'CONSTRUCTION'
    GRID = 'GRID'
    LAND = 'LAND'
    MAINTENANCE = 'MAINTENANCE'
    IT = 'IT'
    OTHER = 'OTHER'


class ContractStatus(StrEnum):
    DRAFT = 'DRAFT'
    SIGNED = 'SIGNED'
    ACTIVE = 'ACTIVE'
    COMPLETED = 'COMPLETED'
    TERMINATED = 'TERMINATED'
    CANCELLED = 'CANCELLED'


class PurchaseOrderStatus(StrEnum):
    ORDERED = 'ORDERED'
    CONFIRMED = 'CONFIRMED'
    IN_TRANSIT = 'IN_TRANSIT'
    DELIVERED = 'DELIVERED'
    ACCEPTED = 'ACCEPTED'
    CANCELLED = 'CANCELLED'


class DeliveryStatus(StrEnum):
    IN_TRANSIT = 'IN_TRANSIT'
    DELIVERED = 'DELIVERED'
    ACCEPTED = 'ACCEPTED'
    REJECTED = 'REJECTED'
    PARTIAL = 'PARTIAL'


class PermitStatus(StrEnum):
    NOT_STARTED = 'NOT_STARTED'
    IN_PROGRESS = 'IN_PROGRESS'
    SUBMITTED = 'SUBMITTED'
    APPROVED = 'APPROVED'
    REJECTED = 'REJECTED'
    EXPIRED = 'EXPIRED'


class TestOutcome(StrEnum):
    PENDING = 'PENDING'
    PASS = 'PASS'
    FAIL = 'FAIL'
    WAIVED = 'WAIVED'


class IssueKind(StrEnum):
    RISK = 'RISK'
    ISSUE = 'ISSUE'
    CHANGE = 'CHANGE'


class ImpactLevel(StrEnum):
    LOW = 'LOW'
    MEDIUM = 'MEDIUM'
    HIGH = 'HIGH'
    CRITICAL = 'CRITICAL'


class IssueStatus(StrEnum):
    OPEN = 'OPEN'
    IN_PROGRESS = 'IN_PROGRESS'
    RESOLVED = 'RESOLVED'
    CLOSED = 'CLOSED'
    CANCELLED = 'CANCELLED'


class PmErrorCode(StrEnum):
    PROJECT_NOT_FOUND = 'PROJECT_NOT_FOUND'
    PROJECT_CODE_ALREADY_EXISTS = 'PROJECT_CODE_ALREADY_EXISTS'
    PROJECT_IN_USE = 'PROJECT_IN_USE'
    PROJECT_SITE_NOT_FOUND = 'PROJECT_SITE_NOT_FOUND'
    PROJECT_DATES_INVALID = 'PROJECT_DATES_INVALID'
    STAGE_EXECUTION_NOT_FOUND = 'STAGE_EXECUTION_NOT_FOUND'
    STAGE_EXECUTION_PROJECT_STAGE_ALREADY_EXISTS = (
        'STAGE_EXECUTION_PROJECT_STAGE_ALREADY_EXISTS'
    )
    STAGE_EXECUTION_IN_USE = 'STAGE_EXECUTION_IN_USE'
    STAGE_EXECUTION_PROJECT_NOT_FOUND = 'STAGE_EXECUTION_PROJECT_NOT_FOUND'
    STAGE_EXECUTION_STAGE_NOT_FOUND = 'STAGE_EXECUTION_STAGE_NOT_FOUND'
    STAGE_EXECUTION_ORGANIZATION_NOT_FOUND = 'STAGE_EXECUTION_ORGANIZATION_NOT_FOUND'
    STAGE_EXECUTION_DATES_INVALID = 'STAGE_EXECUTION_DATES_INVALID'
    PROJECT_DOCUMENT_NOT_FOUND = 'PROJECT_DOCUMENT_NOT_FOUND'
    PROJECT_DOCUMENT_IN_USE = 'PROJECT_DOCUMENT_IN_USE'
    PROJECT_DOCUMENT_PROJECT_NOT_FOUND = 'PROJECT_DOCUMENT_PROJECT_NOT_FOUND'
    PROJECT_DOCUMENT_STAGE_NOT_FOUND = 'PROJECT_DOCUMENT_STAGE_NOT_FOUND'
    PERMIT_NOT_FOUND = 'PERMIT_NOT_FOUND'
    PERMIT_PROJECT_NOT_FOUND = 'PERMIT_PROJECT_NOT_FOUND'
    PERMIT_DOCUMENT_NOT_FOUND = 'PERMIT_DOCUMENT_NOT_FOUND'
    PERMIT_ORGANIZATION_NOT_FOUND = 'PERMIT_ORGANIZATION_NOT_FOUND'


PROJECT_ALLOWED_SORT_COLUMNS: frozenset[str] = frozenset(
    {
        'project_id',
        'project_code',
        'project_type',
        'name_ru',
        'status',
        'baseline_start',
        'baseline_finish',
        'forecast_finish',
        'actual_finish',
        'created_at',
        'updated_at',
    }
)
PROJECT_DEFAULT_SORT_BY: str = 'project_code'
PROJECT_DEFAULT_SORT_ORDER: SortOrder = 'asc'

STAGE_EXECUTION_ALLOWED_SORT_COLUMNS: frozenset[str] = frozenset(
    {
        'stage_execution_id',
        'stage_no',
        'status',
        'baseline_start',
        'baseline_finish',
        'forecast_finish',
        'actual_start',
        'actual_finish',
        'gate_approved_at',
        'created_at',
        'updated_at',
    }
)
# Fixed lifecycle sequence 0-13: order by stage_no ascending (mirrors the
# ref.project_stage dictionary default and the ix_stage_execution_stage_no index).
STAGE_EXECUTION_DEFAULT_SORT_BY: str = 'stage_no'
STAGE_EXECUTION_DEFAULT_SORT_ORDER: SortOrder = 'asc'

PROJECT_DOCUMENT_ALLOWED_SORT_COLUMNS: frozenset[str] = frozenset(
    {
        'document_id',
        'doc_type',
        'document_date',
        'revision_no',
        'created_at',
        'updated_at',
    }
)
# Code-less entity: newest first (mirrors the GridConnection default).
PROJECT_DOCUMENT_DEFAULT_SORT_BY: str = 'created_at'
PROJECT_DOCUMENT_DEFAULT_SORT_ORDER: SortOrder = 'desc'

PERMIT_ALLOWED_SORT_COLUMNS: frozenset[str] = frozenset(
    {
        'permit_id',
        'permit_type',
        'status',
        'application_date',
        'due_date',
        'received_date',
        'created_at',
        'updated_at',
    }
)
# Deadline tracking (MVP overdue control): order by due_date ascending,
# mirroring the ix_permit_due (due_date, status) index.
PERMIT_DEFAULT_SORT_BY: str = 'due_date'
PERMIT_DEFAULT_SORT_ORDER: SortOrder = 'asc'
