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
from collections.abc import Iterator
from datetime import UTC, datetime  # template:demo
from typing import Annotated

import sqlmodel  # template:demo
from sqlalchemy import JSON, Column, DateTime  # template:demo
from sqlalchemy.engine import Engine
from sqlmodel import Session, create_engine

__all__ = [
    "DEFAULT_URL",
    "Analysis",  # template:demo
    "create_db_engine",
    "database_url",
    "get_session",
]

DEFAULT_URL: Annotated[str, "The database when DATABASE_URL is unset."] = (
    "sqlite:///template_polyglot.db"
)


def database_url() -> str:
    """
    Return the database URL the API connects to.

    :returns: DATABASE_URL, or the SQLite default.
    """
    return os.environ.get("DATABASE_URL") or DEFAULT_URL


def create_db_engine(url: str | None = None) -> Engine:
    """
    Create an engine for the database.

    :param url: A SQLAlchemy URL; None reads DATABASE_URL.
    :returns: The engine. SQLite connections may be shared across threads.
    """
    url = url or database_url()
    args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=args, pool_pre_ping=True)


_engine: Engine | None = None


def get_session() -> Iterator[Session]:
    """
    Yield a session for one request (a FastAPI dependency).

    :returns: An iterator over one session, closed after the request.
    """
    global _engine  # noqa: PLW0603 - one engine per process, made on first use
    if _engine is None:
        _engine = create_db_engine()
    with Session(_engine) as session:
        yield session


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
