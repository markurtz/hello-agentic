# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project

"""
Settings for the hello-agentic-polyglot-service API.

Each field reads ``API_<FIELD>`` from the environment and ``.env`` (with
``workers`` also reading ``WEB_CONCURRENCY``), matching ``.env.example``.
"""

from __future__ import annotations

from typing import Annotated

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

__all__ = ["API_ENV_PREFIX", "ApiSettings"]

API_ENV_PREFIX: Annotated[
    str, "Prefix of every API server settings environment variable."
] = "API_"


class ApiSettings(BaseSettings):
    """Configuration for the hello-agentic-polyglot-service HTTP API server."""

    model_config = SettingsConfigDict(
        env_prefix=API_ENV_PREFIX,
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
        populate_by_name=True,
    )

    host: Annotated[str, Field(description="Address the API server binds.")] = (
        "127.0.0.1"
    )
    port: Annotated[
        int, Field(ge=1, le=65535, description="Port the API server listens on.")
    ] = 8000
    cors_origins: Annotated[
        tuple[str, ...],
        NoDecode,
        Field(
            description="Browser origins allowed to call the API "
            "(comma-separated in API_CORS_ORIGINS)."
        ),
    ] = ()
    max_body_size: Annotated[
        int,
        Field(
            ge=1,
            description=(
                "Maximum request body size in bytes enforced by ASGI "
                "(API_MAX_BODY_SIZE)."
            ),
        ),
    ] = 2 * 1024 * 1024
    docs_enabled: Annotated[
        bool,
        Field(description="Serve /docs, /redoc, and /openapi.json (API_DOCS_ENABLED)."),
    ] = True
    workers: Annotated[
        int,
        Field(
            ge=1,
            validation_alias=AliasChoices("API_WORKERS", "WEB_CONCURRENCY"),
            description=(
                "Number of Uvicorn worker processes (API_WORKERS or WEB_CONCURRENCY)."
            ),
        ),
    ] = 1

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _parse_cors_origins(cls, value: object) -> tuple[str, ...]:
        """Parse comma-separated origins from environment strings cleanly."""
        if value is None or value == "":
            return ()
        if isinstance(value, str):
            origins = tuple(item.strip() for item in value.split(",") if item.strip())
        elif isinstance(value, (list, tuple)):
            origins = tuple(str(item).strip() for item in value if str(item).strip())
        else:
            raise TypeError("cors_origins must be a comma-separated string or sequence")
        if any(origin.lower() == "null" for origin in origins):
            raise ValueError("cors_origins must not include 'null'")
        return origins
