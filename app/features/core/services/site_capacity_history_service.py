from datetime import datetime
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
from app.features.core.constants import (
    SITE_CAPACITY_ALLOWED_SORT_COLUMNS,
    SITE_CAPACITY_DEFAULT_SORT_BY,
    SITE_CAPACITY_DEFAULT_SORT_ORDER,
    CoreErrorCode,
)
from app.features.core.messages import get_core_message
from app.features.core.models import SiteCapacityHistory
from app.features.core.schemas.site_capacity_history import (
    SiteCapacityHistoryCreate,
    SiteCapacityHistoryResponse,
    SiteCapacityHistoryUpdate,
)
from app.unit_of_work.protocol import UnitOfWorkProtocol

logger = get_logger(__name__)


class SiteCapacityHistoryService:
    def __init__(self, uow: UnitOfWorkProtocol) -> None:
        self._uow = uow

    async def get_site_capacity_history(
        self, site_capacity_id: UUID
    ) -> SiteCapacityHistoryResponse:
        record = await self._get_site_capacity_history_entity(site_capacity_id)
        return SiteCapacityHistoryResponse.model_validate(record)

    async def list_site_capacity_history(
        self,
        *,
        page: int,
        limit: int | None,
        sort_by: str | None,
        sort_order: str | None,
        search: str | None = None,
        site_id: UUID | None = None,
        is_current: bool | None = None,
    ) -> PaginatedResponse[SiteCapacityHistoryResponse]:
        pagination = build_pagination_params(page=page, requested_limit=limit)
        sort = resolve_sort_params(
            sort_by=sort_by,
            sort_order=sort_order,
            allowed_columns=SITE_CAPACITY_ALLOWED_SORT_COLUMNS,
            default_sort_by=SITE_CAPACITY_DEFAULT_SORT_BY,
            default_sort_order=SITE_CAPACITY_DEFAULT_SORT_ORDER,
        )
        items, total_items = await self._uow.site_capacity_history.list_paginated(
            limit=pagination.limit,
            offset=pagination.offset,
            sort=sort,
            search=search,
            site_id=site_id,
            is_current=is_current,
        )
        response_items = [
            SiteCapacityHistoryResponse.model_validate(item) for item in items
        ]
        return build_paginated_response(
            response_items,
            total_items=total_items,
            page=pagination.page,
            limit=pagination.limit,
        )

    async def create_site_capacity_history(
        self, payload: SiteCapacityHistoryCreate
    ) -> SiteCapacityHistoryResponse:
        await self._validate_references(site_id=payload.site_id)

        self._validate_period(payload.valid_from, payload.valid_to)

        await self._validate_no_overlap(
            payload.site_id, payload.valid_from, payload.valid_to
        )

        record = SiteCapacityHistory(
            site_id=payload.site_id,
            valid_from=payload.valid_from,
            valid_to=payload.valid_to,
            installed_station_power_kw=payload.installed_station_power_kw,
            simultaneous_power_limit_kw=payload.simultaneous_power_limit_kw,
            grid_limit_kw=payload.grid_limit_kw,
            ports_count=payload.ports_count,
            change_reason=payload.change_reason,
        )
        created = await self._uow.site_capacity_history.create(record)
        await self._uow.commit()
        logger.info(
            f'Created site capacity history record '
            f'site_capacity_id={created.site_capacity_id}, '
            f'site_id={created.site_id}'
        )
        return SiteCapacityHistoryResponse.model_validate(created)

    async def update_site_capacity_history(
        self,
        site_capacity_id: UUID,
        payload: SiteCapacityHistoryUpdate,
    ) -> SiteCapacityHistoryResponse:
        record = await self._get_site_capacity_history_entity(site_capacity_id)
        update_data = payload.model_dump(exclude_unset=True)
        if not update_data:
            return SiteCapacityHistoryResponse.model_validate(record)

        previous_site_id = record.site_id
        previous_valid_from = record.valid_from
        previous_valid_to = record.valid_to

        await self._validate_references(site_id=update_data.get('site_id'))

        if 'site_id' in update_data and update_data['site_id'] is not None:
            record.site_id = update_data['site_id']
        if 'valid_from' in update_data and update_data['valid_from'] is not None:
            record.valid_from = update_data['valid_from']
        if (
            'installed_station_power_kw' in update_data
            and update_data['installed_station_power_kw'] is not None
        ):
            record.installed_station_power_kw = update_data[
                'installed_station_power_kw'
            ]
        if 'ports_count' in update_data and update_data['ports_count'] is not None:
            record.ports_count = update_data['ports_count']

        simple_fields = (
            'valid_to',
            'simultaneous_power_limit_kw',
            'grid_limit_kw',
            'change_reason',
        )
        for field in simple_fields:
            if field in update_data:
                setattr(record, field, update_data[field])

        self._validate_period(
            record.valid_from,
            record.valid_to,
            site_capacity_id=site_capacity_id,
        )

        if (
            record.site_id != previous_site_id
            or record.valid_from != previous_valid_from
            or record.valid_to != previous_valid_to
        ):
            await self._validate_no_overlap(
                record.site_id,
                record.valid_from,
                record.valid_to,
                exclude_id=site_capacity_id,
            )

        updated = await self._uow.site_capacity_history.update(record)
        await self._uow.commit()
        logger.info(
            f'Updated site capacity history record '
            f'site_capacity_id={updated.site_capacity_id}, '
            f'site_id={updated.site_id}'
        )
        return SiteCapacityHistoryResponse.model_validate(updated)

    async def delete_site_capacity_history(self, site_capacity_id: UUID) -> None:
        record = await self._get_site_capacity_history_entity(site_capacity_id)
        await self._uow.site_capacity_history.delete(record)
        await self._uow.commit()
        logger.info(
            f'Deleted site capacity history record site_capacity_id={site_capacity_id}'
        )

    async def _get_site_capacity_history_entity(
        self, site_capacity_id: UUID
    ) -> SiteCapacityHistory:
        record = await self._uow.site_capacity_history.get_by_id(site_capacity_id)
        if record is None:
            self._raise_not_found(site_capacity_id)
        return record

    async def _validate_references(
        self,
        *,
        site_id: UUID | None = None,
    ) -> None:
        if site_id is not None:
            site = await self._uow.sites.get_by_id(site_id)
            if site is None:
                self._raise_reference_not_found(
                    CoreErrorCode.SITE_CAPACITY_SITE_NOT_FOUND,
                    'site_id',
                    site_id,
                )

    def _validate_period(
        self,
        valid_from: datetime,
        valid_to: datetime | None,
        site_capacity_id: UUID | None = None,
    ) -> None:
        if valid_to is not None and valid_to <= valid_from:
            self._raise_period_invalid(site_capacity_id=site_capacity_id)

    async def _validate_no_overlap(
        self,
        site_id: UUID,
        valid_from: datetime,
        valid_to: datetime | None,
        exclude_id: UUID | None = None,
    ) -> None:
        overlapping = await self._uow.site_capacity_history.get_overlapping(
            site_id, valid_from, valid_to, exclude_id=exclude_id
        )
        if overlapping is not None:
            self._raise_period_overlap(site_id, valid_from, valid_to, overlapping)

    def _raise_not_found(self, site_capacity_id: UUID) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                'code': CoreErrorCode.SITE_CAPACITY_NOT_FOUND,
                'message': get_core_message(CoreErrorCode.SITE_CAPACITY_NOT_FOUND),
                'site_capacity_id': str(site_capacity_id),
            },
        )

    def _raise_reference_not_found(
        self,
        code: CoreErrorCode,
        field_name: str,
        field_value: object,
    ) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                'code': code,
                'message': get_core_message(code),
                field_name: str(field_value),
            },
        )

    def _raise_period_invalid(self, site_capacity_id: UUID | None = None) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                'code': CoreErrorCode.SITE_CAPACITY_PERIOD_INVALID,
                'message': get_core_message(CoreErrorCode.SITE_CAPACITY_PERIOD_INVALID),
                **(
                    {'site_capacity_id': str(site_capacity_id)}
                    if site_capacity_id is not None
                    else {}
                ),
            },
        )

    def _raise_period_overlap(
        self,
        site_id: UUID,
        valid_from: datetime,
        valid_to: datetime | None,
        conflicting: SiteCapacityHistory,
    ) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                'code': CoreErrorCode.SITE_CAPACITY_PERIOD_OVERLAP,
                'message': get_core_message(CoreErrorCode.SITE_CAPACITY_PERIOD_OVERLAP),
                'site_id': str(site_id),
                'valid_from': valid_from.isoformat(),
                'valid_to': valid_to.isoformat() if valid_to is not None else None,
                'conflicting_site_capacity_id': str(conflicting.site_capacity_id),
            },
        )
