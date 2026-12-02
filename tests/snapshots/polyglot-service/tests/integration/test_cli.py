# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project

"""Integration tests for the CLI (src/hello_agentic_polyglot_service/__main__.py)."""

from __future__ import annotations

import json  # hello-agentic:demo
import logging
from pathlib import Path  # hello-agentic:demo

import httpx2  # hello-agentic:demo
import pytest
from rich.logging import RichHandler
from typer.testing import CliRunner

from hello_agentic_polyglot_service import (
    __version__,
    sources,  # hello-agentic:demo
)
from hello_agentic_polyglot_service.__main__ import app, configure_logging
from hello_agentic_polyglot_service.settings import ENV_PREFIX, LogLevel, Settings

pytestmark = pytest.mark.integration


class TestRoot:
    """Test suite for the CLI's root options."""

    @pytest.mark.smoke
    def test_version(self, cli_runner: CliRunner) -> None:
        """--version prints the package version and exits 0."""
        result = cli_runner.invoke(app, ["--version"])
        assert result.exit_code == 0
        assert __version__ in result.output

    @pytest.mark.regression
    def test_version_is_eager(
        self, cli_runner: CliRunner, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """--version exits cleanly without initializing Settings."""
        monkeypatch.setenv(f"{ENV_PREFIX}LOG_LEVEL", "not-a-level")
        result = cli_runner.invoke(app, ["--version"])
        assert result.exit_code == 0
        assert __version__ in result.output

    @pytest.mark.regression
    def test_version_ignores_force_color(
        self, cli_runner: CliRunner, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """--version emits plain text without ANSI escapes under FORCE_COLOR=1."""
        monkeypatch.setenv("FORCE_COLOR", "1")
        result = cli_runner.invoke(app, ["--version"])
        assert result.exit_code == 0
        assert "\x1b" not in result.output
        assert __version__ in result.output

    @pytest.mark.sanity
    def test_help(self, cli_runner: CliRunner) -> None:
        """--help lists the root options."""
        result = cli_runner.invoke(app, ["--help"])
        assert result.exit_code == 0
        assert "--log-level" in result.output

    @pytest.mark.sanity
    def test_short_help(self, cli_runner: CliRunner) -> None:
        """-h matches --help for root help output."""
        result = cli_runner.invoke(app, ["-h"])
        assert result.exit_code == 0
        assert "--log-level" in result.output


class TestConfigureLogging:
    """Test suite for configure_logging."""

    @pytest.mark.regression
    def test_adds_one_rich_handler(self, package_logger: logging.Logger) -> None:
        """Repeated calls set the level and never stack handlers."""
        configure_logging(LogLevel.DEBUG, Settings())
        configure_logging(LogLevel.INFO)
        rich = [h for h in package_logger.handlers if isinstance(h, RichHandler)]
        assert len(rich) == 1
        assert package_logger.level == logging.INFO


# >>> hello-agentic:demo
@pytest.fixture
def sample(tmp_path: Path) -> Path:
    """A small text file with a known word count."""
    path = tmp_path / "sample.txt"
    path.write_text("the cat and the hat\nthe end\n", encoding="utf-8")
    return path


class TestStats:
    """Test suite for the stats command."""

    @pytest.mark.smoke
    def test_table(self, cli_runner: CliRunner, sample: Path) -> None:
        """The default output is a table with the counts."""
        result = cli_runner.invoke(app, ["stats", str(sample)])
        assert result.exit_code == 0
        assert "words" in result.output
        assert "7" in result.output

    @pytest.mark.sanity
    def test_json(self, cli_runner: CliRunner, sample: Path) -> None:
        """--json prints the Stats model; --top limits the word list."""
        args = ["stats", str(sample), "--json", "--top", "1"]
        result = cli_runner.invoke(app, args)
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["words"] == 7
        assert data["lines"] == 2
        assert data["top_words"] == [["the", 3]]

    @pytest.mark.regression
    def test_json_ignores_force_color(
        self,
        cli_runner: CliRunner,
        sample: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """--json emits plain stdout JSON without ANSI escapes under FORCE_COLOR=1."""
        monkeypatch.setenv("FORCE_COLOR", "1")
        result = cli_runner.invoke(app, ["stats", str(sample), "--json"])
        assert result.exit_code == 0
        assert "\x1b" not in result.output
        assert json.loads(result.output)["words"] == 7

    @pytest.mark.sanity
    def test_stdin(self, cli_runner: CliRunner) -> None:
        """'-' reads text from standard input."""
        result = cli_runner.invoke(
            app, ["stats", "-", "--json"], input="alpha beta alpha\n"
        )
        assert result.exit_code == 0
        assert json.loads(result.output)["top_words"][0] == ["alpha", 2]

    @pytest.mark.sanity
    def test_missing_file(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        """A source that cannot be read exits 1."""
        result = cli_runner.invoke(app, ["stats", str(tmp_path / "missing.txt")])
        assert result.exit_code == 1

    @pytest.mark.regression
    def test_negative_top(self, cli_runner: CliRunner, sample: Path) -> None:
        """--top below 0 is a usage error."""
        result = cli_runner.invoke(app, ["stats", str(sample), "--top", "-1"])
        assert result.exit_code == 2

    @pytest.mark.regression
    def test_url(self, cli_runner: CliRunner, monkeypatch: pytest.MonkeyPatch) -> None:
        """A URL source is fetched; MockTransport stands in for the network."""
        url = "https://example.com/words.txt"
        real_client = httpx2.Client
        transport = httpx2.MockTransport(
            lambda _request: httpx2.Response(200, text="one two two")
        )
        monkeypatch.setattr(
            sources.httpx2,
            "Client",
            lambda **kwargs: real_client(transport=transport, **kwargs),
        )
        result = cli_runner.invoke(app, ["stats", url, "--json"])
        assert result.exit_code == 0
        assert json.loads(result.output)["top_words"][0] == ["two", 2]

    @pytest.mark.regression
    def test_url_follow_redirects(
        self, cli_runner: CliRunner, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Redirects require explicit --follow-redirects."""
        url = "https://example.com/short"
        real_client = httpx2.Client

        def handler(request: httpx2.Request) -> httpx2.Response:
            if str(request.url) == url:
                return httpx2.Response(
                    302, headers={"location": "https://example.com/full.txt"}
                )
            return httpx2.Response(200, text="final word final")

        transport = httpx2.MockTransport(handler)
        monkeypatch.setattr(
            sources.httpx2,
            "Client",
            lambda **kwargs: real_client(transport=transport, **kwargs),
        )
        blocked = cli_runner.invoke(app, ["stats", url, "--json"])
        assert blocked.exit_code == 1
        allowed = cli_runner.invoke(app, ["stats", url, "--follow-redirects", "--json"])
        assert allowed.exit_code == 0
        assert json.loads(allowed.output)["top_words"][0] == ["final", 2]


# <<< hello-agentic:demo
