# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

"""Tests of the API through its ASGI app, with no server."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from template_polyglot import __version__
from template_polyglot_api import API_VERSION, app
from template_polyglot_api.db import get_session
from template_polyglot_api.openapi import schema_json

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
