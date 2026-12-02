# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project

"""
The API's database: async SQLAlchemy 2.1 tables and sessions.

The URL comes from ``DATABASE_URL`` (a SQLite file in the working folder when it
is unset). Plain ``sqlite://`` and ``postgresql://`` schemes normalize cleanly to
``sqlite+aiosqlite://`` and ``postgresql+psycopg://``. Alembic owns the schema:
change a table here, then write its migration with
``mise run db:revision "<what changed>"``; ``mise run db:lint`` fails until the
migrations match the tables.
"""

from __future__ import annotations

import os
import threading
from collections.abc import AsyncIterator
from datetime import UTC, datetime  # hello-agentic:demo
from typing import Annotated, Any

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import (
    JSON,  # hello-agentic:demo
    DateTime,  # hello-agentic:demo
    MetaData,
    Text,  # hello-agentic:demo
)
from sqlalchemy.engine import make_url
from sqlalchemy.event import listen
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,  # hello-agentic:demo
    mapped_column,  # hello-agentic:demo
)

__all__ = [
    "DEFAULT_URL",
    "NAMING_CONVENTION",
    "Analysis",  # hello-agentic:demo
    "Base",
    "async_database_url",
    "create_db_engine",
    "database_url",
    "dispose_engine",
    "get_engine",
    "get_session",
]

DEFAULT_URL: Annotated[str, "The database when DATABASE_URL is unset."] = (
    "sqlite:///hello_agentic_polyglot_service.db"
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


class Base(DeclarativeBase):
    """Declarative base carrying the shared constraint naming convention."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class _DatabaseSettings(BaseSettings):
    """Database URL read from the environment and ``.env``."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    database_url: Annotated[str, Field(validation_alias="DATABASE_URL")] = ""


def database_url() -> str:
    """
    Return the raw database URL configured for the API.

    :returns: DATABASE_URL, or the SQLite default.
    """
    return (
        os.environ.get("DATABASE_URL")
        or _DatabaseSettings().database_url
        or DEFAULT_URL
    )


def async_database_url(url: str | None = None) -> str:
    """
    Normalize a database URL onto an async SQLAlchemy driver.

    :param url: Raw URL, or None to read ``DATABASE_URL``.
    :returns: Async SQLAlchemy URL using ``aiosqlite`` or ``psycopg``.
    """
    parsed = make_url(url or database_url())
    if parsed.drivername == "sqlite":
        parsed = parsed.set(drivername="sqlite+aiosqlite")
    elif parsed.drivername in {"postgresql", "postgres"}:
        parsed = parsed.set(drivername="postgresql+psycopg")
    return parsed.render_as_string(hide_password=False)


def create_db_engine(url: str | None = None, **options: Any) -> AsyncEngine:
    """
    Create an async engine for the database.

    SQLite connections enable foreign keys and lock timeouts (plus WAL on
    file-backed databases); non-SQLite pools enable connection recycling.

    :param url: A SQLAlchemy URL; None reads DATABASE_URL.
    :param options: Additional ``create_async_engine`` options, such as ``poolclass``.
    :returns: The async engine.
    """
    resolved = async_database_url(url)
    parsed = make_url(resolved)
    is_sqlite = parsed.get_backend_name() == "sqlite"
    file_backed = is_sqlite and parsed.database not in {None, "", ":memory:"}

    kwargs: dict[str, Any] = dict(options)
    kwargs.setdefault("pool_pre_ping", True)
    if is_sqlite:
        connect_args = dict(kwargs.pop("connect_args", {}))
        connect_args.setdefault("check_same_thread", False)
        kwargs["connect_args"] = connect_args
    else:
        kwargs.setdefault("pool_recycle", 1800)

    engine = create_async_engine(resolved, **kwargs)
    if is_sqlite:
        listen(
            engine.sync_engine,
            "connect",
            lambda conn, record: _sqlite_pragmas(conn, record, wal=file_backed),
        )
    return engine


_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None
_engine_lock = threading.Lock()


def get_engine() -> AsyncEngine:
    """
    Return the process's async engine, created on first use.

    :returns: The shared async engine.
    """
    global _engine  # noqa: PLW0603 - one engine per process
    with _engine_lock:
        if _engine is None:
            _engine = create_db_engine()
        return _engine


def _get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Return the cached async sessionmaker bound to the shared engine."""
    global _engine, _session_factory  # noqa: PLW0603 - one factory per process
    with _engine_lock:
        if _engine is None:
            _engine = create_db_engine()
        if _session_factory is None:
            _session_factory = async_sessionmaker(_engine, expire_on_commit=False)
        return _session_factory


async def dispose_engine() -> None:
    """Close the shared engine's pooled connections on application shutdown."""
    global _engine, _session_factory  # noqa: PLW0603 - one engine per process
    with _engine_lock:
        engine = _engine
        _engine = None
        _session_factory = None
    if engine is not None:
        await engine.dispose()


async def get_session() -> AsyncIterator[AsyncSession]:
    """
    Yield an async session for one request (a FastAPI dependency).

    :returns: An async iterator over one session, closed after the request.
    """
    async with _get_session_factory()() as session:
        yield session


def _sqlite_pragmas(connection: Any, _record: Any, *, wal: bool = False) -> None:
    cursor = connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=5000")
        if wal:
            cursor.execute("PRAGMA journal_mode=WAL")
    finally:
        cursor.close()


# >>> hello-agentic:demo
class Analysis(Base):
    """One saved analysis: the text, its options and its statistics."""

    __tablename__ = "analyses"

    id: Mapped[int] = mapped_column(primary_key=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    top: Mapped[int] = mapped_column(nullable=False)
    words: Mapped[int] = mapped_column(nullable=False)
    chars: Mapped[int] = mapped_column(nullable=False)
    lines: Mapped[int] = mapped_column(nullable=False)
    top_words: Mapped[list[tuple[str, int]]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )


# <<< hello-agentic:demo
