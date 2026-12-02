# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project

"""Tests of the API through its ASGI app, with no server."""

from __future__ import annotations

import json
import os
from collections.abc import AsyncIterator
from pathlib import Path

import httpx2
import pytest
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.pool import NullPool, StaticPool

from hello_agentic_polyglot_service import __version__
from hello_agentic_polyglot_service_api import (
    API_VERSION,
    ApiSettings,
    app,
    cors_origins,
    create_app,
    db,
)
from hello_agentic_polyglot_service_api.db import Base, create_db_engine, get_session
from hello_agentic_polyglot_service_api.openapi import schema_json
from hello_agentic_polyglot_service_api.settings import API_ENV_PREFIX

pytestmark = pytest.mark.unit

SCHEMA = Path(__file__).parents[1] / "openapi.json"


@pytest.fixture
async def client() -> AsyncIterator[httpx2.AsyncClient]:
    """An async ASGI client backed by Postgres (TEST_DATABASE_URL) or SQLite."""
    test_url = os.environ.get("TEST_DATABASE_URL")
    if test_url:
        engine = create_db_engine(test_url, poolclass=NullPool)
    else:
        engine = create_db_engine("sqlite://", poolclass=StaticPool)
        async with engine.begin() as setup_conn:
            await setup_conn.run_sync(Base.metadata.create_all)

    conn = await engine.connect()
    trans = await conn.begin()
    session_factory = async_sessionmaker(
        bind=conn,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )

    async def session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as db_session:
            yield db_session

    app.dependency_overrides[get_session] = session
    try:
        async with (
            app.router.lifespan_context(app),
            httpx2.AsyncClient(
                transport=httpx2.ASGITransport(app=app),
                base_url="http://testserver",
            ) as test_client,
        ):
            yield test_client
    finally:
        app.dependency_overrides.clear()
        if trans.is_active:
            await trans.rollback()
        await conn.close()
        await engine.dispose()


class TestService:
    """Test suite for the service routes, guardrails, and the schema."""

    @pytest.mark.smoke
    async def test_health(self, client: httpx2.AsyncClient) -> None:
        """/health answers ok with the package version."""
        response = await client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok", "version": __version__}
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"

    @pytest.mark.smoke
    async def test_ready(self, client: httpx2.AsyncClient) -> None:
        """/ready confirms live database connectivity."""
        response = await client.get("/ready")
        assert response.status_code == 200
        assert response.json() == {"status": "ok", "version": __version__}

    @pytest.mark.regression
    async def test_ready_unavailable(self) -> None:
        """/ready answers 503 when the database check fails."""

        class _BrokenSession:
            async def execute(self, _stmt: object) -> None:
                raise SQLAlchemyError("connection refused")

        async def broken() -> AsyncIterator[object]:
            yield _BrokenSession()

        custom = create_app(ApiSettings(_env_file=None))
        custom.dependency_overrides[get_session] = broken
        async with httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app=custom),
            base_url="http://testserver",
        ) as test_client:
            response = await test_client.get("/ready")
        assert response.status_code == 503

    @pytest.mark.regression
    async def test_body_size_limit_returns_413(self) -> None:
        """Oversized request bodies are rejected at the ASGI boundary with 413."""
        custom = create_app(ApiSettings(_env_file=None, max_body_size=16))
        async with httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app=custom),
            base_url="http://testserver",
        ) as test_client:
            response = await test_client.post("/health", content=b"x" * 64)
        assert response.status_code == 413

    @pytest.mark.regression
    async def test_docs_disabled(self) -> None:
        """API_DOCS_ENABLED=false disables /docs, /redoc, and /openapi.json."""
        custom = create_app(ApiSettings(_env_file=None, docs_enabled=False))
        async with httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app=custom),
            base_url="http://testserver",
        ) as test_client:
            for path in ("/docs", "/redoc", "/openapi.json"):
                assert (await test_client.get(path)).status_code == 404

    @pytest.mark.sanity
    def test_schema_is_committed(self) -> None:
        """openapi.json is the schema the app serves (api:openapi writes it)."""
        served = json.loads(schema_json())
        assert json.loads(SCHEMA.read_text(encoding="utf-8")) == served
        assert served["info"]["version"] == API_VERSION
        operation_ids = [
            operation["operationId"]
            for methods in served["paths"].values()
            for operation in methods.values()
        ]
        assert len(operation_ids) == len(set(operation_ids))


