"""seed integration source systems

Revision ID: 009bb35b6e64
Revises: aa75bbeb4cb3
Create Date: 2026-12-06 13:01:03.926149

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '009bb35b6e64'
down_revision: str | Sequence[str] | None = 'aa75bbeb4cb3'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(
        """
        INSERT INTO integration.source_system (code, name_ru, system_kind)
        VALUES
            ('CPMS', 'Действующая платформа управления ЭЗС', 'CPMS'),
            ('ERP', 'Корпоративная ERP', 'ERP'),
            ('BILLING', 'Корпоративная биллинговая система', 'BILLING'),
            ('EDMS', 'Электронный документооборот', 'EDMS'),
            ('GIS', 'Геоинформационная система', 'GIS'),
            ('CRM', 'Корпоративная CRM', 'CRM')
        ON CONFLICT (code) DO NOTHING;
        """
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute(
        """
        DELETE FROM integration.source_system
        WHERE code IN ('CPMS', 'ERP', 'BILLING', 'EDMS', 'GIS', 'CRM');
        """
    )
