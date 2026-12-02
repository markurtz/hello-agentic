# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
End-to-end tests: a rendered repo across its template lifecycle.

Each test renders from a git snapshot of the generator tagged ``v0.0.1``, with
copier's post-render tasks on, then drives the repo's own template tasks:
``hello-agentic:strip`` followed by ``hello-agentic:update`` to a new release, and
``hello-agentic:blocks`` adding and removing blocks. These need mise and the
network (copier and the tools install on first use).
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from hello_agentic.render import (
    GIT_IDENTITY,
    git_snapshot,
    render_env,
    render_example,
)

pytestmark = pytest.mark.renders


def _run(repo: Path, *command: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=repo,
        env=render_env(**GIT_IDENTITY),
        capture_output=True,
        text=True,
        check=False,
        timeout=900,
    )


def _ok(repo: Path, *command: str) -> str:
    result = _run(repo, *command)
    assert result.returncode == 0, f"{command}\n{result.stdout}\n{result.stderr}"
    return result.stdout


def _commit(repo: Path, message: str) -> None:
    _ok(repo, "git", "add", "--all")
    _ok(repo, "git", "commit", "--quiet", "--no-verify", "-m", message)


def _no_conflicts(repo: Path) -> None:
    marked = [
        str(path.relative_to(repo))
        for path in repo.rglob("*")
        if path.is_file()
        and not {".git", ".venv"} & set(path.parts)
        and "<<<<<<< " in path.read_text(encoding="utf-8", errors="ignore")
    ]
    assert not marked, marked
    assert not list(repo.rglob("*.rej")), "copier left .rej files"


@pytest.fixture
def generator(tmp_path: Path, mise: str) -> Path:
    """A git snapshot of the generator, tagged v0.0.1."""
    return git_snapshot(tmp_path / "generator", tag="v0.0.1")


def _render(generator: Path, example: str, destination: Path) -> Path:
    """Render with copier's post-render tasks, then commit the result."""
    project = render_example(
        example, destination=destination, source=generator, vcs_ref="v0.0.1"
    )
    _commit(project, "chore: render")
    return project


class TestPostRenderTasks:
    """copier's _tasks leave a repo ready for setup."""

    @pytest.mark.sanity
    def test_copy_runs_the_tasks(
        self, generator: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """git init, gen and uv lock run, so derived files are current."""
        monkeypatch.setenv("HELLO_AGENTIC_OFFLINE", "0")
        project = render_example(
            "python",
            destination=tmp_path / "python",
            source=generator,
            vcs_ref="v0.0.1",
        )
        assert (project / ".git").is_dir()
        assert (project / "uv.lock").is_file()
        assert (project / "AGENTS.md").is_file()
        _ok(project, "git", "add", "--all")
        _ok(project, "mise", "run", "--quiet", "gen", "--check")


class TestStripThenUpdate:
    """The demo stays removed when the next template release lands."""

    @pytest.mark.regression
    def test_strip_survives_update(self, generator: Path, tmp_path: Path) -> None:
        """Strip, then update: no demo, no conflicts, and check passes."""
        project = _render(generator, "python", tmp_path / "python")
        demo = list(project.glob("src/*/stats.py"))
        assert demo, "the python example ships the demo"
        _ok(project, "mise", "run", "--quiet", "hello-agentic:strip")
        _commit(project, "chore: remove the demo")

        support = generator / "template/.github/SUPPORT.md.jinja"
        support.write_text(
            support.read_text(encoding="utf-8") + "\nNew in v0.0.2.\n", encoding="utf-8"
        )
        _commit(generator, "release 0.0.2")
        _ok(generator, "git", "tag", "v0.0.2")

        _ok(project, "mise", "run", "--quiet", "hello-agentic:update")
        _no_conflicts(project)
        assert "New in v0.0.2." in (project / ".github/SUPPORT.md").read_text(
            encoding="utf-8"
        )
        assert not any(path.exists() for path in demo)
        assert not list(project.glob("examples/text-stats"))
        _ok(project, "mise", "run", "--quiet", "setup")
        _ok(project, "mise", "run", "--quiet", "check")


class TestTemplateBlocks:
    """hello-agentic:blocks turns blocks on and off through copier update."""

    @pytest.mark.regression
    def test_add_and_remove(self, generator: Path, tmp_path: Path) -> None:
        """Adding oci and removing docs changes the files and keeps check green."""
        project = _render(generator, "general", tmp_path / "general")
        assert (project / "zensical.toml").is_file()
        listed = _ok(project, "mise", "run", "--quiet", "hello-agentic:blocks")
        assert listed.split() == ["core", "(always", "on)", "docs"]
        result = _ok(
            project,
            "mise",
            "run",
            "--quiet",
            "hello-agentic:blocks",
            "--add",
            "oci",
            "--remove",
            "docs",
        )
        assert "docs -> oci" in result
        _no_conflicts(project)
        assert (project / "Dockerfile").is_file()
        assert not (project / "zensical.toml").exists()
        blocks = (project / ".config/blocks.toml").read_text(encoding="utf-8")
        assert "\n[oci]\n" in blocks
        assert "\n[docs]\n" not in blocks
        _ok(project, "git", "add", "--all")
        _ok(project, "mise", "run", "--quiet", "gen", "--check")
        _ok(project, "mise", "run", "--quiet", "setup")
        _ok(project, "mise", "run", "--quiet", "check")
