# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""Unit tests for example rendering (hello_agentic/render.py)."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
from pytest_mock import MockerFixture

from hello_agentic import render

pytestmark = pytest.mark.unit


class TestExampleAnswers:
    """Test suite for example_answers."""

    @pytest.mark.smoke
    def test_loads_general(self) -> None:
        """The general example's answers load as a mapping."""
        answers = render.example_answers("general")
        assert answers["size"] == "general"
        assert "docs" in answers["blocks"]

    @pytest.mark.sanity
    def test_unknown_lists_known(self) -> None:
        """An unknown example names the examples that exist."""
        with pytest.raises(FileNotFoundError, match=r"known: .*general"):
            render.example_answers("does-not-exist")


class TestRenderExample:
    """Test suite for render_example."""

    @pytest.mark.smoke
    def test_calls_copier(self, tmp_path: Path, mocker: MockerFixture) -> None:
        """copier runs with the example's answers, trust and defaults."""
        run_copy = mocker.patch.object(render, "run_copy")
        output = render.render_example("general", destination=tmp_path / "out")
        assert output == tmp_path / "out"
        kwargs = run_copy.call_args.kwargs
        assert kwargs["data"] == render.example_answers("general")
        assert kwargs["unsafe"] is True
        assert kwargs["defaults"] is True

    @pytest.mark.regression
    def test_clears_stale_output(self, tmp_path: Path, mocker: MockerFixture) -> None:
        """A previous render is removed before rendering again."""
        mocker.patch.object(render, "run_copy")
        stale = tmp_path / "out" / "stale.txt"
        stale.parent.mkdir()
        stale.write_text("old", encoding="utf-8")
        render.render_example("general", destination=tmp_path / "out")
        assert not stale.exists()

    @pytest.mark.sanity
    def test_overrides_and_exact_mode(
        self, tmp_path: Path, mocker: MockerFixture
    ) -> None:
        """overrides merge over example answers unless exact=True replaces them."""
        run_copy = mocker.patch.object(render, "run_copy")
        render.render_example(
            "general", destination=tmp_path / "merged", overrides={"owner": "custom"}
        )
        merged_data = run_copy.call_args.kwargs["data"]
        assert merged_data["owner"] == "custom"
        assert merged_data["size"] == "general"

        render.render_example(
            "general",
            destination=tmp_path / "exact",
            overrides={"owner": "only"},
            exact=True,
        )
        assert run_copy.call_args.kwargs["data"] == {"owner": "only"}

    @pytest.mark.sanity
    def test_skip_tasks_fills_readme_and_community(
        self, tmp_path: Path, mocker: MockerFixture
    ) -> None:
        """skip_tasks=True invokes fill_readme and fill_community on the render."""
        mocker.patch.object(render, "run_copy")
        fill_readme = mocker.patch.object(render, "fill_readme")
        fill_community = mocker.patch.object(render, "fill_community")
        output = render.render_example(
            "general", destination=tmp_path / "out", skip_tasks=True
        )
        fill_readme.assert_called_once_with(output)
        fill_community.assert_called_once_with(output)


