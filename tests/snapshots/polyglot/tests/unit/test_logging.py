# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

"""Unit tests for the CLI's logging setup (src/template_polyglot/__main__.py)."""

from __future__ import annotations

import logging
import sys
from collections.abc import Iterator

import pytest
from rich.logging import RichHandler

from template_polyglot.__main__ import configure_logging
from template_polyglot.settings import LogLevel, Settings

pytestmark = pytest.mark.unit


@pytest.fixture
def package_logger() -> Iterator[logging.Logger]:
    """The package logger, with its handlers and level restored afterwards."""
    package = logging.getLogger("template_polyglot")
    handlers, level = list(package.handlers), package.level
    yield package
    package.handlers[:] = handlers
    package.setLevel(level)


class TestConfigureLogging:
    """Test suite for :func:`configure_logging`."""

    @pytest.mark.smoke
    def test_sets_level(self, package_logger: logging.Logger) -> None:
        """The package logger takes the requested level."""
        configure_logging(LogLevel.DEBUG)
        assert package_logger.level == logging.DEBUG

    @pytest.mark.sanity
    def test_adds_one_rich_handler(self, package_logger: logging.Logger) -> None:
        """Repeated calls keep a single rich handler."""
        configure_logging(LogLevel.INFO)
        configure_logging(LogLevel.WARNING)
        rich = [h for h in package_logger.handlers if isinstance(h, RichHandler)]
        assert len(rich) == 1

    @pytest.mark.sanity
    def test_opentelemetry_handler(self, package_logger: logging.Logger) -> None:
        """With opentelemetry on and the extra installed, one OTel handler is added."""
        logs = pytest.importorskip("opentelemetry.instrumentation.logging.handler")
        settings = Settings(opentelemetry=True)
        configure_logging(LogLevel.INFO, settings)
        configure_logging(LogLevel.INFO, settings)
        handler = logs.LoggingHandler
        otel = [h for h in package_logger.handlers if isinstance(h, handler)]
        assert len(otel) == 1

    @pytest.mark.regression
    def test_opentelemetry_extra_missing(
        self,
        package_logger: logging.Logger,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """With opentelemetry on but the extra missing, a warning names the extra."""
        monkeypatch.setitem(
            sys.modules, "opentelemetry.instrumentation.logging.handler", None
        )
        with caplog.at_level(logging.WARNING, logger="template_polyglot"):
            configure_logging(LogLevel.INFO, Settings(opentelemetry=True))
        assert "[opentelemetry]" in caplog.text
        names = {type(handler).__name__ for handler in package_logger.handlers}
        assert "LoggingHandler" not in names
