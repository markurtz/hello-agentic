# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project

"""
HTTP API of hello-agentic-polyglot-service.

``create_app`` builds the FastAPI application and ``app`` is the instance the
server runs (``uvicorn hello_agentic_polyglot_service_api:app``).
The schema it serves is committed as ``apps/api/openapi.json``, which
``mise run api:lint`` keeps current.
"""

from __future__ import annotations

import asyncio  # hello-agentic:demo
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import UTC, datetime  # hello-agentic:demo
from typing import Annotated

import fastapi
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.routing import APIRoute
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from hello_agentic_polyglot_service import __version__
from hello_agentic_polyglot_service.stats import Stats, analyze  # hello-agentic:demo
from hello_agentic_polyglot_service_api import db
from hello_agentic_polyglot_service_api.db import (
    Analysis,  # hello-agentic:demo
    get_session,
)
from hello_agentic_polyglot_service_api.settings import ApiSettings

__all__ = [
    "API_VERSION",
    "ApiSettings",
    "ErrorDetail",
    "Health",
    "app",
    "cors_origins",
    "create_app",
]

API_VERSION: Annotated[
    str,
    "The API contract's version: bump the major for a breaking change.",
] = "1.0.0"


class Health(BaseModel):
    """The service's health and the package version it runs."""

    status: Annotated[str, Field(description="Always ok while the service answers.")]
    version: Annotated[str, Field(description="The version of the package it runs.")]


class ErrorDetail(BaseModel):
    """Error response body returned by FastAPI HTTP exceptions."""

    detail: Annotated[str, Field(description="Human-readable error message.")]


SessionDep = Annotated[AsyncSession, fastapi.Depends(get_session)]


# >>> hello-agentic:demo
class AnalyzeRequest(BaseModel):
    """A text to analyze."""

    # Bounded, so one request cannot hold a worker on an unbounded body.
    text: Annotated[
        str,
        Field(max_length=1_000_000, description="The text to analyze (at most 1 MB)."),
    ]
    top: Annotated[
        int, Field(ge=0, le=1000, description="How many top words to return.")
    ] = 10


class AnalysisRead(BaseModel):
    """A saved analysis: its id, the text and options, and the statistics."""

    id: Annotated[int, Field(description="The analysis id, for GET /analyses/{id}.")]
    text: Annotated[str, Field(description="The text that was analyzed.")]
    top: Annotated[int, Field(description="How many top words were asked for.")]
    created_at: Annotated[datetime, Field(description="When it was saved (UTC).")]
    stats: Annotated[Stats, Field(description="The text's statistics.")]

    @classmethod
    def of(cls, row: Analysis) -> AnalysisRead:
        """
        Build the response for a stored row.

        :param row: A saved analysis.
        :returns: The response model.
        """
        stats = Stats(
            words=row.words,
            chars=row.chars,
            lines=row.lines,
            top_words=[(word, count) for word, count in row.top_words],
        )
        # SQLite drops the zone on the way back; the rows are written in UTC.
        created = row.created_at
        return cls(
            id=row.id,
            text=row.text,
            top=row.top,
            created_at=created if created.tzinfo else created.replace(tzinfo=UTC),
            stats=stats,
        )


# <<< hello-agentic:demo


def cors_origins() -> list[str]:
    """
    Read the browser origins allowed to call the API from ``API_CORS_ORIGINS``.

    :returns: The comma-separated origins, or none when the variable is unset.
    """
    return list(ApiSettings().cors_origins)


def _operation_id(route: APIRoute) -> str:
    """
    Name each operation after its route function, for readable generated clients.

    :param route: The route being added to the schema.
    :returns: The route function's name, such as ``health``.
    """
    return route.name


class _SecurityHeadersMiddleware:
    """Attach baseline defensive HTTP response headers on every ASGI response."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers.setdefault("x-content-type-options", "nosniff")
                headers.setdefault("referrer-policy", "strict-origin-when-cross-origin")
            await send(message)

        await self.app(scope, receive, send_with_headers)


@asynccontextmanager
async def _lifespan(_api: FastAPI) -> AsyncGenerator[None]:
    """Close the database pool when the server stops."""
    yield
    await db.dispose_engine()


def create_app(settings: ApiSettings | None = None) -> FastAPI:
    """
    Build the API application.

    :param settings: Optional pre-loaded API settings.
    :returns: The FastAPI app with every route.
    """
    cfg = settings or ApiSettings()
    api = FastAPI(
        title="hello-agentic-polyglot-service API",
        version=API_VERSION,
        description="HTTP API of hello-agentic-polyglot-service.",
        generate_unique_id_function=_operation_id,
        max_body_size=cfg.max_body_size,
        docs_url="/docs" if cfg.docs_enabled else None,
        redoc_url="/redoc" if cfg.docs_enabled else None,
        openapi_url="/openapi.json" if cfg.docs_enabled else None,
        lifespan=_lifespan,
    )
    if origins := list(cfg.cors_origins):
        api.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_methods=["GET", "POST"],
            allow_headers=["content-type"],
        )
    api.add_middleware(_SecurityHeadersMiddleware)

    @api.get("/health", tags=["service"])
    async def health() -> Health:
        """Report that the service process is up."""
        return Health(status="ok", version=__version__)

    @api.get(
        "/ready",
        tags=["service"],
        responses={
            503: {"model": ErrorDetail, "description": "Database unavailable"},
        },
    )
    async def ready(session: SessionDep) -> Health:
        """Verify database connectivity before accepting traffic."""
        try:
            await session.execute(text("SELECT 1"))
        except SQLAlchemyError as exc:
            raise fastapi.HTTPException(
                status_code=503, detail="database unavailable"
            ) from exc
        return Health(status="ok", version=__version__)

    # >>> hello-agentic:demo
    @api.post("/stats", tags=["stats"])
    def stats(request: AnalyzeRequest) -> Stats:
        """Count a text's words, characters and lines, and rank its top words."""
        return analyze(request.text, request.top)

    @api.post("/analyses", status_code=201, tags=["analyses"])
    async def create_analysis(
        request: AnalyzeRequest, session: SessionDep
    ) -> AnalysisRead:
        """Analyze a text and save the result."""
        computed = await asyncio.to_thread(analyze, request.text, request.top)
        row = Analysis(
            text=request.text,
            top=request.top,
            words=computed.words,
            chars=computed.chars,
            lines=computed.lines,
            top_words=list(computed.top_words),
        )
        session.add(row)
        await session.commit()
        await session.refresh(row)
        return AnalysisRead.of(row)

    @api.get(
        "/analyses/{analysis_id}",
        tags=["analyses"],
        responses={
            404: {"model": ErrorDetail, "description": "Analysis not found"},
        },
    )
    async def read_analysis(
        analysis_id: Annotated[int, fastapi.Path(ge=1, le=2_147_483_647)],
        session: SessionDep,
    ) -> AnalysisRead:
        """Return a saved analysis, or 404 when there is none with that id."""
        row = await session.get(Analysis, analysis_id)
        if row is None:
            raise fastapi.HTTPException(status_code=404, detail="analysis not found")
        return AnalysisRead.of(row)

    # <<< hello-agentic:demo
    return api


app = create_app()
