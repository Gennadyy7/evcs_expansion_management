from typing import cast

from sqlalchemy.orm import InstrumentedAttribute

from app.core.database import Base


def build_sort_column_mapping(
    model: type[Base],
    allowed_columns: frozenset[str],
) -> dict[str, InstrumentedAttribute[object]]:
    return {
        col: cast(
            InstrumentedAttribute[object],
            getattr(model, col),
        )
        for col in allowed_columns
    }


def escape_like_pattern(value: str) -> str:
    return value.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
