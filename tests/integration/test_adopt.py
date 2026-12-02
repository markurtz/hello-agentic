# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
Integration tests: hello-agentic:adopt plans and carries out an adoption.

The fixture builds a small repo in the shape of the repos the standard adopts
(Hatch, loguru, tests under ``tests/python/``, MkDocs, root tool configs, a
compose file and pipeline workflows). Planning must change nothing; applying
must land every change on a new branch and leave a repo copier can update.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from hello_agentic.adopt import (
    CANONICAL_SOURCE,
    apply_adoption,
    infer_answers,
    plan_adoption,
)
from hello_agentic.render import GIT_IDENTITY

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
    ".pre-commit-config.yaml": "repos: []\n",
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
        env={**os.environ, **GIT_IDENTITY},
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


POLYGLOT_FILES = {
    "Cargo.toml": """\
[workspace]
members = ["crates/*"]

[workspace.package]
version = "0.1.0"
""",
    "crates/core/Cargo.toml": """\
[package]
name = "legacy-lib-core"
version.workspace = true

[dev-dependencies]
criterion = "0.8"
proptest = "1"
""",
    "crates/cli/Cargo.toml": """\
[package]
name = "legacy-lib"
version.workspace = true

[dependencies]
clap = "4"
""",
    "crates/cli/src/main.rs": "fn main() {}\n",
    "crates/py/Cargo.toml": """\
[package]
name = "legacy-lib-py"
version.workspace = true

[dependencies]
pyo3 = "0.30"
""",
    "apps/web/package.json": '{"name": "web", "dependencies": {"next": "16.0.0"}}\n',
    ".github/workflows/crates.yml": """\
name: crates
on: push
jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
      - run: cargo publish --workspace
""",
}


class TestInferPolyglot:
    """infer_answers finds the Rust crates and the web app of a Python-root repo."""

    @pytest.mark.sanity
    def test_python_root_with_crates_and_web(self, legacy: Path) -> None:
        """Cargo and pnpm files turn on the polyglot size and their blocks."""
        for relative, text in POLYGLOT_FILES.items():
            path = legacy / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        answers, sources = infer_answers(legacy)
        assert answers["size"] == "polyglot"
        assert answers["primary"] == "python"
        assert answers["blocks"] == [
            "docs",
            "python",
            "oci",
            "rust",
            "cli",
            "python-ext",
            "web",
        ]
        assert answers["web_framework"] == "next"
        assert answers["benchmarks"] is True
        assert answers["fuzzing"] is True
        assert answers["registries"] == ["pypi", "crates", "ghcr"]
        assert answers["project_name"] == "legacy-lib"
        assert "Cargo.toml" in sources["size"]

    @pytest.mark.regression
    def test_cargo_identity_without_pyproject(self, tmp_path: Path) -> None:
        """A Rust-only repo takes its name and author from Cargo.toml."""
        repo = tmp_path / "rusty"
        (repo / "src").mkdir(parents=True)
        (repo / "Cargo.toml").write_text(
            '[package]\nname = "rusty"\ndescription = "A crate"\n'
            'authors = ["Pat Example <pat@example.com>"]\n',
            encoding="utf-8",
        )
        (repo / "src/main.rs").write_text("fn main() {}\n", encoding="utf-8")
        answers, _ = infer_answers(repo)
        assert answers["project_name"] == "rusty"
        assert answers["description"] == "A crate"
        assert answers["author_email"] == "pat@example.com"
        assert answers["primary"] == "rust"
        assert answers["blocks"] == ["rust", "cli"]

    @pytest.mark.regression
    def test_nested_notebooks_detected(self, tmp_path: Path) -> None:
        """Nested marimo apps under notebooks/ subdirs enable the notebooks block."""
        repo = tmp_path / "nb"
        (repo / "src/pkg").mkdir(parents=True)
        (repo / "notebooks/analysis").mkdir(parents=True)
        (repo / "pyproject.toml").write_text(
            '[project]\nname = "nb"\ndependencies = []\n'
            '[dependency-groups]\nnotebooks = ["marimo>=0.25"]\n',
            encoding="utf-8",
        )
        (repo / "src/pkg/__init__.py").write_text('"""pkg."""\n', encoding="utf-8")
        (repo / "notebooks/analysis/explore.py").write_text(
            "import marimo\napp = marimo.App()\n", encoding="utf-8"
        )
        answers, _ = infer_answers(repo)
        assert "notebooks" in answers["blocks"]

    @pytest.mark.regression
    def test_packages_python_polyglot_does_not_force_python_primary(
        self, tmp_path: Path
    ) -> None:
        """A Rust-first repo with packages/python/pyproject.toml keeps primary=rust."""
        repo = tmp_path / "poly"
        (repo / "src").mkdir(parents=True)
        (repo / "packages/python/src/poly_py").mkdir(parents=True)
        (repo / "Cargo.toml").write_text(
            '[package]\nname = "poly"\nversion = "0.1.0"\n',
            encoding="utf-8",
        )
        (repo / "src/lib.rs").write_text("//! poly.\n", encoding="utf-8")
        (repo / "packages/python/pyproject.toml").write_text(
            '[project]\nname = "poly-py"\nrequires-python = ">=3.11"\n'
            '[project.optional-dependencies]\ndev = ["hypothesis"]\n',
            encoding="utf-8",
        )
        (repo / "packages/python/src/poly_py/__init__.py").write_text(
            '"""poly."""\n', encoding="utf-8"
        )
        answers, sources = infer_answers(repo)
        assert answers["size"] == "polyglot"
        assert answers["primary"] == "rust"
        assert "python" in answers["blocks"]
        assert answers["package_name"] == "poly_py"
        assert sources["package_name"] == "packages/python/src/poly_py/__init__.py"
        assert answers["fuzzing"] is True


