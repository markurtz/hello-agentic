# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""End-to-end tests: every example render passes its own verbs (A4.10)."""

from __future__ import annotations

import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

pytestmark = pytest.mark.e2e

Runner = Callable[..., subprocess.CompletedProcess[str]]


def _output(result: subprocess.CompletedProcess[str]) -> str:
    return f"{result.stdout}\n{result.stderr}"


class TestCoreVerbs:
    """A fresh render is clean under its own core verbs."""

    @pytest.mark.smoke
    def test_format_check(self, run: Runner) -> None:
        """Rendered files are already formatted."""
        result = run("format", "--check")
        assert result.returncode == 0, _output(result)

    @pytest.mark.smoke
    def test_lint(self, run: Runner) -> None:
        """Rendered files pass every core linter, reuse included."""
        result = run("lint")
        assert result.returncode == 0, _output(result)

    @pytest.mark.sanity
    def test_security(self, run: Runner) -> None:
        """The offline security scans find nothing."""
        result = run("security")
        assert result.returncode == 0, _output(result)

    @pytest.mark.sanity
    def test_links(self, run: Runner) -> None:
        """Every local link in the Markdown files resolves."""
        result = run("core:test-int")
        assert result.returncode == 0, _output(result)

    @pytest.mark.regression
    def test_changed_only_format(self, run: Runner) -> None:
        """CHANGED_ONLY=1 limits the format check without failing."""
        result = run("format", "--check", CHANGED_ONLY="1")
        assert result.returncode == 0, _output(result)

    @pytest.mark.regression
    @pytest.mark.xfail(
        reason="TODO(M5): agents:gen and repo:gen land in M5", strict=True
    )
    def test_check(self, run: Runner) -> None:
        """The local gate passes on a fresh render."""
        result = run("check")
        assert result.returncode == 0, _output(result)


class TestDocsVerbs:
    """The docs site builds strictly and its links resolve."""

    @pytest.mark.sanity
    def test_build_and_links(self, project: Path, run: Runner) -> None:
        """docs:test-int builds the site and checks every local link in it."""
        if not (project / "zensical.toml").is_file():
            pytest.skip("docs block is off for this example")
        result = run("docs:test-int")
        assert result.returncode == 0, _output(result)
        assert (project / "site/llms.txt").is_file()


class TestGitHooks:
    """The hooks installed by setup pass on the first commit."""

    @pytest.mark.sanity
    def test_first_commit(self, project: Path) -> None:
        """The first commit runs every hook and succeeds."""
        result = subprocess.run(
            [
                "git",
                "-c",
                "user.name=e2e",
                "-c",
                "user.email=e2e@example.com",
                "commit",
                "--quiet",
                "--allow-empty",
                "-m",
                "chore: initial render",
            ],
            cwd=project,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, _output(result)
