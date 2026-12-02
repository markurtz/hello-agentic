# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project

"""Alembic environment: the API's SQLAlchemy tables, against DATABASE_URL."""

from __future__ import annotations

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy.engine import Connection
from sqlalchemy.pool import NullPool

from hello_agentic_polyglot_service_api import db

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = db.Base.metadata


def run_offline() -> None:
    """Write the SQL for the migrations without a connection (alembic --sql)."""
    context.configure(
        url=db.async_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """
    Configure Alembic and apply pending migrations over a live connection.

    :param connection: Sync-adapted SQLAlchemy connection from the async engine.
    """
    # Batch mode lets SQLite alter tables the way Postgres does.
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        render_as_batch=True,
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Apply migrations over a short-lived async engine."""
    connectable = db.create_db_engine(poolclass=NullPool)
    try:
        async with connectable.connect() as connection:
            await connection.run_sync(do_run_migrations)
    finally:
        await connectable.dispose()


def run_online() -> None:
    """Run async migrations inside Alembic's CLI entrypoint."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_offline()
else:
    run_online()
