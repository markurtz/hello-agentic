# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

"""Alembic environment: the API's SQLModel tables, against DATABASE_URL."""

from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy.pool import NullPool
from sqlmodel import SQLModel

from template_polyglot_api import db

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = SQLModel.metadata


def run_offline() -> None:
    """Write the SQL for the migrations without a connection (alembic --sql)."""
    context.configure(
        url=db.database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_online() -> None:
    """Apply the migrations over a connection to the database."""
    # A one-off run needs no pool; NullPool closes the connection when done.
    with db.create_db_engine(poolclass=NullPool).connect() as connection:
        # Batch mode lets SQLite alter tables the way Postgres does.
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=True,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_offline()
else:
    run_online()
