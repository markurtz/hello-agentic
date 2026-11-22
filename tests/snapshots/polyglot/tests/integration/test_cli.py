# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

"""Integration tests for the CLI (src/template_polyglot/__main__.py)."""

from __future__ import annotations

import json  # template:demo
import logging
from pathlib import Path  # template:demo

import httpx  # template:demo
import pytest
import respx  # template:demo
from rich.logging import RichHandler
from typer.testing import CliRunner

from template_polyglot import __version__
from template_polyglot.__main__ import app, configure_logging
from template_polyglot.settings import LogLevel, Settings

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
        logger = logging.getLogger("template_polyglot")
        before = list(logger.handlers)
        try:
            configure_logging(LogLevel.DEBUG, Settings())
            configure_logging(LogLevel.INFO)
            rich = [h for h in logger.handlers if isinstance(h, RichHandler)]
            assert len(rich) == 1
            assert logger.level == logging.INFO
        finally:
            logger.handlers = before
            logger.setLevel(logging.NOTSET)


# >>> template:demo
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
    @respx.mock
    def test_url(self, cli_runner: CliRunner) -> None:
        """A URL source is fetched; respx stands in for the network."""
        url = "https://example.com/words.txt"
        respx.get(url).mock(return_value=httpx.Response(200, text="one two two"))
        result = cli_runner.invoke(app, ["stats", url, "--json"])
        assert result.exit_code == 0
        assert json.loads(result.output)["top_words"][0] == ["two", 2]


# <<< template:demo
