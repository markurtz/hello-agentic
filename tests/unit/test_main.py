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

    @pytest.mark.sanity
    def test_short_help(self, runner: CliRunner) -> None:
        """-h lists the CLI commands."""
        result = runner.invoke(cli.app, ["-h"])
        assert result.exit_code == 0
        assert "render" in result.output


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


class TestMatrix:
    """Test suite for the matrix command."""

    @pytest.mark.smoke
    def test_lists_cases(self, runner: CliRunner) -> None:
        """Each case prints with its size and summary, then a count."""
        result = runner.invoke(cli.app, ["matrix", "full"])
        assert result.exit_code == 0, result.output
        assert "full-01" in result.output
        assert "108 full cases" in result.output

    @pytest.mark.sanity
    def test_unknown_kind(self, runner: CliRunner) -> None:
        """An unknown kind exits with a usage error."""
        result = runner.invoke(cli.app, ["matrix", "everything"])
        assert result.exit_code == 2


class TestAdopt:
    """Test suite for the adopt command."""

    @pytest.mark.smoke
    def test_dry_run_writes_the_plan(
        self, runner: CliRunner, mocker: MockerFixture, tmp_path: Path
    ) -> None:
        """Without --apply the plan files are written and nothing is applied."""
        plan = mocker.Mock(moves=[], new=["a"], conflicts=[], manual={}, workflows=[])
        plan.answers_yaml.return_value = "owner: x\n"
        plan.checklist.return_value = "# Adopt\n"
        planner = mocker.patch.object(cli, "plan_adoption", return_value=plan)
        applier = mocker.patch.object(cli, "apply_adoption")
        repo = tmp_path / "repo"
        repo.mkdir()
        result = runner.invoke(
            cli.app, ["adopt", str(repo), "--out", str(tmp_path / "out")]
        )
        assert result.exit_code == 0, result.output
        assert (tmp_path / "out/answers.yml").read_text(
            encoding="utf-8"
        ) == "owner: x\n"
        assert (tmp_path / "out/plan.md").is_file()
        planner.assert_called_once()
        applier.assert_not_called()

    @pytest.mark.sanity
    def test_apply_refusal_exits_1(
        self, runner: CliRunner, mocker: MockerFixture, tmp_path: Path
    ) -> None:
        """A refused --apply (dirty repo) exits 1 with the reason."""
        plan = mocker.Mock(moves=[], new=[], conflicts=[], manual={}, workflows=[])
        plan.answers_yaml.return_value = ""
        plan.checklist.return_value = ""
        mocker.patch.object(cli, "plan_adoption", return_value=plan)
        mocker.patch.object(
            cli, "apply_adoption", side_effect=RuntimeError("commit or stash first")
        )
        result = runner.invoke(
            cli.app, ["adopt", str(tmp_path), "--apply", "--out", str(tmp_path / "o")]
        )
        assert result.exit_code == 1
        assert cli.err_console.stderr is True
        assert "commit or stash first" in result.output

    @pytest.mark.sanity
    def test_missing_repo(self, runner: CliRunner, tmp_path: Path) -> None:
        """A path that is not a folder is a usage error."""
        result = runner.invoke(cli.app, ["adopt", str(tmp_path / "nope")])
        assert result.exit_code == 2