class TestApiSettings:
    """Test suite for ApiSettings."""

    @pytest.mark.smoke
    def test_defaults(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """With no API_* env vars, ApiSettings uses safe loopback defaults."""
        for key in [key for key in os.environ if key.startswith(API_ENV_PREFIX)]:
            monkeypatch.delenv(key)
        monkeypatch.delenv("WEB_CONCURRENCY", raising=False)
        settings = ApiSettings(_env_file=None)
        assert settings.host == "127.0.0.1"
        assert settings.port == 8000
        assert settings.cors_origins == ()
        assert settings.max_body_size == 2 * 1024 * 1024
        assert settings.docs_enabled is True
        assert settings.workers == 1

    @pytest.mark.sanity
    def test_env_and_comma_cors_origins(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """API_* and WEB_CONCURRENCY env vars configure server and guardrails."""
        monkeypatch.setenv("API_HOST", "127.0.0.2")
        monkeypatch.setenv("API_PORT", "9000")
        monkeypatch.setenv(
            "API_CORS_ORIGINS", "http://127.0.0.1:3000, https://example.com"
        )
        monkeypatch.setenv("API_MAX_BODY_SIZE", "4096")
        monkeypatch.setenv("API_DOCS_ENABLED", "false")
        monkeypatch.setenv("WEB_CONCURRENCY", "2")
        settings = ApiSettings(_env_file=None)
        assert settings.host == "127.0.0.2"
        assert settings.port == 9000
        assert settings.cors_origins == (
            "http://127.0.0.1:3000",
            "https://example.com",
        )
        assert settings.max_body_size == 4096
        assert settings.docs_enabled is False
        assert settings.workers == 2
        assert cors_origins() == ["http://127.0.0.1:3000", "https://example.com"]
        monkeypatch.setenv("API_WORKERS", "4")
        assert ApiSettings(_env_file=None).workers == 4

    @pytest.mark.regression
    def test_invalid_port_and_frozen(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Out-of-range settings fail validation and instances are immutable."""
        monkeypatch.setenv("API_PORT", "70000")
        with pytest.raises(ValidationError, match="port"):
            ApiSettings(_env_file=None)
        monkeypatch.delenv("API_PORT")
        monkeypatch.setenv("API_MAX_BODY_SIZE", "0")
        with pytest.raises(ValidationError, match="max_body_size"):
            ApiSettings(_env_file=None)
        monkeypatch.delenv("API_MAX_BODY_SIZE")
        settings = ApiSettings(_env_file=None, port=8000)
        field_name = "port"
        with pytest.raises(ValidationError):
            setattr(settings, field_name, 8080)

    @pytest.mark.regression
    def test_rejects_null_cors_origin(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The opaque 'null' origin is rejected to prevent CWE-942 bypasses."""
        monkeypatch.setenv("API_CORS_ORIGINS", "null")
        with pytest.raises(ValidationError, match="null"):
            ApiSettings(_env_file=None)
        with pytest.raises(ValidationError, match="null"):
            ApiSettings(_env_file=None, cors_origins=("https://example.com", "null"))


class TestDatabase:
    """Test suite for database URL discovery and cached session factory."""

    @pytest.mark.regression
    def test_database_url_reads_dotenv(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """database_url reads DATABASE_URL from .env when the environment omits it."""
        monkeypatch.delenv("DATABASE_URL", raising=False)
        monkeypatch.chdir(tmp_path)
        (tmp_path / ".env").write_text(
            "DATABASE_URL=sqlite:///from_dotenv.db\n", encoding="utf-8"
        )
        assert db.database_url() == "sqlite:///from_dotenv.db"

    @pytest.mark.regression
    async def test_session_factory_is_cached_and_reset(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """get_session reuses one sessionmaker until dispose_engine clears it."""
        await db.dispose_engine()
        monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'cache.db'}")
        try:
            async with db._get_session_factory()() as first:
                factory_before = db._session_factory
                assert factory_before is not None
                assert first is not None
            async with db._get_session_factory()() as second:
                assert db._session_factory is factory_before
                assert second is not None
        finally:
            await db.dispose_engine()
        assert db._session_factory is None


# >>> hello-agentic:demo
class TestStats:
    """Test suite for POST /stats."""

    @pytest.mark.smoke
    async def test_counts(self, client: httpx2.AsyncClient) -> None:
        """The response is the root package's Stats for the text."""
        response = await client.post(
            "/stats", json={"text": "the cat and the hat", "top": 1}
        )
        assert response.status_code == 200
        body = response.json()
        assert body["words"] == 5
        assert body["top_words"] == [["the", 2]]

    @pytest.mark.regression
    async def test_negative_top_is_rejected(self, client: httpx2.AsyncClient) -> None:
        """A negative top fails validation with 422 before analyze runs."""
        response = await client.post("/stats", json={"text": "a", "top": -1})
        assert response.status_code == 422


class TestAnalyses:
    """Test suite for POST /analyses and GET /analyses/{id}."""

    @pytest.mark.smoke
    async def test_save_and_read_back(self, client: httpx2.AsyncClient) -> None:
        """A saved analysis comes back by its id with the same statistics."""
        saved = await client.post("/analyses", json={"text": "b a b", "top": 1})
        assert saved.status_code == 201
        body = saved.json()
        assert body["stats"]["top_words"] == [["b", 2]]
        read = await client.get(f"/analyses/{body['id']}")
        assert read.status_code == 200
        assert read.json() == body

    @pytest.mark.regression
    async def test_unknown_id_is_404(self, client: httpx2.AsyncClient) -> None:
        """An id with no analysis answers 404."""
        assert (await client.get("/analyses/999")).status_code == 404

    @pytest.mark.regression
    async def test_out_of_range_id_is_422(self, client: httpx2.AsyncClient) -> None:
        """IDs outside signed 32-bit integer bounds fail validation with 422."""
        assert (await client.get("/analyses/0")).status_code == 422
        assert (await client.get("/analyses/2147483648")).status_code == 422


# <<< hello-agentic:demo
