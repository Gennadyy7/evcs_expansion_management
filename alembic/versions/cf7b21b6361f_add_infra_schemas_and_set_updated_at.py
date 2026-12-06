"""add infra schemas and set_updated_at

Revision ID: cf7b21b6361f
Revises:
Create Date: 2026-12-06 11:03:21.323364

"""

from collections.abc import Sequence

from alembic import op
from app.core.ddl import (
    ALL_SCHEMAS,
    COMMENT_FUNCTION_SQL,
    CREATE_FUNCTION_SQL,
    DROP_FUNCTION_SQL,
    create_schema_sql,
    drop_schema_sql,
)

# revision identifiers, used by Alembic.
revision: str = 'cf7b21b6361f'
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    for schema in ALL_SCHEMAS:
        op.execute(create_schema_sql(schema))
    op.execute('CREATE EXTENSION IF NOT EXISTS btree_gist')
    op.execute(CREATE_FUNCTION_SQL)
    op.execute(COMMENT_FUNCTION_SQL)


def downgrade() -> None:
    """Downgrade schema."""
    op.execute(DROP_FUNCTION_SQL)
    op.execute('DROP EXTENSION IF EXISTS btree_gist')
    for schema in reversed(ALL_SCHEMAS):
        op.execute(drop_schema_sql(schema))
