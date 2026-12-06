"""seed reference dictionaries

Revision ID: aa75bbeb4cb3
Revises: 25b1aa9dd5ba
Create Date: 2026-12-06 12:03:00.853012

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'aa75bbeb4cb3'
down_revision: str | Sequence[str] | None = '25b1aa9dd5ba'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(
        """
        INSERT INTO ref.charger_type (code, name_ru) VALUES
            ('AC', 'Медленная зарядка переменным током'),
            ('HYBRID', 'Гибридная AC/DC станция'),
            ('DC', 'Зарядка постоянным током'),
            ('OTHER', 'Иной тип')
        ON CONFLICT (code) DO NOTHING;
        """
    )

    op.execute(
        """
        INSERT INTO ref.connector_type (code, name_ru) VALUES
            ('TYPE2', 'Type 2 (Mennekes)'),
            ('CCS2', 'CCS Combo 2'),
            ('CHADEMO', 'CHAdeMO'),
            ('GB_T', 'GB/T')
        ON CONFLICT (code) DO NOTHING;
        """
    )

    op.execute(
        """
        INSERT INTO ref.cost_category (cost_kind, code, name_ru) VALUES
            ('CAPEX', 'EVSE', 'Зарядное оборудование'),
            ('CAPEX', 'ELECTRICAL', 'Электротехническое оборудование'),
            ('CAPEX', 'GRID', 'Технологическое присоединение'),
            ('CAPEX', 'DESIGN', 'Проектирование'),
            ('CAPEX', 'CONSTRUCTION', 'Строительно-монтажные работы'),
            ('CAPEX', 'LANDSCAPE', 'Благоустройство'),
            ('CAPEX', 'IT', 'Связь и интеграция'),
            ('CAPEX', 'COMMISSION', 'Пусконаладочные работы'),
            ('CAPEX', 'OTHER', 'Прочие капитальные затраты'),
            ('OPEX', 'ENERGY', 'Закупка электроэнергии'),
            ('OPEX', 'RENT', 'Аренда'),
            ('OPEX', 'MAINTENANCE', 'Техническое обслуживание'),
            ('OPEX', 'REPAIRS', 'Ремонт'),
            ('OPEX', 'COMM', 'Связь'),
            ('OPEX', 'IT', 'ИТ и лицензии'),
            ('OPEX', 'FEES', 'Платежные комиссии'),
            ('OPEX', 'PERSONNEL', 'Персонал'),
            ('OPEX', 'OTHER', 'Прочие операционные расходы')
        ON CONFLICT (cost_kind, code) DO NOTHING;
        """
    )

    op.execute(
        """
        INSERT INTO ref.project_stage (stage_no, code, name_ru, is_milestone) VALUES
            (0, 'PROGRAM', 'Включение проекта в программу развития сети', TRUE),
            (1, 'SITE', 'Выбор и утверждение площадки', TRUE),
            (2, 'SURVEY', 'Техническое обследование площадки', TRUE),
            (3, 'LAND', 'Оформление прав на земельный участок', TRUE),
            (4, 'GRID', 'Технологическое присоединение к электрической сети', TRUE),
            (5, 'DESIGN', 'Проектирование', TRUE),
            (6, 'PERMITS', 'Получение разрешительной документации', TRUE),
            (7, 'PROCUREMENT', 'Закупка оборудования', TRUE),
            (8, 'CONTRACT', 'Заключение договора на СМР', TRUE),
            (9, 'DELIVERY', 'Поставка оборудования', TRUE),
            (10, 'CONSTRUCTION', 'Строительно-монтажные работы', TRUE),
            (11, 'TESTING', 'Пусконаладочные работы и испытания', TRUE),
            (12, 'ACCEPTANCE', 'Приемка объекта в эксплуатацию', TRUE),
            (13, 'GO_LIVE', 'Ввод в коммерческую эксплуатацию', TRUE)
        ON CONFLICT (stage_no) DO NOTHING;
        """
    )

    op.execute(
        """
        INSERT INTO ref.site_type (code, name_ru) VALUES
            ('CITY', 'Городская площадка'),
            ('HIGHWAY', 'Трасса'),
            ('MALL', 'Торговый центр'),
            ('OFFICE', 'Офис'),
            ('HOTEL', 'Гостиница'),
            ('GOVERNMENT', 'Госучреждение'),
            ('GAS_STATION', 'АЗС'),
            ('PARKING', 'Парковка'),
            ('OTHER', 'Другое')
        ON CONFLICT (code) DO NOTHING;
        """
    )

    op.execute(
        """
        INSERT INTO ref.region (code, name_ru, parent_region_id)
        VALUES ('BY', 'Республика Беларусь', NULL)
        ON CONFLICT (code) DO NOTHING;
        """
    )

    op.execute(
        """
        INSERT INTO ref.region (code, name_ru, parent_region_id)
        SELECT v.code, v.name_ru, parent.region_id
        FROM (VALUES
            ('MINSK_CITY', 'г. Минск'),
            ('BREST_OBL', 'Брестская область'),
            ('VITEBSK_OBL', 'Витебская область'),
            ('GOMEL_OBL', 'Гомельская область'),
            ('GRODNO_OBL', 'Гродненская область'),
            ('MINSK_OBL', 'Минская область'),
            ('MOGILEV_OBL', 'Могилёвская область')
        ) AS v(code, name_ru)
        CROSS JOIN ref.region AS parent
        WHERE parent.code = 'BY'
        ON CONFLICT (code) DO NOTHING;
        """
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute(
        """
        DELETE FROM ref.region
        WHERE code IN (
            'MINSK_CITY', 'BREST_OBL', 'VITEBSK_OBL',
            'GOMEL_OBL', 'GRODNO_OBL', 'MINSK_OBL', 'MOGILEV_OBL'
        );
        """
    )
    op.execute("DELETE FROM ref.region WHERE code = 'BY';")
    op.execute(
        """
        DELETE FROM ref.site_type
        WHERE code IN (
            'CITY', 'HIGHWAY', 'MALL', 'OFFICE', 'HOTEL',
            'GOVERNMENT', 'GAS_STATION', 'PARKING', 'OTHER'
        );
        """
    )
    op.execute('DELETE FROM ref.project_stage WHERE stage_no BETWEEN 0 AND 13;')
    op.execute(
        """
        DELETE FROM ref.cost_category
        WHERE (cost_kind, code) IN (
            ('CAPEX', 'EVSE'), ('CAPEX', 'ELECTRICAL'), ('CAPEX', 'GRID'),
            ('CAPEX', 'DESIGN'), ('CAPEX', 'CONSTRUCTION'), ('CAPEX', 'LANDSCAPE'),
            ('CAPEX', 'IT'), ('CAPEX', 'COMMISSION'), ('CAPEX', 'OTHER'),
            ('OPEX', 'ENERGY'), ('OPEX', 'RENT'), ('OPEX', 'MAINTENANCE'),
            ('OPEX', 'REPAIRS'), ('OPEX', 'COMM'), ('OPEX', 'IT'),
            ('OPEX', 'FEES'), ('OPEX', 'PERSONNEL'), ('OPEX', 'OTHER')
        );
        """
    )
    op.execute(
        'DELETE FROM ref.connector_type '
        "WHERE code IN ('TYPE2', 'CCS2', 'CHADEMO', 'GB_T');"
    )
    op.execute(
        "DELETE FROM ref.charger_type WHERE code IN ('AC', 'HYBRID', 'DC', 'OTHER');"
    )
