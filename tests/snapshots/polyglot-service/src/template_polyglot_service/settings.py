# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot-service project

"""
Settings for template-polyglot-service, read from the environment and ``.env``.

One ``BaseSettings`` class holds every option. Each field reads the
environment variable named ``TEMPLATE_POLYGLOT_SERVICE_<FIELD>``, for example
``TEMPLATE_POLYGLOT_SERVICE_LOG_LEVEL=debug``.

Example:
    .. code-block:: python

        from template_polyglot_service.settings import Settings

        assert Settings(log_level="debug").log_level == "debug"
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

__all__ = ["ENV_PREFIX", "LogLevel", "Settings"]

ENV_PREFIX: Annotated[str, "Prefix of every settings environment variable."] = (
    "TEMPLATE_POLYGLOT_SERVICE_"
)


class LogLevel(StrEnum):
    """Log levels for the package's loggers; values match in any case."""

    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"

    @classmethod
    def _missing_(cls, value: object) -> LogLevel | None:
        """Accept ``DEBUG`` or ``Debug`` as well as ``debug``."""
        if isinstance(value, str):
            return next((level for level in cls if level.value == value.lower()), None)
        return None


class Settings(BaseSettings):
    """Every option of template-polyglot-service, with its default."""

    model_config = SettingsConfigDict(
        env_prefix=ENV_PREFIX,
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    log_level: Annotated[
        LogLevel, Field(description="Log level for the package's loggers.")
    ] = LogLevel.WARNING
    opentelemetry: Annotated[
        bool,
        Field(
            description="Also send log records to OpenTelemetry "
            "(needs the opentelemetry extra)."
        ),
    ] = False
    # >>> template:demo
    top_words: Annotated[
        int, Field(ge=0, description="How many common words `stats` lists.")
    ] = 10
    # <<< template:demo
