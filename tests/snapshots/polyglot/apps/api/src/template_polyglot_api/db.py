# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

"""
The API's database: SQLModel tables and the sessions routes use.

The URL comes from ``DATABASE_URL`` (a SQLite file in the working folder when it
is unset). Alembic owns the schema: change a table here, then write its migration
with ``mise run db:revision "<what changed>"``; ``mise run db:lint`` fails until
the migrations match the tables.
"""

from __future__ import annotations

import os
import threading
from collections.abc import Iterator
from datetime import UTC, datetime  # template:demo
from typing import Annotated, Any

import sqlmodel  # template:demo
from sqlalchemy import JSON, Column, DateTime  # template:demo
from sqlalchemy.engine import Engine
from sqlalchemy.event import listen
from sqlmodel import Session, SQLModel, create_engine

__all__ = [
    "DEFAULT_URL",
    "NAMING_CONVENTION",
    "Analysis",  # template:demo
    "create_db_engine",
    "database_url",
    "dispose_engine",
    "get_engine",
    "get_session",
]

DEFAULT_URL: Annotated[str, "The database when DATABASE_URL is unset."] = (
    "sqlite:///template_polyglot.db"
)
NAMING_CONVENTION: Annotated[
    dict[str, str],
    "Constraint names, so migrations can drop and rename them on every database.",
] = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}
# Set before any table is declared: the names are given as constraints attach.
SQLModel.metadata.naming_convention = NAMING_CONVENTION


def database_url() -> str:
    """
    Return the database URL the API connects to.

    :returns: DATABASE_URL, or the SQLite default.
    """
    return os.environ.get("DATABASE_URL") or DEFAULT_URL


def create_db_engine(url: str | None = None, **options: Any) -> Engine:
    """
    Create an engine for the database.

    SQLite connections may be shared across threads and enforce foreign keys,
    which SQLite leaves off by default.

    :param url: A SQLAlchemy URL; None reads DATABASE_URL.
    :param options: More ``create_engine`` options, such as ``poolclass``.
    :returns: The engine.
    """
    url = url or database_url()
    sqlite = url.startswith("sqlite")
    args = {"check_same_thread": False} if sqlite else {}
    engine = create_engine(url, connect_args=args, pool_pre_ping=True, **options)
    if sqlite:
        listen(engine, "connect", _sqlite_pragmas)
    return engine


_engine: Engine | None = None
_engine_lock = threading.Lock()


def get_engine() -> Engine:
    """
    Return the process's engine, made on first use.

    FastAPI runs sync dependencies in a thread pool, so the first requests can
    arrive together; the lock makes sure only one engine (and pool) is made.

    :returns: The shared engine.
    """
    global _engine  # noqa: PLW0603 - one engine per process
    with _engine_lock:
        if _engine is None:
            _engine = create_db_engine()
        return _engine


def dispose_engine() -> None:
    """Close the shared engine's pooled connections (the app calls it on shutdown)."""
    global _engine  # noqa: PLW0603 - one engine per process
    with _engine_lock:
        if _engine is not None:
            _engine.dispose()
            _engine = None


def get_session() -> Iterator[Session]:
    """
    Yield a session for one request (a FastAPI dependency).

    :returns: An iterator over one session, closed after the request.
    """
    with Session(get_engine()) as session:
        yield session


def _sqlite_pragmas(connection: Any, _record: Any) -> None:
    cursor = connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


# >>> template:demo
class Analysis(sqlmodel.SQLModel, table=True):
    """One saved analysis: the text, its options and its statistics."""

    __tablename__ = "analyses"

    id: int | None = sqlmodel.Field(default=None, primary_key=True)
    text: str
    top: int
    words: int
    chars: int
    lines: int
    top_words: list[tuple[str, int]] = sqlmodel.Field(
        sa_column=Column(JSON, nullable=False)
    )
    created_at: datetime = sqlmodel.Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )


# <<< template:demo
