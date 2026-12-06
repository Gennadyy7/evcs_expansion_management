"""add project stage initialization trigger

Revision ID: fbcb8a612b2b
Revises: 30cb7ce4a256
Create Date: 2026-12-06 11:31:39.571111

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'fbcb8a612b2b'
down_revision: str | Sequence[str] | None = '30cb7ce4a256'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(
        """
        CREATE OR REPLACE FUNCTION pm.initialize_stages()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            INSERT INTO pm.stage_execution (project_id, stage_no, status)
            SELECT NEW.project_id, stage_no, 'NOT_STARTED'
            FROM ref.project_stage
            ORDER BY stage_no
            ON CONFLICT (project_id, stage_no) DO NOTHING;
            RETURN NEW;
        END;
        $$;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_initialize_stages
        AFTER INSERT ON pm.project
        FOR EACH ROW EXECUTE FUNCTION pm.initialize_stages();
        """
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute('DROP TRIGGER IF EXISTS trg_initialize_stages ON pm.project')
    op.execute('DROP FUNCTION IF EXISTS pm.initialize_stages()')
