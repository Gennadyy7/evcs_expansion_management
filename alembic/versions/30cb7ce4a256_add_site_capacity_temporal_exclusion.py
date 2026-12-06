"""add site capacity temporal exclusion

Revision ID: 30cb7ce4a256
Revises: 76e30192b3e3
Create Date: 2026-12-06 11:23:43.579975

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '30cb7ce4a256'
down_revision: str | Sequence[str] | None = '76e30192b3e3'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(
        """
        ALTER TABLE core.site_capacity_history
        ADD CONSTRAINT site_capacity_no_overlap
        EXCLUDE USING gist (
            site_id WITH =,
            tstzrange(valid_from, valid_to, '[)') WITH &&
        )
        """
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute(
        'ALTER TABLE core.site_capacity_history '
        'DROP CONSTRAINT IF EXISTS site_capacity_no_overlap'
    )
