# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-python project

"""Integration tests for the CLI (src/template_python/__main__.py)."""

from __future__ import annotations

import logging

import pytest
from rich.logging import RichHandler
from typer.testing import CliRunner

from template_python import __version__
from template_python.__main__ import LogLevel, app, configure_logging

pytestmark = pytest.mark.integration


class TestRoot:
    """Test suite for the CLI's root options."""

    @pytest.mark.smoke
    def test_version(self, cli_runner: CliRunner) -> None:
        """--version prints the package version and exits 0."""
        result = cli_runner.invoke(app, ["--version"])
        assert result.exit_code == 0
        assert __version__ in result.output

    @pytest.mark.sanity
    def test_help(self, cli_runner: CliRunner) -> None:
        """--help lists the root options."""
        result = cli_runner.invoke(app, ["--help"])
        assert result.exit_code == 0
        assert "--log-level" in result.output


class TestConfigureLogging:
    """Test suite for configure_logging."""

    @pytest.mark.regression
    def test_adds_one_rich_handler(self) -> None:
        """Repeated calls set the level and never stack handlers."""
        logger = logging.getLogger("template_python")
        before = list(logger.handlers)
        try:
            configure_logging(LogLevel.DEBUG)
            configure_logging(LogLevel.INFO)
            rich = [h for h in logger.handlers if isinstance(h, RichHandler)]
            assert len(rich) == 1
            assert logger.level == logging.INFO
        finally:
            logger.handlers = before
            logger.setLevel(logging.NOTSET)
