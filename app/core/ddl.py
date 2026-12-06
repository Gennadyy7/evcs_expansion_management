INFRA_SCHEMA: str = 'infra'

TIMESTAMP_FUNCTION: str = 'set_updated_at'
TIMESTAMP_COLUMN: str = 'updated_at'

TRIGGER_PREFIX: str = 'trg_'
TRIGGER_SUFFIX: str = '_updated_at'

FUNCTION_QUALNAME: str = f'{INFRA_SCHEMA}.{TIMESTAMP_FUNCTION}'

TABLE_SCHEMAS: tuple[str, ...] = (
    'ref',
    'core',
    'pm',
    'integration',
    'finance',
    'ops',
)

ALL_SCHEMAS: tuple[str, ...] = (INFRA_SCHEMA, *TABLE_SCHEMAS, 'mart')


def qualified_name(schema: str | None, name: str) -> str:
    return name if schema is None else f'{schema}.{name}'


def trigger_name(table_name: str) -> str:
    return f'{TRIGGER_PREFIX}{table_name}{TRIGGER_SUFFIX}'


def create_trigger_sql(schema: str | None, table_name: str) -> str:
    return (
        f'CREATE OR REPLACE TRIGGER {trigger_name(table_name)} '
        f'BEFORE UPDATE ON {qualified_name(schema, table_name)} '
        f'FOR EACH ROW EXECUTE FUNCTION {FUNCTION_QUALNAME}()'
    )


def create_schema_sql(schema: str) -> str:
    return f'CREATE SCHEMA IF NOT EXISTS {schema}'


def drop_schema_sql(schema: str) -> str:
    return f'DROP SCHEMA IF EXISTS {schema} CASCADE'


CREATE_FUNCTION_SQL: str = f"""
CREATE OR REPLACE FUNCTION {FUNCTION_QUALNAME}()
RETURNS trigger
LANGUAGE plpgsql
AS $fn$
BEGIN
    IF NEW.{TIMESTAMP_COLUMN} IS NOT DISTINCT FROM OLD.{TIMESTAMP_COLUMN} THEN
        NEW.{TIMESTAMP_COLUMN} := now();
    END IF;
    RETURN NEW;
END;
$fn$
"""

COMMENT_FUNCTION_SQL: str = (
    f'COMMENT ON FUNCTION {FUNCTION_QUALNAME}() IS '
    f"'Maintains {TIMESTAMP_COLUMN} on UPDATE for every table using "
    f"TimestampMixin. A value assigned explicitly by the statement is kept.'"
)

DROP_FUNCTION_SQL: str = f'DROP FUNCTION IF EXISTS {FUNCTION_QUALNAME}()'
