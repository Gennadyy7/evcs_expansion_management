from dataclasses import dataclass
from math import ceil
from typing import Annotated

from fastapi import Query
from pydantic import BaseModel, Field

from app.core.config import settings


class PaginationMeta(BaseModel):
    total_items: int = Field(ge=0)
    total_pages: int = Field(ge=0)
    current_page: int = Field(ge=1)
    limit: int = Field(
        ge=1,
        description=(
            'Page size actually applied by the server. Equals the requested '
            '`limit`, or the server maximum if the request was capped.'
        ),
    )
    has_more: bool


class PaginatedResponse[ItemT](BaseModel):
    data: list[ItemT]
    meta: PaginationMeta


@dataclass(frozen=True, slots=True)
class PaginationParams:
    page: int
    limit: int
    offset: int


def effective_default_limit() -> int:
    return min(
        settings.API_PAGINATION_DEFAULT_LIMIT,
        settings.API_PAGINATION_MAX_LIMIT,
    )


def resolve_limit(requested_limit: int | None) -> int:
    if requested_limit is None:
        return effective_default_limit()
    return min(requested_limit, settings.API_PAGINATION_MAX_LIMIT)


def build_pagination_params(page: int, requested_limit: int | None) -> PaginationParams:
    limit = resolve_limit(requested_limit)
    offset = (page - 1) * limit
    return PaginationParams(page=page, limit=limit, offset=offset)


def build_pagination_meta(
    *,
    total_items: int,
    page: int,
    limit: int,
) -> PaginationMeta:
    if total_items == 0:
        total_pages = 0
        has_more = False
    else:
        total_pages = ceil(total_items / limit)
        has_more = page < total_pages
    return PaginationMeta(
        total_items=total_items,
        total_pages=total_pages,
        current_page=page,
        limit=limit,
        has_more=has_more,
    )


def build_paginated_response[ItemT](
    items: list[ItemT] | tuple[ItemT, ...],
    *,
    total_items: int,
    page: int,
    limit: int,
) -> PaginatedResponse[ItemT]:
    return PaginatedResponse(
        data=list(items),
        meta=build_pagination_meta(
            total_items=total_items,
            page=page,
            limit=limit,
        ),
    )


LIMIT_QUERY_DESCRIPTION: str = (
    'Number of items per page. '
    f'If omitted, {effective_default_limit()} items are returned. '
    f'Values above the server maximum ({settings.API_PAGINATION_MAX_LIMIT}) '
    'are accepted but silently capped to it; the applied page size is '
    'returned in meta.limit.'
)


PageLimitQuery = Annotated[
    int | None,
    Query(ge=1, description=LIMIT_QUERY_DESCRIPTION),
]
