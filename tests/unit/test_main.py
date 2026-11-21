# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""Unit tests for the template-tools CLI (template_tools/__main__.py)."""

from __future__ import annotations

from pathlib import Path

import pytest
from pytest_mock import MockerFixture
from typer.testing import CliRunner

from template_tools import __main__ as cli
from template_tools.version import __version__

pytestmark = pytest.mark.unit


@pytest.fixture
def runner() -> CliRunner:
    """A Typer test runner."""
    return CliRunner()


class TestMainCallback:
    """Test suite for main_callback."""

    @pytest.mark.smoke
    def test_version(self, runner: CliRunner) -> None:
        """--version prints the version and exits 0."""
        result = runner.invoke(cli.app, ["--version"])
        assert result.exit_code == 0
        assert __version__ in result.output


class TestRender:
    """Test suite for the render command."""

    @pytest.mark.smoke
    def test_passes_options(
        self, runner: CliRunner, mocker: MockerFixture, tmp_path: Path
    ) -> None:
        """Options reach render_example unchanged."""
        render_example = mocker.patch.object(
            cli, "render_example", return_value=tmp_path
        )
        result = runner.invoke(
            cli.app, ["render", "minimal", "--dest", str(tmp_path), "--skip-tasks"]
        )
        assert result.exit_code == 0, result.output
        render_example.assert_called_once_with(
            "minimal", destination=tmp_path, skip_tasks=True
        )
