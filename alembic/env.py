import asyncio
from collections.abc import Iterable, MutableMapping
from typing import Literal

from alembic.operations import ops
from alembic.runtime.migration import MigrationContext
from sqlalchemy import Column, pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from alembic import context
from app.core.config import settings
from app.core.database import Base
from app.core.ddl import TABLE_SCHEMAS, TIMESTAMP_COLUMN, create_trigger_sql
from app.core.logging import get_logger
import app.models  # noqa: F401

logger = get_logger(__name__)


config = context.config

target_metadata = Base.metadata

SCHEMAS = TABLE_SCHEMAS


def include_name(
    name: str | None,
    type_: Literal[
        'schema',
        'table',
        'column',
        'index',
        'unique_constraint',
        'foreign_key_constraint',
        'check_constraint',
    ],
    parent_names: MutableMapping[
        Literal['schema_name', 'table_name', 'schema_qualified_table_name'],
        str | None,
    ],
) -> bool:
    if type_ == 'schema':
        return name in SCHEMAS
    if type_ == 'table':
        return parent_names.get('schema_name') in SCHEMAS
    return True


class CreateTriggerOp(ops.ExecuteSQLOp):
    @property
    def ops(self) -> list[ops.MigrateOperation]:
        return []


def _is_timestamp_column(item: object) -> bool:
    return isinstance(item, Column) and item.name == TIMESTAMP_COLUMN


def inject_updated_at_triggers(
    migration_context: MigrationContext,
    revision: str | Iterable[str | None] | Iterable[str],
    directives: list[ops.MigrationScript],
) -> None:
    for script in directives:
        for upgrade_ops in script.upgrade_ops_list:
            targets: dict[tuple[str | None, str], None] = {}

            for directive in upgrade_ops.ops:
                if isinstance(directive, ops.CreateTableOp):
                    if any(_is_timestamp_column(c) for c in directive.columns):
                        targets[(directive.schema, directive.table_name)] = None
                elif isinstance(directive, ops.ModifyTableOps):
                    for nested in directive.ops:
                        if isinstance(nested, ops.AddColumnOp) and _is_timestamp_column(
                            nested.column
                        ):
                            key = (directive.schema, directive.table_name)
                            targets[key] = None

            if not targets:
                continue

            upgrade_ops.ops.extend(
                CreateTriggerOp(create_trigger_sql(schema, table))
                for schema, table in targets
            )
            logger.debug(
                f'Injected {len(targets)} updated_at trigger directive(s) '
                f'for revision {revision}: '
                + ', '.join(
                    f'{schema}.{table}' if schema else table
                    for schema, table in targets
                )
            )


def run_migrations_offline() -> None:
    context.configure(
        url=settings.DB_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={'paramstyle': 'named'},
        include_schemas=True,
        include_name=include_name,
        process_revision_directives=inject_updated_at_triggers,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        include_schemas=True,
        include_name=include_name,
        process_revision_directives=inject_updated_at_triggers,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = create_async_engine(
        settings.DB_URL,
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    connectable = context.config.attributes.get('connection', None)
    if connectable is None:
        asyncio.run(run_async_migrations())
    else:
        do_run_migrations(connectable)


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
