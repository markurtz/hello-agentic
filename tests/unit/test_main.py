# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""Unit tests for the hello-agentic CLI (hello_agentic/__main__.py)."""

from __future__ import annotations

from pathlib import Path

import pytest
from pytest_mock import MockerFixture
from typer.testing import CliRunner

from hello_agentic import __main__ as cli
from hello_agentic.version import __version__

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

    @pytest.mark.regression
    def test_unknown_example_exits_2(self, runner: CliRunner) -> None:
        """An unknown example name returns a clean usage error, no traceback."""
        result = runner.invoke(cli.app, ["render", "does-not-exist"])
        assert result.exit_code == 2
        assert "unknown example" in result.output


class TestMatrix:
    """Test suite for the matrix command."""

    @pytest.mark.smoke
    def test_lists_cases(self, runner: CliRunner) -> None:
        """Each case prints with its size and summary, then a count."""
        result = runner.invoke(cli.app, ["matrix", "full"])
        assert result.exit_code == 0, result.output
        assert "full-01" in result.output
        assert "132 full cases" in result.output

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
        repo = tmp_path / "repo"
        repo.mkdir()
        plan = mocker.Mock(
            repo=repo, moves=[], new=["a"], conflicts=[], manual={}, workflows=[]
        )
        plan.answers_yaml.return_value = "owner: x\n"
        plan.checklist.return_value = "# Adopt\n"
        planner = mocker.patch.object(cli, "plan_adoption", return_value=plan)
        applier = mocker.patch.object(cli, "apply_adoption")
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
        plan = mocker.Mock(
            repo=tmp_path, moves=[], new=[], conflicts=[], manual={}, workflows=[]
        )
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

    @pytest.mark.regression
    def test_dot_repo_prints_resolved_name_and_escapes_markup(
        self,
        runner: CliRunner,
        mocker: MockerFixture,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """adopt . prints the resolved folder name and escapes [id] Rich markup."""
        repo = tmp_path / "my[repo]"
        repo.mkdir()
        monkeypatch.chdir(repo)
        plan = mocker.Mock(
            repo=repo,
            moves=[],
            new=["src/app/[id]/page.tsx"],
            conflicts=[],
            manual={},
            workflows=[],
        )
        plan.answers_yaml.return_value = "owner: x\n"
        plan.checklist.return_value = "# Adopt\n"
        mocker.patch.object(cli, "plan_adoption", return_value=plan)
        mocker.patch.object(
            cli, "apply_adoption", return_value=["wrote src/app/[id]/page.tsx"]
        )
        result = runner.invoke(
            cli.app, ["adopt", ".", "--apply", "--out", str(tmp_path / "out")]
        )
        assert result.exit_code == 0, result.output
        assert "my[repo]:" in result.output
        assert "wrote src/app/[id]/page.tsx" in result.output

    @pytest.mark.regression
    @pytest.mark.parametrize(
        "answers_content",
        [None, "not: [valid: yaml", "- list\n"],
    )
    def test_invalid_answers_file_exits_2(
        self, runner: CliRunner, tmp_path: Path, answers_content: str | None
    ) -> None:
        """Missing, malformed, or non-mapping --answers files exit 2 cleanly."""
        repo = tmp_path / "repo"
        repo.mkdir()
        answers = tmp_path / "answers.yml"
        if answers_content is not None:
            answers.write_text(answers_content, encoding="utf-8")
        result = runner.invoke(cli.app, ["adopt", str(repo), "--answers", str(answers)])
        assert result.exit_code == 2


class TestDefaults:
    """Test suite for the defaults command."""

    @pytest.mark.smoke
    def test_passes_dest_option(
        self, runner: CliRunner, mocker: MockerFixture, tmp_path: Path
    ) -> None:
        """defaults passes --dest to render_defaults and reports the destination."""
        render_defaults = mocker.patch.object(
            cli, "render_defaults", return_value=tmp_path / "out"
        )
        result = runner.invoke(cli.app, ["defaults", "--dest", str(tmp_path / "out")])
        assert result.exit_code == 0, result.output
        render_defaults.assert_called_once_with(tmp_path / "out")
        assert "rendered the .github defaults" in result.output

    @pytest.mark.sanity
    def test_default_dest_when_omitted(
        self, runner: CliRunner, mocker: MockerFixture, tmp_path: Path
    ) -> None:
        """Omitting --dest passes None so render_defaults picks its default."""
        render_defaults = mocker.patch.object(
            cli, "render_defaults", return_value=tmp_path
        )
        result = runner.invoke(cli.app, ["defaults"])
        assert result.exit_code == 0, result.output
        render_defaults.assert_called_once_with(None)


class TestSelf:
    """Test suite for the self command."""

    @pytest.mark.smoke
    def test_current_exits_zero(self, runner: CliRunner, mocker: MockerFixture) -> None:
        """Clean self-host check reports current and exits 0."""
        mocker.patch.object(cli, "self_host", return_value=[])
        result = runner.invoke(cli.app, ["self", "--check"])
        assert result.exit_code == 0, result.output
        assert "self-hosted files are current" in result.output

    @pytest.mark.sanity
    def test_check_drift_exits_one(
        self, runner: CliRunner, mocker: MockerFixture
    ) -> None:
        """Drifted files under --check print each line and exit 1."""
        mocker.patch.object(
            cli, "self_host", return_value=["README.md differs from the render"]
        )
        result = runner.invoke(cli.app, ["self", "--check"])
        assert result.exit_code == 1
        assert "README.md differs from the render" in result.output
        assert "mise run self" in result.output

    @pytest.mark.sanity
    def test_write_mode_updates_without_failing(
        self, runner: CliRunner, mocker: MockerFixture
    ) -> None:
        """Without --check, written files print and exit 0."""
        mocker.patch.object(cli, "self_host", return_value=["wrote a.md"])
        result = runner.invoke(cli.app, ["self"])
        assert result.exit_code == 0, result.output
        assert "wrote a.md" in result.output


class TestSnapshots:
    """Test suite for the snapshots command."""

    @pytest.mark.smoke
    def test_refreshes_named_examples(
        self, runner: CliRunner, mocker: MockerFixture, tmp_path: Path
    ) -> None:
        """Named examples update via update_snapshot."""
        updater = mocker.patch.object(
            cli, "update_snapshot", return_value=tmp_path / "general"
        )
        result = runner.invoke(cli.app, ["snapshots", "general"])
        assert result.exit_code == 0, result.output
        updater.assert_called_once_with("general")
        assert "updated snapshot general" in result.output

    @pytest.mark.sanity
    def test_refreshes_all_examples_when_omitted(
        self, runner: CliRunner, mocker: MockerFixture, tmp_path: Path
    ) -> None:
        """Omitting arguments refreshes every example under EXAMPLES_DIR."""
        updater = mocker.patch.object(cli, "update_snapshot", return_value=tmp_path)
        expected = sorted(p.parent.name for p in cli.EXAMPLES_DIR.glob("*/answers.yml"))
        result = runner.invoke(cli.app, ["snapshots"])
        assert result.exit_code == 0, result.output
        assert [call.args[0] for call in updater.call_args_list] == expected

    @pytest.mark.regression
    def test_unknown_example_exits_2(
        self, runner: CliRunner, mocker: MockerFixture
    ) -> None:
        """An unknown example raises a clean usage error."""
        mocker.patch.object(
            cli, "update_snapshot", side_effect=FileNotFoundError("unknown example")
        )
        result = runner.invoke(cli.app, ["snapshots", "nope"])
        assert result.exit_code == 2