class TestRenderEnv:
    """render_env keeps the generator's own virtual environment out of a render."""

    @pytest.mark.regression
    def test_drops_the_generator_venv(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """VIRTUAL_ENV and its bin folder are gone; the offline switches are set."""
        venv = tmp_path / ".venv"
        monkeypatch.setenv("VIRTUAL_ENV", str(venv))
        monkeypatch.setenv("PATH", os.pathsep.join([str(venv / "bin"), "/usr/bin"]))
        env = render.render_env(EXTRA="1")
        assert "VIRTUAL_ENV" not in env
        assert env["PATH"] == "/usr/bin"
        assert env["EXTRA"] == "1"
        assert env["SECURITY_OFFLINE"] == "1"

    @pytest.mark.regression
    def test_drops_symlinked_venv_from_path(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """PATH entries into a symlinked VIRTUAL_ENV are stripped via resolve()."""
        real_venv = tmp_path / "real_venv"
        (real_venv / "bin").mkdir(parents=True)
        link_venv = tmp_path / "link_venv"
        link_venv.symlink_to(real_venv)
        monkeypatch.setenv("VIRTUAL_ENV", str(link_venv))
        monkeypatch.setenv(
            "PATH", os.pathsep.join([str(real_venv / "bin"), "/usr/bin"])
        )
        env = render.render_env()
        assert env["PATH"] == "/usr/bin"


class TestSnapshotIgnored:
    """Test suite for SNAPSHOT_IGNORED."""

    @pytest.mark.regression
    def test_excludes_build_dirs_and_tests_snapshots(self, tmp_path: Path) -> None:
        """Copytree skips node_modules, target, and tests/snapshots only."""
        src = tmp_path / "src"
        for rel in (
            "README.md",
            "node_modules/pkg/index.js",
            "nested/target/debug/bin",
            "tests/unit/test_keep.py",
            "tests/snapshots/minimal/README.md",
            "docs/snapshots/keep.md",
        ):
            path = src / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("ok\n", encoding="utf-8")

        dst = tmp_path / "dst"
        shutil.copytree(src, dst, ignore=render.SNAPSHOT_IGNORED, symlinks=True)

        assert (dst / "README.md").is_file()
        assert (dst / "tests/unit/test_keep.py").is_file()
        assert (dst / "docs/snapshots/keep.md").is_file()
        assert not (dst / "node_modules").exists()
        assert not (dst / "nested/target").exists()
        assert not (dst / "tests/snapshots").exists()


class TestFillModules:
    """Test suite for readme_module, fill_readme and community helpers."""

    @pytest.mark.sanity
    def test_missing_modules_return_none_and_noop(self, tmp_path: Path) -> None:
        """Renders without _readme.py or _community.py return None and no-op."""
        assert render.readme_module(tmp_path) is None
        assert render.community_module(tmp_path) is None
        render.fill_readme(tmp_path)
        render.fill_community(tmp_path)

    @pytest.mark.sanity
    def test_loads_and_fills_readme_and_community_without_bytecode(
        self, tmp_path: Path
    ) -> None:
        """Loaded _readme.py and _community.py update files and write no __pycache__."""
        repo_dir = tmp_path / ".config/mise/tasks/repo"
        repo_dir.mkdir(parents=True)
        (tmp_path / "README.md").write_text("before\n", encoding="utf-8")
        (tmp_path / ".github").mkdir()
        (repo_dir / "_readme.py").write_text(
            "def load(_root):\n"
            "    return {}\n\n"
            "def render(_src, _root):\n"
            '    return {"r": "after"}\n\n'
            "def splice(text, regions):\n"
            '    return text + regions["r"] + "\\n"\n',
            encoding="utf-8",
        )
        (repo_dir / "_community.py").write_text(
            "import _readme\n\n"
            "def files(_root):\n"
            "    assert isinstance(_readme.load(_root), dict)\n"
            '    return {".github/SECURITY.md": "sec\\n"}\n',
            encoding="utf-8",
        )
        render.fill_readme(tmp_path)
        render.fill_community(tmp_path)
        assert (tmp_path / "README.md").read_text(encoding="utf-8") == "before\nafter\n"
        assert (tmp_path / ".github/SECURITY.md").read_text(encoding="utf-8") == "sec\n"
        assert not (repo_dir / "__pycache__").exists()


class TestGitSnapshotAndBootstrap:
    """Test suite for git_snapshot and bootstrap_render."""

    @pytest.mark.sanity
    def test_git_snapshot_initializes_and_tags_excluding_ignored(
        self, tmp_path: Path
    ) -> None:
        """git_snapshot commits source files, skips ignored dirs, and creates tag."""
        src = tmp_path / "src"
        src.mkdir()
        (src / "README.md").write_text("# hi\n", encoding="utf-8")
        (src / "node_modules/pkg").mkdir(parents=True)
        (src / "node_modules/pkg/a.js").write_text("x\n", encoding="utf-8")
        dst = render.git_snapshot(tmp_path / "snap", source=src, tag="v0.1.0")
        assert (dst / ".git").is_dir()
        assert not (dst / "node_modules").exists()
        tags = subprocess.run(
            ["git", "-C", str(dst), "tag"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.split()
        assert tags == ["v0.1.0"]

    @pytest.mark.sanity
    def test_bootstrap_render_runs_expected_commands(
        self, tmp_path: Path, mocker: MockerFixture
    ) -> None:
        """bootstrap_render runs git/mise/uv/cargo lock sequence using render_env."""
        folder = tmp_path / "proj"
        folder.mkdir()
        (folder / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
        desktop = folder / "apps/desktop/src-tauri/Cargo.toml"
        desktop.parent.mkdir(parents=True)
        desktop.write_text("[package]\n", encoding="utf-8")
        run = mocker.patch.object(render.subprocess, "run")
        fake_env: dict[str, Any] = {"PATH": "/usr/bin", "SECURITY_OFFLINE": "1"}
        mocker.patch.object(render, "render_env", return_value=fake_env)
        render.bootstrap_render(folder, mise="custom-mise")
        commands = [call.args[0] for call in run.call_args_list]
        assert commands[0][:2] == ["git", "-c"]
        assert ["custom-mise", "trust", "--quiet", "."] in commands
        assert ["custom-mise", "exec", "--", "uv", "lock", "--quiet"] in commands
        assert ["custom-mise", "run", "--quiet", "setup"] in commands
        assert any("generate-lockfile" in cmd for cmd in commands)
        assert commands[-2] == ["custom-mise", "run", "--quiet", "repo:gen"]
        assert commands[-1][-2:] == ["add", "--all"]
        assert all(call.kwargs["env"] == fake_env for call in run.call_args_list)