class TestAdoptRustRoot:
    """A Rust-first repo adopts as a polyglot repo rooted on its crate."""

    @pytest.mark.regression
    def test_rust_root_plan(self, tmp_path: Path) -> None:
        """The root crate stays the library; the binary is reviewed into crates/cli."""
        repo = tmp_path / "rusty"
        (repo / "src").mkdir(parents=True)
        (repo / "Cargo.toml").write_text(
            '[package]\nname = "rusty"\nversion = "0.1.0"\n'
            '[dependencies]\nclap = "4"\npyo3 = "0.30"\n',
            encoding="utf-8",
        )
        (repo / "src/lib.rs").write_text("//! rusty.\n", encoding="utf-8")
        (repo / "src/main.rs").write_text("fn main() {}\n", encoding="utf-8")
        _git(repo.parent, "init", "--quiet", "--initial-branch=main", str(repo))
        _git(repo, "remote", "add", "origin", "git@github.com:someone/rusty.git")
        _git(repo, "add", "--all")
        _git(repo, "commit", "--quiet", "-m", "legacy")
        answers, sources = infer_answers(repo)
        assert answers["primary"] == "rust"
        # The Python binding needs the python primary, so it is left off.
        assert answers["blocks"] == ["rust", "cli"]
        assert "python-ext left off" in sources["blocks"]
        plan = plan_adoption(repo, vcs_ref="HEAD", scratch=tmp_path / "scratch")
        assert plan.render is not None
        assert ("review", "src/main.rs") in {
            (move.action, move.path) for move in plan.moves
        }
        assert (plan.render / "src/lib.rs").is_file()
        assert (plan.render / "crates/cli/Cargo.toml").is_file()
        assert not (plan.render / "crates/core").exists()
        assert "Cargo.toml" in plan.conflicts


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
        # Files the standard keeps at the root are conflicts to review, never removed.
        assert "llms.txt" not in {path for _, path in moved}
        assert ".pre-commit-config.yaml" in plan.conflicts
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
        assert "from loguru import logger" in body
        assert "logger.add()" in body
        assert "logger.success()" in body
        assert not any(path.startswith("scripts/") for path in plan.manual)
        assert yaml.safe_load(plan.answers_yaml())["owner"] == "someone"

    @pytest.mark.regression
    def test_hey_api_openapi_ts_infers_contract(self, tmp_path: Path) -> None:
        """@hey-api/openapi-ts in package.json turns on the contract block."""
        repo = tmp_path / "web-openapi"
        (repo / "apps/web").mkdir(parents=True)
        (repo / "package.json").write_text('{"name": "app"}\n', encoding="utf-8")
        (repo / "apps/web/package.json").write_text(
            '{"dependencies": {"@hey-api/openapi-ts": "^0.60.0"}}\n',
            encoding="utf-8",
        )
        answers, _ = infer_answers(repo)
        assert "contract" in answers["blocks"]

    @pytest.mark.regression
    def test_synced_legacy_paths(self, legacy: Path, tmp_path: Path) -> None:
        """Legacy files aligned with template cleanups appear in plan.moves."""
        for rel, content in {
            ".config/actionlint.yaml": "self-hosted-runner: {}\n",
            ".config/taplo.toml": "column_width = 88\n",
            "docs/DEVELOPING.md": "# Developing\n",
            ".github/workflows/renovate.yml": "name: renovate\n",
            "llms-full.txt": "stale\n",
        }.items():
            path = legacy / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        _git(legacy, "add", ".")
        _git(legacy, "commit", "-q", "-m", "add legacy paths")
        plan = plan_adoption(legacy, vcs_ref="HEAD", scratch=tmp_path / "scratch")
        moved = {(move.action, move.path) for move in plan.moves}
        assert ("replace", ".config/actionlint.yaml") in moved
        assert ("replace", ".config/taplo.toml") in moved
        assert ("move", "docs/DEVELOPING.md") in moved
        assert ("replace", ".github/workflows/renovate.yml") in moved
        assert ("remove", "llms-full.txt") in moved


