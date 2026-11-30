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
from app.core.unit_of_work.protocol import UnitOfWorkProtocol
from app.features.core.constants import (
    SITE_ALLOWED_SORT_COLUMNS,
    SITE_DEFAULT_SORT_BY,
    SITE_DEFAULT_SORT_ORDER,
    CoreErrorCode,
    SiteStatus,
)
from app.features.core.messages import get_core_message
from app.features.core.models import Site
from app.features.core.schemas.site import (
    SiteCreate,
    SiteResponse,
    SiteUpdate,
)

logger = get_logger(__name__)


class SiteService:
    def __init__(self, uow: UnitOfWorkProtocol) -> None:
        self._uow = uow

    async def get_site(self, site_id: UUID) -> SiteResponse:
        site = await self._get_site_entity(site_id)
        return SiteResponse.model_validate(site)

    async def list_sites(
        self,
        *,
        page: int,
        limit: int | None,
        sort_by: str | None,
        sort_order: str | None,
        search: str | None = None,
        region_id: int | None = None,
        site_type_id: int | None = None,
        site_status: SiteStatus | None = None,
        program_id: UUID | None = None,
        investment_priority: int | None = None,
    ) -> PaginatedResponse[SiteResponse]:
        pagination = build_pagination_params(page=page, requested_limit=limit)
        sort = resolve_sort_params(
            sort_by=sort_by,
            sort_order=sort_order,
            allowed_columns=SITE_ALLOWED_SORT_COLUMNS,
            default_sort_by=SITE_DEFAULT_SORT_BY,
            default_sort_order=SITE_DEFAULT_SORT_ORDER,
        )
        items, total_items = await self._uow.sites.list_paginated(
            limit=pagination.limit,
            offset=pagination.offset,
            sort=sort,
            search=search,
            region_id=region_id,
            site_type_id=site_type_id,
            site_status=site_status,
            program_id=program_id,
            investment_priority=investment_priority,
        )
        response_items = [SiteResponse.model_validate(item) for item in items]
        return build_paginated_response(
            response_items,
            total_items=total_items,
            page=pagination.page,
            limit=pagination.limit,
        )

    async def create_site(self, payload: SiteCreate) -> SiteResponse:
        existing = await self._uow.sites.get_by_code(payload.site_code)
        if existing is not None:
            self._raise_code_already_exists(payload.site_code)

        await self._validate_references(
            program_id=payload.program_id,
            region_id=payload.region_id,
            site_type_id=payload.site_type_id,
            land_owner_id=payload.land_owner_id,
        )

        site = Site(
            site_code=payload.site_code,
            name_ru=payload.name_ru,
            program_id=payload.program_id,
            region_id=payload.region_id,
            site_type_id=payload.site_type_id,
            address_ru=payload.address_ru,
            latitude=payload.latitude,
            longitude=payload.longitude,
            land_owner_id=payload.land_owner_id,
            investment_priority=payload.investment_priority,
            planned_go_live=payload.planned_go_live,
            actual_go_live=payload.actual_go_live,
            site_status=payload.site_status,
        )
        created = await self._uow.sites.create(site)
        await self._uow.commit()
        logger.info(
            f'Created site site_id={created.site_id}, site_code={created.site_code!r}'
        )
        return SiteResponse.model_validate(created)

    async def update_site(
        self,
        site_id: UUID,
        payload: SiteUpdate,
    ) -> SiteResponse:
        site = await self._get_site_entity(site_id)
        update_data = payload.model_dump(exclude_unset=True)

        if not update_data:
            return SiteResponse.model_validate(site)

        if 'site_code' in update_data and update_data['site_code'] is not None:
            new_code = str(update_data['site_code'])
            if new_code != site.site_code:
                existing = await self._uow.sites.get_by_code(new_code)
                if existing is not None and existing.site_id != site_id:
                    self._raise_code_already_exists(new_code)
                site.site_code = new_code

        await self._validate_references(
            program_id=update_data.get('program_id'),
            region_id=update_data.get('region_id'),
            site_type_id=update_data.get('site_type_id'),
            land_owner_id=update_data.get('land_owner_id'),
        )

        if 'name_ru' in update_data and update_data['name_ru'] is not None:
            site.name_ru = str(update_data['name_ru'])

        if 'site_status' in update_data and update_data['site_status'] is not None:
            site.site_status = update_data['site_status']

        simple_fields = (
            'program_id',
            'region_id',
            'site_type_id',
            'address_ru',
            'latitude',
            'longitude',
            'land_owner_id',
            'investment_priority',
            'planned_go_live',
            'actual_go_live',
        )
        for field in simple_fields:
            if field in update_data:
                setattr(site, field, update_data[field])

        updated = await self._uow.sites.update(site)
        await self._uow.commit()
        logger.info(
            f'Updated site site_id={updated.site_id}, site_code={updated.site_code!r}'
        )
        return SiteResponse.model_validate(updated)

    async def delete_site(self, site_id: UUID) -> None:
        site = await self._get_site_entity(site_id)
        if await self._uow.sites.has_linked_entities(site_id):
            self._raise_in_use(site_id)
        await self._uow.sites.delete(site)
        await self._uow.commit()
        logger.info(f'Deleted site site_id={site_id}, site_code={site.site_code!r}')

    async def _get_site_entity(self, site_id: UUID) -> Site:
        site = await self._uow.sites.get_by_id(site_id)
        if site is None:
            self._raise_not_found(site_id)
        return site

    async def _validate_references(
        self,
        *,
        program_id: UUID | None = None,
        region_id: int | None = None,
        site_type_id: int | None = None,
        land_owner_id: UUID | None = None,
    ) -> None:
        if program_id is not None:
            program = await self._uow.programs.get_by_id(program_id)
            if program is None:
                self._raise_reference_not_found(
                    CoreErrorCode.SITE_PROGRAM_NOT_FOUND,
                    'program_id',
                    program_id,
                )
        if region_id is not None:
            region = await self._uow.regions.get_by_id(region_id)
            if region is None:
                self._raise_reference_not_found(
                    CoreErrorCode.SITE_REGION_NOT_FOUND,
                    'region_id',
                    region_id,
                )
        if site_type_id is not None:
            site_type = await self._uow.site_types.get_by_id(site_type_id)
            if site_type is None:
                self._raise_reference_not_found(
                    CoreErrorCode.SITE_TYPE_NOT_FOUND,
                    'site_type_id',
                    site_type_id,
                )
        if land_owner_id is not None:
            owner = await self._uow.organizations.get_by_id(land_owner_id)
            if owner is None:
                self._raise_reference_not_found(
                    CoreErrorCode.SITE_LAND_OWNER_NOT_FOUND,
                    'land_owner_id',
                    land_owner_id,
                )

    def _raise_not_found(self, site_id: UUID) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                'code': CoreErrorCode.SITE_NOT_FOUND,
                'message': get_core_message(CoreErrorCode.SITE_NOT_FOUND),
                'site_id': str(site_id),
            },
        )

    def _raise_code_already_exists(self, site_code: str) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                'code': CoreErrorCode.SITE_CODE_ALREADY_EXISTS,
                'message': get_core_message(CoreErrorCode.SITE_CODE_ALREADY_EXISTS),
                'site_code': site_code,
            },
        )

    def _raise_in_use(self, site_id: UUID) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                'code': CoreErrorCode.SITE_IN_USE,
                'message': get_core_message(CoreErrorCode.SITE_IN_USE),
                'site_id': str(site_id),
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
