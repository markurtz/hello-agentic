# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""
Integration tests: template:adopt plans and carries out an adoption.

The fixture builds a small repo in the shape of the repos the standard adopts
(Hatch, loguru, tests under ``tests/python/``, MkDocs, root tool configs, a
compose file and pipeline workflows). Planning must change nothing; applying
must land every change on a new branch and leave a repo copier can update.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
import yaml

from template_tools.adopt import (
    CANONICAL_SOURCE,
    apply_adoption,
    infer_answers,
    plan_adoption,
)
from template_tools.render import GIT_IDENTITY

pytestmark = pytest.mark.integration

FILES = {
    "pyproject.toml": """\
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "legacy-lib"
description = "A library from before the standard"
authors = [{ name = "Pat Example", email = "pat@example.com" }]
requires-python = ">=3.10"
dependencies = ["loguru>=0.7", "pydantic>=2"]

[project.optional-dependencies]
dev = ["pytest", "hypothesis"]

[tool.hatch.envs.lint]
dependencies = ["ruff"]
""",
    "README.md": "# legacy-lib\n\nA library from before the standard.\n",
    "LICENSE": "Apache License\nVersion 2.0\n\nCopyright 2024 Pat Example\n",
    "src/legacy_lib/__init__.py": '''\
"""legacy-lib."""

from loguru import logger

__all__ = ["greet"]


def greet(name: str) -> str:
    """Greet someone."""
    logger.success("greeting {}", name)
    logger.add("legacy.log")
    return f"hi {name}"
''',
    "tests/python/unit/test_greet.py": '''\
"""Tests."""

from legacy_lib import greet


def test_greet() -> None:
    """Greets."""
    assert greet("a") == "hi a"
''',
    "tests/python/conftest.py": '"""Fixtures."""\n',
    "mkdocs.yml": "site_name: legacy-lib\n",
    "docs/index.md": "# legacy-lib\n",
    "docs/stylesheets/extra.css": "body {}\n",
    "Dockerfile": "FROM python:3.10-slim\n",
    "docker-compose.yml": "services:\n  app:\n    build: .\n",
    ".yamllint": "extends: default\n",
    "scripts/check-links.sh": "#!/bin/sh\necho links\n",
    "scripts/run_oci.py": "from loguru import logger\n\nlogger.info('oci')\n",
    "llms.txt": "# legacy-lib\n",
    ".github/workflows/pipeline-release.yml": """\
name: release
on: push
jobs:
  publish:
    runs-on: ubuntu-latest
    environment: release
    steps:
      - uses: pypa/gh-action-pypi-publish@release/v1
      - run: echo ghcr.io/someone/legacy-lib
""",
    ".github/workflows/pipeline-docs.yml": """\
name: docs
on: push
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: peaceiris/actions-gh-pages@v4
""",
}


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
        env={**GIT_IDENTITY, "PATH": "/usr/bin:/bin:/usr/local/bin"},
    ).stdout


@pytest.fixture
def legacy(tmp_path: Path) -> Path:
    """A committed repo in the pre-standard layout, with a GitHub remote."""
    repo = tmp_path / "legacy-lib"
    for relative, text in FILES.items():
        path = repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    _git(repo.parent, "init", "--quiet", "--initial-branch=main", str(repo))
    _git(repo, "remote", "add", "origin", "git@github.com:someone/legacy-lib.git")
    _git(repo, "add", "--all")
    _git(repo, "commit", "--quiet", "-m", "legacy")
    return repo


class TestInferAnswers:
    """infer_answers reads names, owner, blocks and releases from the repo."""

    @pytest.mark.smoke
    def test_answers(self, legacy: Path) -> None:
        """Every answer the repo gives evidence for is inferred."""
        answers, sources = infer_answers(legacy)
        assert answers["project_name"] == "legacy-lib"
        assert answers["package_name"] == "legacy_lib"
        assert (answers["owner"], answers["repo_name"]) == ("someone", "legacy-lib")
        assert answers["author_email"] == "pat@example.com"
        assert answers["year"] == 2024
        assert answers["size"] == "python"
        assert answers["blocks"] == ["docs", "python", "oci"]
        assert answers["registries"] == ["pypi", "ghcr"]
        assert answers["pages"] is True
        assert answers["fuzzing"] is True
        assert "3.10" not in answers["python_versions"]
        assert sources["owner"] == "git remote origin"

    @pytest.mark.regression
    def test_publish_in_a_local_action(self, legacy: Path) -> None:
        """A PyPI publish in .github/actions/ counts; its ghcr.io image is no push."""
        (legacy / ".github/workflows/pipeline-release.yml").write_text(
            "name: release\non: push\njobs:\n  publish:\n    runs-on: ubuntu-latest\n"
            "    steps:\n      - uses: ./.github/actions/publish\n",
            encoding="utf-8",
        )
        action = legacy / ".github/actions/publish/action.yml"
        action.parent.mkdir(parents=True)
        action.write_text(
            "name: publish\nruns:\n  using: composite\n  steps:\n"
            "    - uses: docker://ghcr.io/pypa/gh-action-pypi-publish:v1.14.0\n",
            encoding="utf-8",
        )
        answers, _ = infer_answers(legacy)
        assert answers["registries"] == ["pypi"]