class TestApplyAdoption:
    """apply_adoption carries the plan out on a new branch."""

    @pytest.mark.sanity
    def test_apply(self, legacy: Path, tmp_path: Path) -> None:
        """Moves, new files and .rej diffs land on adopt branch cleanly."""
        plan = plan_adoption(legacy, vcs_ref="HEAD", scratch=tmp_path / "scratch")
        apply_adoption(plan)
        assert _git(legacy, "branch", "--show-current").strip() == "hello-agentic/adopt"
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
        assert module == FILES["src/legacy_lib/__init__.py"]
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

    @pytest.mark.regression
    def test_symlinks_and_existing_move_target(
        self, legacy: Path, tmp_path: Path
    ) -> None:
        """Dir symlinks unlink, file symlinks stay safe, and existing moves log."""
        shutil.rmtree(legacy / "docs/stylesheets")
        real_css = tmp_path / "outside-dir"
        real_css.mkdir()
        (real_css / "keep.txt").write_text("do not delete", encoding="utf-8")
        (legacy / "docs/stylesheets").symlink_to(real_css)

        (legacy / "DEVELOPING.md").write_text("existing guide\n", encoding="utf-8")
        (legacy / "docs/DEVELOPING.md").write_text("old guide\n", encoding="utf-8")

        outside_file = tmp_path / "outside.md"
        outside_file.write_text("keep outside\n", encoding="utf-8")
        (legacy / "GOVERNANCE.md").symlink_to(outside_file)
        broken_target = tmp_path / "should_not_exist.md"
        (legacy / "MAINTAINERS.md").symlink_to(broken_target)

        _git(legacy, "add", "--all")
        _git(legacy, "commit", "-q", "-m", "symlinks and move conflict")

        plan = plan_adoption(legacy, vcs_ref="HEAD", scratch=tmp_path / "scratch")
        log = apply_adoption(plan)

        assert not (legacy / "docs/stylesheets").is_symlink()
        assert (real_css / "keep.txt").is_file()
        assert any(
            line == "kept docs/DEVELOPING.md: DEVELOPING.md already exists"
            for line in log
        )
        assert (legacy / "docs/DEVELOPING.md").read_text(
            encoding="utf-8"
        ) == "old guide\n"
        assert (legacy / "GOVERNANCE.md.rej").is_file()
        assert outside_file.read_text(encoding="utf-8") == "keep outside\n"
        assert not (legacy / "MAINTAINERS.md").is_symlink()
        assert (legacy / "MAINTAINERS.md").is_file()
        assert not broken_target.exists()
