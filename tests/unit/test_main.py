# Copyright 2026 markurtz
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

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
