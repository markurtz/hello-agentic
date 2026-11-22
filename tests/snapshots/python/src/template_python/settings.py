# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-python project

"""
Settings for template-python, read from the environment and ``.env``.

One ``BaseSettings`` class holds every option (A1.4). Each field reads the
environment variable named ``TEMPLATE_PYTHON_<FIELD>``, for example
``TEMPLATE_PYTHON_LOG_LEVEL=debug``.

Example:
    .. code-block:: python

        from template_python.settings import Settings

        assert Settings(log_level="debug").log_level == "debug"
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

__all__ = ["ENV_PREFIX", "LogLevel", "Settings"]

ENV_PREFIX: Annotated[str, "Prefix of every settings environment variable."] = (
    "TEMPLATE_PYTHON_"
)


class LogLevel(StrEnum):
    """Log levels for the package's loggers."""

    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class Settings(BaseSettings):
    """Every option of template-python, with its default."""

    model_config = SettingsConfigDict(
        env_prefix=ENV_PREFIX, env_file=".env", extra="ignore"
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
