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
    def test_check(self, run: Runner) -> None:
        """The local gate passes on a fresh render."""
        result = run("check")
        assert result.returncode == 0, _output(result)


class TestDerivedFiles:
    """agents:gen and repo:gen own their files and keep hand-written sections."""

    PROVIDER_FILES = (
        "AGENTS.md",
        "CLAUDE.md",
        "GEMINI.md",
        ".claude/settings.json",
        ".codex/config.toml",
        ".cursor/environment.json",
    )
    REPO_FILES = (
        ".github/CODEOWNERS",
        ".github/dependabot.yml",
        ".github/labeler.yml",
        ".github/filters.yml",
        "SECRETS.md",
    )

    @pytest.mark.smoke
    def test_gen_is_current(self, run: Runner) -> None:
        """A fresh render's derived files match their sources."""
        result = run("gen", "--check")
        assert result.returncode == 0, _output(result)

    @pytest.mark.sanity
    def test_provider_files(self, project: Path) -> None:
        """Every default provider gets its files, and Claude its skills link."""
        for path in self.PROVIDER_FILES:
            assert (project / path).is_file(), path
        skills = project / ".claude/skills"
        assert skills.is_symlink()
        assert (skills / "run-checks/SKILL.md").is_file()

    @pytest.mark.sanity
    def test_repo_files(self, project: Path) -> None:
        """repo:gen writes CODEOWNERS, Dependabot, labels, filters and SECRETS.md."""
        for path in self.REPO_FILES:
            assert (project / path).is_file(), path
        settings = (project / ".github/settings.toml").read_text(encoding="utf-8")
        assert 'name = "block:core"' in settings

    @pytest.mark.regression
    def test_keep_section_survives(self, project: Path, run: Runner) -> None:
        """Notes between agents:keep markers survive a regeneration."""
        agents_md = project / "AGENTS.md"
        original = agents_md.read_text(encoding="utf-8")
        marker = "<!-- agents:keep:notes -->\n"
        agents_md.write_text(
            original.replace(marker, marker + "Keep me.\n"), encoding="utf-8"
        )
        try:
            assert run("agents:gen").returncode == 0
            assert "Keep me." in agents_md.read_text(encoding="utf-8")
        finally:
            agents_md.write_text(original, encoding="utf-8")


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


class TestRepoTasks:
    """repo:apply plans every settings area offline; release tasks check their tags."""

    @pytest.mark.smoke
    def test_apply_dry_run(self, run: Runner) -> None:
        """--dry-run prints the full settings plan without any network call."""
        result = run("repo:apply", "--dry-run", GH_TOKEN="", GH_HOST="invalid.invalid")
        assert result.returncode == 0, _output(result)
        for area in ("general", "security", "actions", "environments", "rulesets"):
            assert f"[{area}]" in result.stdout, area
        assert "PATCH /repos/" in result.stdout
        assert "call(s) planned" in result.stdout

    @pytest.mark.sanity
    def test_release_verify_needs_changelog(self, run: Runner) -> None:
        """A version without a CHANGELOG.md section is refused, as is a bad tag."""
        missing = run("release:verify", "v9.9.9")
        assert missing.returncode != 0
        assert 'no "## [9.9.9]" section' in _output(missing)
        assert run("release:verify", "9.9").returncode != 0


class TestDocsPreviews:
    """PR previews land on and leave the local gh-pages branch."""

    @pytest.mark.regression
    def test_preview_and_prune(self, project: Path, run: Runner) -> None:
        """docs:preview adds pr-<n>/ and docs:prune --pr removes it again."""
        if not (project / ".mise/tasks/docs/preview").is_file():
            pytest.skip("docs block is off for this example")
        env = {
            "GIT_AUTHOR_NAME": "e2e",
            "GIT_AUTHOR_EMAIL": "e2e@example.com",
            "GIT_COMMITTER_NAME": "e2e",
            "GIT_COMMITTER_EMAIL": "e2e@example.com",
        }
        assert run("docs:preview", "7", **env).returncode == 0
        tree = subprocess.run(
            ["git", "ls-tree", "--name-only", "gh-pages"],
            cwd=project,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.split()
        assert "pr-7" in tree
        assert run("docs:prune", "--pr", "7", **env).returncode == 0
        tree = subprocess.run(
            ["git", "ls-tree", "--name-only", "gh-pages"],
            cwd=project,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.split()
        assert "pr-7" not in tree
