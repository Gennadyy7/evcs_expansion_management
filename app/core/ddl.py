from collections.abc import Sequence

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


def drop_trigger_sql(schema: str | None, table_name: str) -> str:
    return (
        f'DROP TRIGGER IF EXISTS {trigger_name(table_name)} '
        f'ON {qualified_name(schema, table_name)}'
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


def missing_triggers_sql(schemas: Sequence[str] = TABLE_SCHEMAS) -> str:
    schema_list = ', '.join(f"'{schema}'" for schema in schemas)
    return f"""
SELECT c.table_schema, c.table_name
FROM information_schema.columns AS c
JOIN information_schema.tables AS t
  ON t.table_schema = c.table_schema
 AND t.table_name = c.table_name
WHERE c.column_name = '{TIMESTAMP_COLUMN}'
  AND t.table_type = 'BASE TABLE'
  AND c.table_schema IN ({schema_list})
  AND NOT EXISTS (
        SELECT 1
        FROM pg_trigger AS tg
        JOIN pg_class AS rel ON rel.oid = tg.tgrelid
        JOIN pg_namespace AS nsp ON nsp.oid = rel.relnamespace
        WHERE NOT tg.tgisinternal
          AND nsp.nspname = c.table_schema
          AND rel.relname = c.table_name
          AND tg.tgname = '{TRIGGER_PREFIX}' || c.table_name || '{TRIGGER_SUFFIX}'
      )
ORDER BY 1, 2
"""
