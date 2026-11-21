# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""
Integration tests: `copier update` keeps local edits across a release (A4.10).

A copy of the generator's working tree becomes a throwaway git repo tagged
``v0.0.1``. The minimal example renders from that tag, takes the kinds of local
edits real repos make (a README paragraph, a mise task, a tool pin), and is
then updated to ``v0.0.2``, which changes one template file. The update must
apply cleanly: no conflict markers, every local edit kept, the new template
text present and the tool pin left alone (``_skip_if_exists``).

A second test does the same from the generator's latest release tag to the
working tree, for every example: the path real repos take on the next release.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml
from copier import run_update

from template_tools.render import EXAMPLES_DIR, ROOT_DIR, render_example

pytestmark = pytest.mark.integration

EXAMPLES = sorted(path.parent.name for path in EXAMPLES_DIR.glob("*/answers.yml"))

IGNORED = shutil.ignore_patterns(
    ".git", ".venv", ".renders", "site", "__pycache__", ".pytest_cache", "coverage"
)
GIT_ENV = {
    "GIT_AUTHOR_NAME": "update-test",
    "GIT_AUTHOR_EMAIL": "update-test@example.com",
    "GIT_COMMITTER_NAME": "update-test",
    "GIT_COMMITTER_EMAIL": "update-test@example.com",
}


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
        env={**os.environ, **GIT_ENV},
    ).stdout.strip()


def _latest_release() -> str:
    """The generator's newest ``v*`` tag, or an empty string."""
    try:
        return _git(ROOT_DIR, "describe", "--tags", "--abbrev=0", "--match", "v*")
    except subprocess.CalledProcessError:
        return ""


def _commit_all(repo: Path, message: str) -> None:
    _git(repo, "add", "--all")
    _git(repo, "commit", "--quiet", "--no-verify", "-m", message)


@pytest.fixture
def generator(tmp_path: Path) -> Path:
    """A git copy of the generator's working tree, tagged v0.0.1."""
    source = tmp_path / "generator"
    shutil.copytree(ROOT_DIR, source, ignore=IGNORED, symlinks=True)
    _git(source, "init", "--quiet", "--initial-branch=main")
    _commit_all(source, "release 0.0.1")
    _git(source, "tag", "v0.0.1")
    return source


class TestCopierUpdate:
    """A render takes the next template release without conflicts."""

    @pytest.mark.regression
    def test_update_keeps_local_edits(self, generator: Path, tmp_path: Path) -> None:
        """Local edits survive, the template change lands and pins stay put."""
        project = render_example(
            "minimal",
            destination=tmp_path / "project",
            source=generator,
            vcs_ref="v0.0.1",
            skip_tasks=True,
        )
        edits = _local_edits(project)

        support = generator / "template/SUPPORT.md.jinja"
        support.write_text(
            support.read_text(encoding="utf-8") + "\nNew in v0.0.2.\n",
            encoding="utf-8",
        )
        _commit_all(generator, "release 0.0.2")
        _git(generator, "tag", "v0.0.2")

        run_update(
            str(project),
            vcs_ref="v0.0.2",
            defaults=True,
            overwrite=True,
            unsafe=True,
            quiet=True,
            skip_tasks=True,
            conflict="inline",
        )

        _assert_kept(project, edits)
        assert "New in v0.0.2." in (project / "SUPPORT.md").read_text(encoding="utf-8")
        answers = yaml.safe_load(
            (project / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        assert answers["_commit"] == "v0.0.2"

    @pytest.mark.sanity
    @pytest.mark.parametrize("example", EXAMPLES)
    def test_update_from_last_release(self, example: str, tmp_path: Path) -> None:
        """A render of the last release updates to the working tree cleanly."""
        release = _latest_release()
        if not release:
            pytest.skip("the generator has no release tag yet")
        try:
            _git(
                ROOT_DIR, "cat-file", "-e", f"{release}:examples/{example}/answers.yml"
            )
        except subprocess.CalledProcessError:
            pytest.skip(f"examples/{example} is newer than {release}")
        generator = tmp_path / "generator"
        _git(tmp_path, "clone", "--quiet", str(ROOT_DIR), str(generator))
        # Replace the clone's files with the working tree, deletions included.
        _git(generator, "rm", "-r", "--quiet", ".")
        shutil.copytree(
            ROOT_DIR, generator, ignore=IGNORED, symlinks=True, dirs_exist_ok=True
        )
        _git(generator, "add", "--all")
        _git(
            generator, "commit", "--quiet", "--no-verify", "--allow-empty", "-m", "head"
        )
        project = render_example(
            example,
            destination=tmp_path / "project",
            source=generator,
            vcs_ref=release,
            skip_tasks=True,
        )
        edits = _local_edits(project)
        run_update(
            str(project),
            vcs_ref="HEAD",
            defaults=True,
            overwrite=True,
            unsafe=True,
            quiet=True,
            skip_tasks=True,
            conflict="inline",
        )
        _assert_kept(project, edits)


def _local_edits(project: Path) -> dict[str, str]:
    """Commit the render, then make and commit the local edits real repos make."""
    _git(project, "init", "--quiet", "--initial-branch=main")
    _commit_all(project, "chore: render")
    edits = {
        "README.md": "\nA local paragraph.\n",
        "mise.toml": '\n[tasks.local]\ndescription = "A local task"\nrun = "true"\n',
    }
    for relative, addition in edits.items():
        path = project / relative
        path.write_text(path.read_text(encoding="utf-8") + addition, encoding="utf-8")
    pins = project / ".config/mise/conf.d/core.toml"
    pins.write_text(
        pins.read_text(encoding="utf-8").replace(
            'typos = "', 'typos = "0.0.0-local" # was "', 1
        ),
        encoding="utf-8",
    )
    edits[".config/mise/conf.d/core.toml"] = "0.0.0-local"
    _commit_all(project, "chore: local edits")
    return edits


def _assert_kept(project: Path, edits: dict[str, str]) -> None:
    """No conflict markers anywhere, and every local edit is still there."""
    conflicts = [
        str(path.relative_to(project))
        for path in project.rglob("*")
        if path.is_file()
        and ".git" not in path.parts
        and "<<<<<<< " in path.read_text(encoding="utf-8", errors="ignore")
    ]
    assert not conflicts, conflicts
    for relative, text in edits.items():
        assert text.strip() in (project / relative).read_text(encoding="utf-8"), (
            relative
        )
