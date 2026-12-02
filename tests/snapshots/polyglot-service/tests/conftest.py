# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project

"""Fixtures shared by every test tier."""

from __future__ import annotations

import logging
import os
from collections.abc import Iterator

import pytest
from typer.testing import CliRunner

from hello_agentic_polyglot_service.settings import ENV_PREFIX, Settings

_COLOR_ENV_VARS = ("NO_COLOR", "FORCE_COLOR", "CLICOLOR", "CLICOLOR_FORCE")


def pytest_configure() -> None:
    """Clear color env vars before modules import Rich consoles."""
    for key in _COLOR_ENV_VARS:
        os.environ.pop(key, None)


@pytest.fixture(autouse=True)
def _isolate_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep local .env files and ambient env vars from leaking into tests."""
    for key in _COLOR_ENV_VARS:
        monkeypatch.delenv(key, raising=False)
    for key in [k for k in os.environ if k.startswith(ENV_PREFIX)]:
        monkeypatch.delenv(key)
    monkeypatch.setattr(
        Settings, "model_config", {**Settings.model_config, "env_file": None}
    )


@pytest.fixture(autouse=True)
def package_logger() -> Iterator[logging.Logger]:
    """The package logger, with its handlers and level restored afterwards."""
    package = logging.getLogger("hello_agentic_polyglot_service")
    handlers, level = list(package.handlers), package.level
    yield package
    package.handlers[:] = handlers
    package.setLevel(level)


@pytest.fixture
def cli_runner() -> CliRunner:
    """A typer test runner for invoking the CLI in-process."""
    return CliRunner()
