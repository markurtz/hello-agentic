# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

"""Tests of the API through its ASGI app, with no server."""

from __future__ import annotations

import json
import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from template_polyglot import __version__
from template_polyglot_api import API_VERSION, ApiSettings, app, cors_origins
from template_polyglot_api.db import get_session
from template_polyglot_api.openapi import schema_json
from template_polyglot_api.settings import API_ENV_PREFIX

pytestmark = pytest.mark.unit

SCHEMA = Path(__file__).parents[1] / "openapi.json"


@pytest.fixture
def client() -> Iterator[TestClient]:
    """A client that calls the app in process, over an in-memory database."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(engine)

    def session() -> Iterator[Session]:
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_session] = session
    # The with block runs the app's lifespan, as a server would.
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


class TestService:
    """Test suite for the service routes and the schema."""

    @pytest.mark.smoke
    def test_health(self, client: TestClient) -> None:
        """/health answers ok with the package version."""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok", "version": __version__}

    @pytest.mark.sanity
    def test_schema_is_committed(self) -> None:
        """openapi.json is the schema the app serves (api:openapi writes it)."""
        served = json.loads(schema_json())
        assert json.loads(SCHEMA.read_text(encoding="utf-8")) == served
        assert served["info"]["version"] == API_VERSION


class TestApiSettings:
    """Test suite for ApiSettings."""

    @pytest.mark.smoke
    def test_defaults(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """With no API_* env vars, ApiSettings uses safe loopback defaults."""
        for key in [key for key in os.environ if key.startswith(API_ENV_PREFIX)]:
            monkeypatch.delenv(key)
        settings = ApiSettings(_env_file=None)
        assert settings.host == "127.0.0.1"
        assert settings.port == 8000
        assert settings.cors_origins == ()

    @pytest.mark.sanity
    def test_env_and_comma_cors_origins(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """API_* env vars bind host, port, and comma-separated CORS origins."""
        monkeypatch.setenv("API_HOST", "127.0.0.2")
        monkeypatch.setenv("API_PORT", "9000")
        monkeypatch.setenv(
            "API_CORS_ORIGINS", "http://127.0.0.1:3000, https://example.com"
        )
        settings = ApiSettings(_env_file=None)
        assert settings.host == "127.0.0.2"
        assert settings.port == 9000
        assert settings.cors_origins == (
            "http://127.0.0.1:3000",
            "https://example.com",
        )
        assert cors_origins() == ["http://127.0.0.1:3000", "https://example.com"]

    @pytest.mark.regression
    def test_invalid_port_and_frozen(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Out-of-range ports fail validation and instances are immutable."""
        monkeypatch.setenv("API_PORT", "70000")
        with pytest.raises(ValidationError, match="port"):
            ApiSettings(_env_file=None)
        settings = ApiSettings(_env_file=None, port=8000)
        field_name = "port"
        with pytest.raises(ValidationError):
            setattr(settings, field_name, 8080)


# >>> template:demo
class TestStats:
    """Test suite for POST /stats."""

    @pytest.mark.smoke
    def test_counts(self, client: TestClient) -> None:
        """The response is the root package's Stats for the text."""
        response = client.post("/stats", json={"text": "the cat and the hat", "top": 1})
        assert response.status_code == 200
        body = response.json()
        assert body["words"] == 5
        assert body["top_words"] == [["the", 2]]

    @pytest.mark.regression
    def test_negative_top_is_rejected(self, client: TestClient) -> None:
        """A negative top fails validation with 422 before analyze runs."""
        response = client.post("/stats", json={"text": "a", "top": -1})
        assert response.status_code == 422


class TestAnalyses:
    """Test suite for POST /analyses and GET /analyses/{id}."""

    @pytest.mark.smoke
    def test_save_and_read_back(self, client: TestClient) -> None:
        """A saved analysis comes back by its id with the same statistics."""
        saved = client.post("/analyses", json={"text": "b a b", "top": 1})
        assert saved.status_code == 201
        body = saved.json()
        assert body["stats"]["top_words"] == [["b", 2]]
        read = client.get(f"/analyses/{body['id']}")
        assert read.status_code == 200
        assert read.json() == body

    @pytest.mark.regression
    def test_unknown_id_is_404(self, client: TestClient) -> None:
        """An id with no analysis answers 404."""
        assert client.get("/analyses/999").status_code == 404


# <<< template:demo