class TestPlanAdoption:
    """plan_adoption works everything out without touching the repo."""

    @pytest.mark.sanity
    def test_plan_changes_nothing(self, legacy: Path, tmp_path: Path) -> None:
        """The plan lists moves, conflicts, loguru and workflows; git stays clean."""
        plan = plan_adoption(legacy, vcs_ref="HEAD", scratch=tmp_path / "scratch")
        assert _git(legacy, "status", "--porcelain") == ""
        moved = {(move.action, move.path) for move in plan.moves}
        assert ("move", "tests/python") in moved
        assert ("replace", "mkdocs.yml") in moved
        assert ("review", "scripts") in moved
        assert "README.md" in plan.conflicts
        assert "zensical.toml" in plan.new
        assert ".copier-answers.yml" in plan.new
        assert any(
            "logger.add()" in item for item in plan.manual["src/legacy_lib/__init__.py"]
        )
        assert plan.workflows == [
            ".github/workflows/pipeline-docs.yml",
            ".github/workflows/pipeline-release.yml",
        ]
        assert any("environment `release`" in entry for entry in plan.publishers)
        body = plan.checklist()
        assert "- [ ] `README.md`" in body
        assert "logger.add() has no stdlib form" in body
        assert not any(path.startswith("scripts/") for path in plan.loguru)
        assert yaml.safe_load(plan.answers_yaml())["owner"] == "someone"


class TestApplyAdoption:
    """apply_adoption carries the plan out on a new branch."""

    @pytest.mark.sanity
    def test_apply(self, legacy: Path, tmp_path: Path) -> None:
        """Moves, codemod, new files and .rej diffs land on template/adopt."""
        plan = plan_adoption(legacy, vcs_ref="HEAD", scratch=tmp_path / "scratch")
        apply_adoption(plan)
        assert _git(legacy, "branch", "--show-current").strip() == "template/adopt"
        assert (legacy / "tests/unit/test_greet.py").is_file()
        assert not (legacy / "tests/python").exists()
        assert not (legacy / "mkdocs.yml").exists()
        assert (legacy / "scripts").is_dir()  # reviewed by a person, never deleted
        assert (legacy / "zensical.toml").is_file()
        assert (legacy / "README.md").read_text(encoding="utf-8") == FILES["README.md"]
        rejected = (legacy / "README.md.rej").read_text(encoding="utf-8")
        assert rejected.startswith("--- a/README.md (repo)")
        assert (legacy / "pyproject.toml.rej").is_file()
        module = (legacy / "src/legacy_lib/__init__.py").read_text(encoding="utf-8")
        assert "logging.getLogger(__name__)" in module
        assert 'logger.info("greeting %s", name)' in module
        answers = yaml.safe_load(
            (legacy / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        assert answers["_commit"]
        assert answers["_src_path"] == CANONICAL_SOURCE
        assert answers["owner"] == "someone"

    @pytest.mark.regression
    def test_off_blocks_keep_their_legacy_files(
        self, legacy: Path, tmp_path: Path
    ) -> None:
        """With oci off, docker-compose.yml is kept for review, not removed."""
        answers, _ = infer_answers(legacy)
        answers["blocks"] = ["docs", "python"]
        answers["registries"] = ["pypi"]  # ghcr needs the oci block
        plan = plan_adoption(
            legacy, vcs_ref="HEAD", answers=answers, scratch=tmp_path / "scratch"
        )
        moves = {move.path: move.action for move in plan.moves}
        assert moves["docker-compose.yml"] == "review"
        assert moves["mkdocs.yml"] == "replace"
        apply_adoption(plan)
        assert (legacy / "docker-compose.yml").is_file()

    @pytest.mark.regression
    def test_refuses_a_dirty_repo(self, legacy: Path, tmp_path: Path) -> None:
        """Uncommitted changes stop the adoption before anything is written."""
        plan = plan_adoption(legacy, vcs_ref="HEAD", scratch=tmp_path / "scratch")
        (legacy / "README.md").write_text("edited\n", encoding="utf-8")
        with pytest.raises(RuntimeError, match="commit or stash"):
            apply_adoption(plan)
        assert _git(legacy, "branch", "--show-current").strip() == "main"
