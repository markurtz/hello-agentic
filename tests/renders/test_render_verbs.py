# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""End-to-end tests: every example render passes its own verbs (A4.10)."""

from __future__ import annotations

import secrets
import shutil
import string
import subprocess
import sys
import tarfile
import tomllib
from collections.abc import Callable
from pathlib import Path

import pytest

from hello_agentic.render import (
    ROOT_DIR,
    SNAPSHOT_IGNORED,
    render_env,
    render_example,
)

pytestmark = pytest.mark.renders

_SCRATCH_PRUNE = (
    ".git",
    ".venv",
    ".renders",
    "site",
    "__pycache__",
    ".pytest_cache",
    "coverage",
    "dist",
)
_PRUNE_ANYWHERE = frozenset({"__pycache__", ".pytest_cache", "target"})


def _scratch_ignore(
    root: Path, *, keep_node_modules: bool
) -> Callable[[str, list[str]], set[str]]:
    """Prune _SCRATCH_PRUNE at the top level only, like the reflink copy does.

    A name such as ``dist`` deeper down is package content (typedoc's
    ``node_modules/.pnpm/.../typedoc/dist``), not build output to drop.
    """
    anywhere = (
        _PRUNE_ANYWHERE if keep_node_modules else _PRUNE_ANYWHERE | {"node_modules"}
    )

    def ignore(directory: str, names: list[str]) -> set[str]:
        dropped = {name for name in names if name in anywhere}
        if Path(directory) == root:
            dropped |= {name for name in names if name in _SCRATCH_PRUNE}
        return dropped

    return ignore


Runner = Callable[..., subprocess.CompletedProcess[str]]


def _output(result: subprocess.CompletedProcess[str]) -> str:
    return f"{result.stdout}\n{result.stderr}"


def _block_dir(project: Path, block: str) -> Path | None:
    """Return a block's directory from ``.config/blocks.toml``, or None if disabled."""
    blocks = tomllib.loads(
        (project / ".config/blocks.toml").read_text(encoding="utf-8")
    )
    entry = blocks.get(block)
    if not isinstance(entry, dict):
        return None
    return project / str(entry["folder"])


def _scratch_copy(
    project: Path,
    tmp_path: Path,
    mise: str,
    *,
    keep_node_modules: bool = False,
) -> tuple[Path, Runner]:
    """Copy a render into a fresh git repo, for tests that change it."""
    repo = tmp_path / project.name
    copied = False
    try:
        if sys.platform == "darwin":
            subprocess.run(
                ["cp", "-cR", str(project), str(repo)], check=True, timeout=60
            )
            copied = True
        elif sys.platform.startswith("linux"):
            subprocess.run(
                ["cp", "-a", "--reflink=always", str(project), str(repo)],
                check=True,
                timeout=60,
            )
            copied = True
    except (OSError, subprocess.CalledProcessError):
        shutil.rmtree(repo, ignore_errors=True)
    if copied:
        for name in _SCRATCH_PRUNE:
            shutil.rmtree(repo / name, ignore_errors=True)
    else:
        ignore = _scratch_ignore(project, keep_node_modules=keep_node_modules)
        shutil.copytree(project, repo, symlinks=True, ignore=ignore)
    env = render_env()
    subprocess.run(
        ["git", "init", "-q", "-b", "main"], cwd=repo, env=env, check=True, timeout=60
    )
    subprocess.run(["git", "add", "-A"], cwd=repo, env=env, check=True, timeout=60)
    subprocess.run(
        [mise, "trust", "--quiet", "."], cwd=repo, env=env, check=True, timeout=60
    )

    def run(*args: str, **overrides: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [mise, "run", "--quiet", *args],
            cwd=repo,
            env=render_env(**overrides),
            capture_output=True,
            text=True,
            check=False,
            timeout=900,
        )

    return repo, run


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

    @pytest.mark.regression
    def test_lint_rejects_template_comments(
        self, project: Path, tmp_path: Path, mise: str
    ) -> None:
        """core:lint fails when an unstripped TEMPLATE:* marker stays under docs/."""
        if project.name != "general":
            pytest.skip("one docs example is enough")
        repo, run = _scratch_copy(project, tmp_path, mise)
        page = repo / "docs/index.md"
        original = page.read_text(encoding="utf-8")
        marker = "<!-- " + "TEMPLATE: strip before committing -->\n"
        page.write_text(original + "\n" + marker, encoding="utf-8")
        bad = run("core:lint")
        assert bad.returncode != 0, _output(bad)
        assert "unstripped TEMPLATE comment" in _output(bad)
        page.write_text(original, encoding="utf-8")
        draft = repo / "docs/concepts/architecture/draft.md"
        draft.parent.mkdir(parents=True, exist_ok=True)
        header = "\n".join(
            (
                "<!--",
                "-".join(("SPDX", "License", "Identifier")) + ": Apache-2.0",
                "-".join(("SPDX", "FileCopyrightText")) + ": Copyright e2e",
                "-->",
            )
        )
        draft.write_text(f"{header}\n\n# Draft\n\n{marker}", encoding="utf-8")
        untracked_bad = run("core:lint")
        assert untracked_bad.returncode != 0, _output(untracked_bad)
        assert "unstripped TEMPLATE comment" in _output(untracked_bad)
        draft.unlink()
        clean = run("core:lint")
        assert clean.returncode == 0, _output(clean)

    @pytest.mark.regression
    def test_lint_rejects_stale_mise_lock(
        self, project: Path, tmp_path: Path, mise: str
    ) -> None:
        """core:lint fails when .config/mise/mise.lock is out of date."""
        if project.name != "python":
            pytest.skip("one example is enough")
        repo, run = _scratch_copy(project, tmp_path, mise)
        subprocess.run(
            [
                "git",
                "-c",
                "user.name=test",
                "-c",
                "user.email=test@example.com",
                "commit",
                "-q",
                "-m",
                "init",
            ],
            cwd=repo,
            env=render_env(),
            check=True,
            timeout=60,
        )
        lockfile = repo / ".config/mise/mise.lock"
        original = lockfile.read_text(encoding="utf-8") if lockfile.is_file() else None
        lockfile.write_text("lockfile_version = 4\n", encoding="utf-8")
        bad = run("core:lint", CHANGED_ONLY="1")
        assert bad.returncode != 0, _output(bad)
        assert "mise lockfile" in _output(bad)
        if original is None:
            lockfile.unlink()
        else:
            lockfile.write_text(original, encoding="utf-8")
        clean = run("core:lint", CHANGED_ONLY="1")
        assert clean.returncode == 0, _output(clean)


class TestDerivedFiles:
    """agents:gen and repo:gen own their files and keep hand-written sections."""

    PROVIDER_FILES = (
        "AGENTS.md",
        ".claude/settings.json",
        ".gemini/settings.json",
        ".agents/hooks.json",
        ".codex/config.toml",
        ".cursor/environment.json",
    )
    REPO_FILES = (
        ".github/CODEOWNERS",
        ".github/renovate.json5",
        ".github/labeler.yml",
        ".github/filters.yml",
        ".github/SECRETS.md",
    )

    @pytest.mark.smoke
    def test_gen_is_current(self, run: Runner) -> None:
        """A fresh render's derived files match their sources."""
        result = run("gen", "--check")
        assert result.returncode == 0, _output(result)

    @pytest.mark.sanity
    def test_package_graph(self, project: Path) -> None:
        """AGENTS.md and the docs draw the package graph once a block uses another."""
        blocks = tomllib.loads(
            (project / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        edges = [
            f"{name.replace('-', '_')} --> {used.replace('-', '_')}"
            for name, info in blocks.items()
            for used in info["uses"]
        ]
        agents_md = (project / "AGENTS.md").read_text(encoding="utf-8")
        assert ("```mermaid" in agents_md) is bool(edges)
        for edge in edges:
            assert edge in agents_md
        page = project / "docs/project/agents/index.md"
        assert page.is_file() == ("docs" in blocks)
        assert not (project / "docs/reference/packages.md").exists()

    @pytest.mark.regression
    def test_fresh_clone_is_current(
        self, project: Path, tmp_path: Path, mise: str
    ) -> None:
        """No derived file is gitignored: a clean clone passes gen --check."""
        repo, _ = _scratch_copy(project, tmp_path, mise)
        env = render_env()
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com"]
        subprocess.run(
            [*git, "commit", "-qm", "init", "--no-verify"],
            cwd=repo,
            env=env,
            check=True,
            timeout=60,
        )
        clone = tmp_path / "clone"
        subprocess.run(
            ["git", "clone", "-q", str(repo), str(clone)],
            env=env,
            check=True,
            timeout=60,
        )
        subprocess.run(
            [mise, "trust", "--quiet", "."],
            cwd=clone,
            env=env,
            check=True,
            timeout=60,
        )
        result = subprocess.run(
            [mise, "run", "--quiet", "gen", "--check"],
            cwd=clone,
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=900,
        )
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
        """repo:gen writes CODEOWNERS, Dependabot, labels, filters and SECRETS."""
        for path in self.REPO_FILES:
            assert (project / path).is_file(), path
        settings = (project / ".github/settings.toml").read_text(encoding="utf-8")
        assert 'name = "block:core"' in settings

    @pytest.mark.regression
    def test_keep_section_survives(
        self, project: Path, tmp_path: Path, mise: str
    ) -> None:
        """Notes between agents:keep markers survive a regeneration."""
        repo, run = _scratch_copy(project, tmp_path, mise)
        agents_md = repo / "AGENTS.md"
        marker = "<!-- agents:keep:notes -->\n"
        agents_md.write_text(
            agents_md.read_text(encoding="utf-8").replace(
                marker, marker + "Keep me.\n"
            ),
            encoding="utf-8",
        )
        assert run("agents:gen").returncode == 0
        assert "Keep me." in agents_md.read_text(encoding="utf-8")


class TestDocsVerbs:
    """The docs site builds strictly and its links resolve."""

    @pytest.mark.sanity
    def test_build_and_links(self, project: Path, tmp_path: Path, mise: str) -> None:
        """docs:test-e2e builds the site and checks its local links and anchors."""
        if not (project / "zensical.toml").is_file():
            pytest.skip("docs block is off for this example")
        repo, run = _scratch_copy(project, tmp_path, mise, keep_node_modules=True)
        result = run("docs:test-e2e")
        assert result.returncode == 0, _output(result)
        assert (repo / "site/llms.txt").is_file()
        assert not (repo / "site/llms-full.txt").exists()
        assert not (repo / "llms.txt").exists()
        assert not (repo / "llms-full.txt").exists()
        # Home, Concepts, and Project all get Markdown copies alongside 7 tabs.
        assert (repo / "site/index.md").is_file()
        assert (repo / "site/concepts/index.md").is_file()
        assert (repo / "site/concepts/index.html").is_file()
        assert (repo / "site/project/index.md").is_file()
        assert (repo / "site/project/index.html").is_file()
        assert (repo / "site/project/agents/index.html").is_file()
        assert "## Reading These Docs with AI" in (
            repo / "docs/project/agents/index.md"
        ).read_text(encoding="utf-8")
        for agent_doc in ("index.md", "cloud.md", "scheduled.md"):
            text = (repo / "docs/project/agents" / agent_doc).read_text(
                encoding="utf-8"
            )
            assert text.startswith("---\n"), agent_doc
            head = text.split("\n---\n", 1)[0]
            assert "\ntitle:" in head, agent_doc
            assert "\ndescription:" in head, agent_doc
        assert not (repo / "site/community").exists()
        assert not (repo / "site/use-with-ai").exists()
        if (repo / "apps/api").is_dir():
            assert (repo / "site/guides/deploy/index.html").is_file()
            assert (repo / "site/reference/packages/index.html").is_file()
        if _block_dir(repo, "python") is not None:
            assert any((repo / "site/reference/python").rglob("index.html"))
        prose = run("docs:lint")
        assert prose.returncode == 0, _output(prose)

    @pytest.mark.regression
    def test_opt_ins_build_and_links(
        self, project: Path, tmp_path: Path, mise: str
    ) -> None:
        """Blog, roadmap, adopters and errors pages build cleanly with valid links."""
        if project.name != "general":
            pytest.skip("one docs example is enough")
        repo = tmp_path / "opt-ins"
        render_example(
            "general",
            destination=repo,
            skip_tasks=True,
            overrides={
                "docs_blog": True,
                "roadmap": True,
                "docs_errors_page": True,
            },
        )
        env = render_env()
        for command in (
            ["git", "init", "-q", "-b", "main"],
            [mise, "trust", "--quiet", "."],
            [mise, "run", "--quiet", "gen"],
        ):
            subprocess.run(command, cwd=repo, env=env, check=True, timeout=120)
        result = subprocess.run(
            [mise, "run", "--quiet", "docs:test-e2e"],
            cwd=repo,
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=900,
        )
        assert result.returncode == 0, _output(result)
        for page in (
            "site/blog/index.html",
            "site/project/roadmap/index.html",
            "site/project/adopters/index.html",
            "site/reference/errors/index.html",
        ):
            assert (repo / page).is_file(), page

    @pytest.mark.regression
    def test_llms_txt_optional_includes_nested_concepts(
        self, project: Path, tmp_path: Path, mise: str
    ) -> None:
        """Nested concepts/*/*.md get Markdown sidecars and list under Optional."""
        if project.name != "general":
            pytest.skip("one docs example is enough")
        repo, run = _scratch_copy(project, tmp_path, mise)
        nested = repo / "docs/concepts/architecture/sample-deep-dive.md"
        nested.parent.mkdir(parents=True, exist_ok=True)
        header = "\n".join(
            (
                "<!--",
                "-".join(("SPDX", "License", "Identifier")) + ": Apache-2.0",
                "-".join(("SPDX", "FileCopyrightText")) + ": Copyright e2e",
                "-->",
            )
        )
        nested.write_text(
            f"{header}\n\n"
            "# Sample Deep Dive\n\n"
            "NESTEDCONCEPTSENTINEL42\n\n"
            "> [!NOTE]\n"
            "> Nested GFM alert body.\n",
            encoding="utf-8",
        )
        result = run("docs:test-e2e")
        assert result.returncode == 0, _output(result)
        html = (
            repo / "site/concepts/architecture/sample-deep-dive/index.html"
        ).read_text(encoding="utf-8")
        assert 'class="admonition note"' in html
        assert "Nested GFM alert body." in html
        assert 'rel="alternate" type="text/markdown"' in html
        assert not (repo / "site/llms-full.txt").exists()
        assert (repo / "site/concepts/architecture/sample-deep-dive/index.md").is_file()
        llms_txt = (repo / "site/llms.txt").read_text(encoding="utf-8")
        assert "concepts/index.md" in llms_txt
        before_opt, sep, after_opt = llms_txt.partition("## Optional")
        assert sep == "## Optional"
        assert "sample-deep-dive" not in before_opt
        assert "sample-deep-dive" in after_opt
        assert llms_txt.count("concepts/index.md") == 1

    @pytest.mark.regression
    def test_build_without_pages(
        self, project: Path, tmp_path: Path, mise: str
    ) -> None:
        """With pages off (no site_url), strict docs:build passes, sans llms.txt."""
        if project.name != "general":
            pytest.skip("one docs example is enough")
        repo = tmp_path / "no-pages"
        render_example(
            "general", destination=repo, skip_tasks=True, overrides={"pages": False}
        )
        env = render_env()
        for command in (
            ["git", "init", "-q", "-b", "main"],
            [mise, "trust", "--quiet", "."],
            [mise, "run", "--quiet", "gen"],
        ):
            subprocess.run(command, cwd=repo, env=env, check=True, timeout=120)
        result = subprocess.run(
            [mise, "run", "--quiet", "docs:build"],
            cwd=repo,
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=900,
        )
        assert result.returncode == 0, _output(result)
        assert (repo / "site/index.html").is_file()
        assert not (repo / "site/llms.txt").exists()


class TestGitHooks:
    """The hooks installed by setup pass on the first commit."""

    @pytest.mark.sanity
    def test_first_commit(self, project: Path, tmp_path: Path, mise: str) -> None:
        """The first commit runs every hook and succeeds."""
        repo, run = _scratch_copy(project, tmp_path, mise)
        assert run("setup").returncode == 0
        result = subprocess.run(
            [
                *("git", "-c", "user.name=e2e", "-c", "user.email=e2e@example.com"),
                *("commit", "--quiet", "--allow-empty", "-m", "chore: initial render"),
            ],
            cwd=repo,
            env=render_env(),
            capture_output=True,
            text=True,
            check=False,
            timeout=300,
        )
        assert result.returncode == 0, _output(result)

    @pytest.mark.regression
    def test_secret_blocks_commit(
        self, project: Path, tmp_path: Path, mise: str
    ) -> None:
        """gitleaks alone stops a commit that stages a GitHub token."""
        repo, run = _scratch_copy(project, tmp_path, mise)
        hooks = run("hooks:install")
        assert hooks.returncode == 0, _output(hooks)
        env = render_env()
        git = ["git", "-c", "user.name=e2e", "-c", "user.email=e2e@example.com"]
        subprocess.run(
            [*git, "commit", "--quiet", "--no-verify", "-m", "chore: render"],
            cwd=repo,
            env=env,
            check=True,
            timeout=60,
        )
        # Built at run time so no token-shaped string is ever committed here. The
        # file carries its SPDX header, so only the secret scan has a reason to fail.
        alphabet = string.ascii_letters + string.digits
        token = "ghp_" + "".join(secrets.choice(alphabet) for _ in range(36))
        header = "\n".join(
            (
                "# " + "-".join(("SPDX", "License", "Identifier")) + ": Apache-2.0",
                "# " + "-".join(("SPDX", "FileCopyrightText")) + ": Copyright e2e",
            )
        )
        (repo / "probe.txt").write_text(
            f"{header}\nGITHUB_TOKEN={token}\n", encoding="utf-8"
        )
        subprocess.run(
            [*git, "add", "probe.txt"], cwd=repo, env=env, check=True, timeout=60
        )
        result = subprocess.run(
            [*git, "commit", "--quiet", "-m", "chore: add settings"],
            cwd=repo,
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=300,
        )
        log = subprocess.run(
            ["git", "log", "--format=%s"],
            cwd=repo,
            env=env,
            capture_output=True,
            text=True,
            check=True,
            timeout=60,
        ).stdout
        output = _output(result)
        assert result.returncode != 0, output
        assert "gitleaks" in output, output
        assert "leaks found" in output.lower(), output
        assert "chore: add settings" not in log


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
        assert 'no "## [9.9.9] - YYYY-MM-DD" section' in _output(missing)
        assert run("release:verify", "9.9").returncode != 0

    @pytest.mark.regression
    def test_release_verify_requires_date(
        self, project: Path, tmp_path: Path, mise: str
    ) -> None:
        """Undated CHANGELOG headings fail release:verify whereas dated ones pass."""
        if project.name != "general":
            pytest.skip("one example is enough")
        repo, run = _scratch_copy(project, tmp_path, mise)
        changelog = repo / "CHANGELOG.md"
        original = changelog.read_text(encoding="utf-8")
        changelog.write_text(
            original.replace(
                "## [Unreleased]",
                "## [9.9.9]\n\n### Added\n\n- Entry.\n\n## [Unreleased]",
                1,
            ),
            encoding="utf-8",
        )
        undated = run("release:verify", "v9.9.9")
        assert undated.returncode != 0, _output(undated)
        assert 'no "## [9.9.9] - YYYY-MM-DD" section' in _output(undated)
        changelog.write_text(
            original.replace(
                "## [Unreleased]",
                "## [9.9.9] - 2026-11-29\n\n### Added\n\n- Entry.\n\n## [Unreleased]",
                1,
            ),
            encoding="utf-8",
        )
        citation = repo / "CITATION.cff"
        citation_original = citation.read_text(encoding="utf-8")
        missing_cff = run("release:verify", "v9.9.9")
        assert missing_cff.returncode != 0, _output(missing_cff)
        assert "CITATION.cff" in _output(missing_cff)
        citation.write_text(
            citation_original + 'version: "9.9.8"\ndate-released: "2026-11-29"\n',
            encoding="utf-8",
        )
        mismatched_cff = run("release:verify", "v9.9.9")
        assert mismatched_cff.returncode != 0, _output(mismatched_cff)
        assert "CITATION.cff version" in _output(mismatched_cff)
        citation.write_text(
            citation_original + 'version: "9.9.9"\ndate-released: "2026-11-28"\n',
            encoding="utf-8",
        )
        mismatched_date = run("release:verify", "v9.9.9")
        assert mismatched_date.returncode != 0, _output(mismatched_date)
        assert "CITATION.cff date-released" in _output(mismatched_date)
        citation.write_text(
            citation_original + 'version: "9.9.9"\ndate-released: "2026-11-29"\n',
            encoding="utf-8",
        )
        dated = run("release:verify", "v9.9.9")
        assert dated.returncode == 0, _output(dated)


class TestDocsPreviews:
    """PR previews land on and leave the local gh-pages branch."""

    @pytest.mark.regression
    def test_preview_and_prune(self, project: Path, tmp_path: Path, mise: str) -> None:
        """docs:preview adds pr-<n>/ and docs:prune --pr removes it again."""
        if not (project / ".config/mise/tasks/docs/preview").is_file():
            pytest.skip("docs block is off for this example")
        # A scratch copy, so the gh-pages branch never reaches the shared render.
        project, run = _scratch_copy(project, tmp_path, mise)
        env = {
            "GIT_AUTHOR_NAME": "e2e",
            "GIT_AUTHOR_EMAIL": "e2e@example.com",
            "GIT_COMMITTER_NAME": "e2e",
            "GIT_COMMITTER_EMAIL": "e2e@example.com",
        }
        for number in ("7", "8"):
            result = run("docs:preview", number, **env)
            assert result.returncode == 0, _output(result)
        assert {"pr-7", "pr-8"} <= _pages_tree(project)
        preview_html = subprocess.run(
            ["git", "show", "gh-pages:pr-7/index.html"],
            cwd=project,
            env=render_env(),
            capture_output=True,
            text=True,
            check=True,
            timeout=60,
        ).stdout
        assert '<meta name="robots" content="noindex, nofollow">' in preview_html
        assert '<meta name="robots" content="noindex, nofollow">' not in (
            project / "site/index.html"
        ).read_text(encoding="utf-8")
        assert run("docs:prune", "--pr", "7", **env).returncode == 0
        assert "pr-7" not in _pages_tree(project)
        assert "pr-8" in _pages_tree(project)
        # --open lists the PRs still open; every other preview goes.
        assert run("docs:prune", "--open", "9", **env).returncode == 0
        assert "pr-8" not in _pages_tree(project)

    @pytest.mark.regression
    def test_preview_needs_a_built_site(self, project: Path, run: Runner) -> None:
        """--site pointing at a missing folder fails instead of publishing nothing."""
        if not (project / ".config/mise/tasks/docs/preview").is_file():
            pytest.skip("docs block is off for this example")
        result = run("docs:preview", "3", "--site", str(project / "no-such-site"))
        assert result.returncode != 0, _output(result)


def _pages_tree(project: Path) -> set[str]:
    """The top-level names on the local gh-pages branch."""
    return set(
        subprocess.run(
            ["git", "ls-tree", "--name-only", "gh-pages"],
            cwd=project,
            env=render_env(),
            capture_output=True,
            text=True,
            check=True,
            timeout=60,
        ).stdout.split()
    )


class TestRustVerbs:
    """The rust block's verbs pass in a fresh render."""

    @pytest.mark.smoke
    @pytest.mark.parametrize(
        "verb",
        [
            "rust:docs",
            "rust:semver",
            "rust:test-int",
            "rust:cov",
            "rust:security",
            "rust:build",
            "rust:compat",
        ],
    )
    def test_verb(self, project: Path, run: Runner, verb: str) -> None:
        """Each Rust verb passes on the rendered workspace."""
        if not (project / "Cargo.toml").is_file():
            pytest.skip("rust block is off for this example")
        result = run(verb)
        assert result.returncode == 0, _output(result)

    @pytest.mark.sanity
    def test_setup_writes_the_lockfile(self, project: Path) -> None:
        """setup fetches the crates, which writes Cargo.lock on a fresh render."""
        if not (project / "Cargo.toml").is_file():
            pytest.skip("rust block is off for this example")
        assert (project / "Cargo.lock").is_file()

    @pytest.mark.regression
    def test_lint_catches_a_clippy_warning(
        self, project: Path, tmp_path: Path, mise: str
    ) -> None:
        """A clippy warning fails rust:lint, since warnings are errors."""
        if not (project / "Cargo.toml").is_file():
            pytest.skip("rust block is off for this example")
        repo, run = _scratch_copy(project, tmp_path, mise)
        rust_dir = _block_dir(repo, "rust")
        assert rust_dir is not None
        lib = rust_dir / "src/lib.rs"
        original = lib.read_text(encoding="utf-8")
        lib.write_text(
            original
            + "\n/// Doubles.\npub fn bad(x: &Vec<u8>) -> usize {\n    x.len()\n}\n",
            encoding="utf-8",
        )
        result = run("rust:lint")
        assert result.returncode != 0
        assert "ptr_arg" in _output(result)


class TestBindingAndCliVerbs:
    """The python-ext and cli blocks' verbs pass in a fresh render."""

    @pytest.mark.smoke
    @pytest.mark.parametrize(
        ("folder", "verb"),
        [
            ("crates/python-ext", "python-ext:lint"),
            ("crates/python-ext", "python-ext:test-unit"),
            ("crates/python-ext", "python-ext:build"),
            ("crates/cli", "cli:test-e2e"),
            ("crates/cli", "cli:build"),
        ],
    )
    def test_verb(self, project: Path, run: Runner, folder: str, verb: str) -> None:
        """Each verb passes on the rendered crate."""
        if not (project / folder).is_dir():
            pytest.skip(f"{folder} is not in this example")
        result = run(verb)
        assert result.returncode == 0, _output(result)

    @pytest.mark.regression
    def test_root_package_uses_the_binding(self, project: Path, mise: str) -> None:
        """python:setup installs the fast extra, so the root package runs in Rust."""
        py_dir = _block_dir(project, "python")
        if py_dir is None or not (project / "crates/python-ext").is_dir():
            pytest.skip("python-ext block is off for this example")
        package = next(py_dir.glob("src/*/__init__.py")).parent.name
        cmd = [mise, "exec", "--", "uv", "run", "--no-sync"]
        if py_dir != project:
            cmd.append("--all-packages")
        cmd.extend(
            ["python", "-c", f"from {package} import stats; print(stats.NATIVE)"]
        )
        result = subprocess.run(
            cmd,
            cwd=project,
            env=render_env(),
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )
        assert result.stdout.strip() == "True", _output(result)


class TestWasmVerbs:
    """The wasm block's verbs, and its node workspace, pass in a fresh render."""

    @pytest.fixture
    def wasm(self, project: Path) -> Path:
        """The render, or a skip when the wasm block is off."""
        if not (project / "crates/wasm").is_dir():
            pytest.skip("wasm block is off for this example")
        return project

    @pytest.mark.smoke
    @pytest.mark.parametrize(
        "verb",
        ["node:lint", "wasm:lint", "wasm:test-unit", "wasm:test-int", "wasm:build"],
    )
    def test_verb(self, wasm: Path, run: Runner, verb: str) -> None:
        """Each verb passes on the rendered crate and package."""
        result = run(verb)
        assert result.returncode == 0, _output(result)

    @pytest.mark.regression
    def test_build_fails_over_the_size_budget(
        self, wasm: Path, tmp_path: Path, mise: str
    ) -> None:
        """wasm:build refuses a module larger than WASM_SIZE_BUDGET."""
        _, run = _scratch_copy(wasm, tmp_path, mise, keep_node_modules=True)
        result = run("wasm:pkg", WASM_SIZE_BUDGET="1024")
        assert result.returncode != 0
        assert "over the size budget" in _output(result)

    @pytest.mark.regression
    def test_tarball_holds_only_the_package(
        self, wasm: Path, tmp_path: Path, mise: str
    ) -> None:
        """npm pack writes one tarball with the built files and the licenses."""
        repo, run = _scratch_copy(wasm, tmp_path, mise, keep_node_modules=True)
        result = run("wasm:build")
        assert result.returncode == 0, _output(result)
        tarballs = list((repo / "dist").glob("*.tgz"))
        assert len(tarballs) == 1
        with tarfile.open(tarballs[0]) as archive:
            names = {
                Path(name).relative_to("package").as_posix()
                for name in archive.getnames()
            }
        assert {
            "package.json",
            "LICENSE",
            "NOTICE",
            "pkg/index_bg.wasm",
            "pkg/index.d.ts",
            "pkg/node.js",
            "pkg/node.d.ts",
        } <= names
        assert not any(name.startswith(("src/", "tests/")) for name in names)


class TestApiVerbs:
    """The api block's verbs pass in a fresh render."""

    @pytest.mark.smoke
    @pytest.mark.parametrize("verb", ["api:lint", "api:test-unit", "api:build"])
    def test_verb(self, project: Path, run: Runner, verb: str) -> None:
        """Each verb passes (api:build skips the image without dhi.io)."""
        if not (project / "apps/api").is_dir():
            pytest.skip("api block is off for this example")
        result = run(verb)
        assert result.returncode == 0, _output(result)

    @pytest.mark.regression
    def test_lint_catches_schema_drift(
        self, project: Path, tmp_path: Path, mise: str
    ) -> None:
        """api:lint fails when openapi.json no longer matches the app."""
        if not (project / "apps/api/openapi.json").is_file():
            pytest.skip("api block is off for this example")
        repo, run = _scratch_copy(project, tmp_path, mise)
        schema = repo / "apps/api/openapi.json"
        original = schema.read_text(encoding="utf-8")
        schema.write_text(original.replace('"1.0.0"', '"0.9.0"', 1), "utf-8")
        result = run("api:lint")
        assert result.returncode != 0
        assert "out of date" in _output(result)


class TestDbVerbs:
    """The db block's Alembic checks pass and detect un-migrated model drift."""

    @pytest.mark.smoke
    @pytest.mark.parametrize("verb", ["db:lint", "db:test-int"])
    def test_verb(self, project: Path, run: Runner, verb: str) -> None:
        """Each db verb passes on SQLite in a fresh render."""
        if not (project / "apps/api/migrations").is_dir():
            pytest.skip("db block is off for this example")
        result = run(verb)
        assert result.returncode == 0, _output(result)

    @pytest.mark.regression
    def test_lint_catches_model_drift(
        self, project: Path, tmp_path: Path, mise: str
    ) -> None:
        """db:lint fails when a model column changes without a migration."""
        if (
            not list((project / "apps/api/src").glob("*_api/db.py"))
            or not (project / "apps/api/migrations").is_dir()
        ):
            pytest.skip("db block is off for this example")
        repo, run = _scratch_copy(project, tmp_path, mise)
        db_file = next((repo / "apps/api/src").glob("*_api/db.py"))
        original = db_file.read_text(encoding="utf-8")
        marker = "    top: Mapped[int] = mapped_column(nullable=False)"
        assert marker in original
        updated = original.replace(
            marker,
            marker
            + "\n    extra_note: Mapped[str | None] = mapped_column(default=None)",
            1,
        )
        db_file.write_text(updated, encoding="utf-8")
        result = run("db:lint")
        assert result.returncode != 0, _output(result)


class TestContractVerbs:
    """The contract block's codegen, tests, coverage and drift gate pass."""

    @pytest.mark.smoke
    @pytest.mark.parametrize(
        "verb",
        ["contract:types", "contract:test-unit", "contract:cov", "contract:build"],
    )
    def test_verb(self, project: Path, run: Runner, verb: str) -> None:
        """Each contract verb passes on the rendered client package."""
        if not (project / "packages/client").is_dir():
            pytest.skip("contract block is off for this example")
        result = run(verb)
        assert result.returncode == 0, _output(result)

    @pytest.mark.regression
    def test_types_catches_breaking_schema_drift(
        self, project: Path, tmp_path: Path, mise: str
    ) -> None:
        """contract:types fails when apps/api/openapi.json drops a field tests read."""
        if not (project / "packages/client").is_dir():
            pytest.skip("contract block is off for this example")
        repo, run = _scratch_copy(project, tmp_path, mise, keep_node_modules=True)
        schema = repo / "apps/api/openapi.json"
        marker = repo / "packages/client/src/generated/sdk.gen.ts"
        original = schema.read_text(encoding="utf-8")
        # Break the Health response property so data?.status fails strict tsc.
        broken = original.replace('"status": {', '"state": {', 1).replace(
            '"status", "version"', '"state", "version"', 1
        )
        assert broken != original
        schema.write_text(broken, encoding="utf-8")
        marker.unlink(missing_ok=True)
        result = run("contract:types")
        assert result.returncode != 0, _output(result)


class TestWebVerbs:
    """The web block's verbs pass in a fresh render."""

    @pytest.mark.smoke
    @pytest.mark.parametrize(
        "verb", ["web:types", "web:test-unit", "web:build", "web:test-e2e", "web:docs"]
    )
    def test_verb(self, project: Path, run: Runner, verb: str) -> None:
        """Each verb passes on the rendered app."""
        web_dir = _block_dir(project, "web")
        if web_dir is None or not (web_dir / "package.json").is_file():
            pytest.skip("web block is off for this example")
        result = run(verb)
        assert result.returncode == 0, _output(result)

    @pytest.mark.regression
    def test_build_fails_over_the_size_budget(
        self, project: Path, tmp_path: Path, mise: str
    ) -> None:
        """web:build refuses a bundle over the size-limit budget in package.json."""
        web_dir = _block_dir(project, "web")
        if web_dir is None or not (web_dir / "package.json").is_file():
            pytest.skip("web block is off for this example")
        repo, run = _scratch_copy(project, tmp_path, mise, keep_node_modules=True)
        repo_web = _block_dir(repo, "web")
        assert repo_web is not None
        manifest = repo_web / "package.json"
        original = manifest.read_text(encoding="utf-8")
        manifest.write_text(
            original.replace('"limit": "200 kB"', '"limit": "1 kB"'), "utf-8"
        )
        result = run("web:build")
        assert result.returncode != 0


class TestPythonVerbs:
    """The python block's verbs pass in a fresh render."""

    @pytest.mark.smoke
    @pytest.mark.parametrize(
        "verb",
        [
            "python:test-int",
            "python:test-e2e",
            "python:test-docs",
            "python:cov",
            "python:security",
            "python:build",
        ],
    )
    def test_verb(self, project: Path, run: Runner, verb: str) -> None:
        """Each Python test verb passes on the rendered package."""
        py_dir = _block_dir(project, "python")
        if py_dir is None or not (py_dir / "pyproject.toml").is_file():
            pytest.skip("python block is off for this example")
        result = run(verb)
        assert result.returncode == 0, _output(result)

    @pytest.mark.sanity
    def test_version_is_stamped(self, project: Path) -> None:
        """setup builds the package, which writes version.py from git."""
        py_dir = _block_dir(project, "python")
        if py_dir is None or not (py_dir / "pyproject.toml").is_file():
            pytest.skip("python block is off for this example")
        assert list(py_dir.glob("src/*/version.py"))

    @pytest.mark.regression
    def test_lint_catches_a_bad_file(
        self, project: Path, tmp_path: Path, mise: str
    ) -> None:
        """A security finding fails python:lint, so the S rules are live."""
        py_dir = _block_dir(project, "python")
        if py_dir is None or not (py_dir / "pyproject.toml").is_file():
            pytest.skip("python block is off for this example")
        repo, run = _scratch_copy(project, tmp_path, mise)
        repo_py = _block_dir(repo, "python")
        assert repo_py is not None
        package = next(repo_py.glob("src/*/__init__.py")).parent
        bad = package / "unsafe.py"
        bad.write_text(
            '"""Unsafe."""\n\nimport subprocess\n\n\n'
            "def run(command: str) -> None:\n"
            '    """Run a command."""\n'
            "    subprocess.run(command, shell=True, check=False)\n",
            encoding="utf-8",
        )
        result = run("python:lint")
        assert result.returncode != 0
        assert "S602" in _output(result)


class TestNotebooksVerbs:
    """The notebooks block's lint and execution verbs pass and catch DAG errors."""

    @pytest.mark.smoke
    @pytest.mark.parametrize("verb", ["notebooks:lint", "notebooks:test-int"])
    def test_verb(self, project: Path, run: Runner, verb: str) -> None:
        """notebooks:lint and notebooks:test-int pass on the rendered notebooks."""
        if not (project / "notebooks").is_dir():
            pytest.skip("notebooks block is off for this example")
        result = run(verb)
        assert result.returncode == 0, _output(result)

    @pytest.mark.regression
    def test_lint_rejects_mb002_and_ignores_helpers(
        self, project: Path, tmp_path: Path, mise: str
    ) -> None:
        """Helpers pass lint and test-int; duplicate defs fail lint with MB002."""
        if not (project / "notebooks").is_dir():
            pytest.skip("notebooks block is off for this example")
        repo, run = _scratch_copy(project, tmp_path, mise)
        helper = repo / "notebooks/helper_utils.py"
        helper.write_text(
            '"""Shared helper."""\n\n\ndef add(a: int, b: int) -> int:\n'
            '    """Add two integers."""\n    return a + b\n',
            encoding="utf-8",
        )
        for verb in ("notebooks:lint", "notebooks:test-int"):
            clean = run(verb)
            assert clean.returncode == 0, f"{verb}\n{_output(clean)}"

        bad = repo / "notebooks/bad_dup.py"
        bad.write_text(
            '"""Duplicate variable test."""\n\n'
            "import marimo\n\n"
            "app = marimo.App()\n\n\n"
            "@app.cell\n"
            "def _():\n"
            "    dup = 1\n"
            "    return (dup,)\n\n\n"
            "@app.cell\n"
            "def _():\n"
            "    dup = 2\n"
            "    return (dup,)\n",
            encoding="utf-8",
        )
        result = run("notebooks:lint")
        out = _output(result)
        assert result.returncode != 0, out
        assert "multiple-definitions" in out or "MB002" in out


class TestPythonRelease:
    """A tagged python render builds release assets and its e2e tier tests the wheel."""

    @pytest.mark.sanity
    def test_release_build(self, project: Path, tmp_path: Path, mise: str) -> None:
        """release:build stamps the tag's version; test-e2e passes on that wheel."""
        py_dir = _block_dir(project, "python")
        if py_dir is None or not (py_dir / "pyproject.toml").is_file():
            pytest.skip("python block is off for this example")
        repo, run = _scratch_copy(project, tmp_path, mise)
        env = render_env()
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com"]
        subprocess.run(
            [*git, "commit", "-qm", "init", "--no-verify"],
            cwd=repo,
            env=env,
            check=True,
            timeout=60,
        )
        subprocess.run(
            ["git", "tag", "v0.1.0"], cwd=repo, env=env, check=True, timeout=60
        )
        result = run("release:build", "v0.1.0")
        assert result.returncode == 0, _output(result)
        names = sorted(path.name for path in (repo / "dist").iterdir())
        wheels = [name for name in names if name.endswith("-0.1.0-py3-none-any.whl")]
        assert len(wheels) == 1, names
        assert "THIRD_PARTY_LICENSES.txt" in names
        assert "SHA256SUMS" in names
        # The git archive must not overwrite the sdist of the same version.
        assert [name for name in names if name.endswith("-0.1.0-source.tar.gz")], names
        assert [name for name in names if name.endswith("-0.1.0.tar.gz")], names
        notices = (repo / "dist/THIRD_PARTY_LICENSES.txt").read_text(encoding="utf-8")
        assert "httpx2" in notices
        result = run("python:test-e2e", PYTHON_WHEEL=str(repo / "dist" / wheels[0]))
        assert result.returncode == 0, _output(result)


class TestExamples:
    """Every example passes on every surface its blocks bring."""

    @pytest.mark.sanity
    def test_all(self, project: Path, run: Runner) -> None:
        """E2: test-examples runs each leg; none fails (network legs may skip)."""
        result = run("test-examples")
        assert result.returncode == 0, _output(result)
        assert "FAILED" not in _output(result)

    @pytest.mark.regression
    def test_one_and_unknown(self, project: Path, run: Runner) -> None:
        """example runs one topic, and names the choices for an unknown one."""
        manifest = tomllib.loads(
            (project / "examples/manifest.toml").read_text(encoding="utf-8")
        )
        topics = list(manifest.get("example", {}))
        if not topics:
            pytest.skip("this size ships no examples")
        result = run("example", topics[0])
        assert result.returncode == 0, _output(result)
        missing = run("example", "no-such-topic")
        assert missing.returncode != 0
        assert topics[0] in _output(missing)


class TestTemplateStrip:
    """hello-agentic:strip leaves a repo whose checks still pass."""

    @pytest.mark.sanity
    def test_strip_then_check(self, project: Path, tmp_path: Path, mise: str) -> None:
        """Demo files go, marked lines go, and check and the test tiers pass."""
        if not (project / ".config/mise/tasks/hello-agentic/strip").is_file():
            pytest.skip("this size ships no demo code")
        repo, run = _scratch_copy(project, tmp_path, mise)
        result = run("hello-agentic:strip")
        assert result.returncode == 0, _output(result)
        py_dir = _block_dir(repo, "python")
        if py_dir is not None:
            assert not list(py_dir.glob("src/*/stats.py"))
        assert sorted(path.name for path in (repo / "examples").iterdir()) == [
            "CONTRIBUTING.md",
            "README.md",
            "manifest.toml",
        ]
        assert "\n[example." not in (repo / "examples/manifest.toml").read_text(
            encoding="utf-8"
        )
        assert "hello-agentic:demo" not in (repo / "README.md").read_text(
            encoding="utf-8"
        )
        rust_dir = _block_dir(repo, "rust")
        if rust_dir is not None:
            # Each crate keeps one test to grow from; the fuzz targets go with the demo.
            assert "#[test]" in (rust_dir / "src/lib.rs").read_text(encoding="utf-8")
            assert not (rust_dir / "fuzz").exists()
        if (repo / "crates/cli").is_dir():
            assert "fn prints_its_version" in (
                repo / "crates/cli/tests/cli.rs"
            ).read_text(encoding="utf-8")
        again = run("hello-agentic:strip")
        assert "no demo code left" in _output(again)
        for verb in ("setup", "check", "test-int", "test-e2e", "test-docs"):
            result = run(verb)
            assert result.returncode == 0, f"{verb}\n{_output(result)}"


class TestTemplateInit:
    """hello-agentic:init turns a showcase copy into a new repo."""

    @pytest.mark.regression
    def test_init_renames_the_showcase(self, tmp_path: Path, mise: str) -> None:
        """A one-commit copy re-renders under new answers and keeps its history."""
        git = ["git", "-c", "user.name=e2e", "-c", "user.email=e2e@example.com"]
        # A committed copy of the generator, so the answers' _commit resolves
        # even when the working tree has uncommitted changes.
        generator = tmp_path / "generator"
        shutil.copytree(ROOT_DIR, generator, ignore=SNAPSHOT_IGNORED, symlinks=True)
        env = render_env()
        for command in (
            [*git, "init", "--quiet", "--initial-branch=main"],
            [*git, "add", "--all"],
            [*git, "commit", "--quiet", "--no-verify", "-m", "generator"],
        ):
            subprocess.run(
                command,
                cwd=generator,
                env=env,
                check=True,
                capture_output=True,
                timeout=60,
            )
        project = render_example(
            "minimal", destination=tmp_path / "copy", source=generator, skip_tasks=True
        )
        for command in (
            [*git, "init", "--quiet", "--initial-branch=main"],
            [*git, "add", "--all"],
            [*git, "commit", "--quiet", "--no-verify", "-m", "Initial commit"],
            [mise, "trust", "--quiet", "."],
        ):
            subprocess.run(command, cwd=project, env=env, check=True, timeout=60)
        result = subprocess.run(
            [
                *(mise, "run", "hello-agentic:init", "--", "--defaults"),
                *("--data", "project_name=Fresh Thing", "--data", "owner=someone"),
            ],
            cwd=project,
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=900,
        )
        assert result.returncode == 0, _output(result)
        readme = (project / "README.md").read_text(encoding="utf-8")
        assert "Fresh Thing" in readme
        assert "someone/fresh-thing" in readme
        assert (project / ".git").is_dir()
        answers = (project / ".copier-answers.yml").read_text(encoding="utf-8")
        assert "project_name: Fresh Thing" in answers


class TestOciVerbs:
    """oci verbs are safe without Docker and build for real with a dhi.io login."""

    @pytest.mark.smoke
    def test_verbs_skip_without_an_image(self, project: Path, run: Runner) -> None:
        """oci:test-e2e and oci:security explain the skip when nothing is built."""
        if not (project / "Dockerfile").is_file():
            pytest.skip("oci block is off for this example")
        for task in ("oci:test-e2e", "oci:security"):
            result = run(task, OCI_IMAGE="no-such-image:never")
            assert result.returncode == 0, _output(result)
            assert "skipped" in result.stdout

    @pytest.mark.regression
    def test_image_builds_and_passes_structure_test(
        self, project: Path, tmp_path: Path, mise: str
    ) -> None:
        """With Docker and a dhi.io login, the image builds and passes its tests."""
        if not (project / "Dockerfile").is_file():
            pytest.skip("oci block is off for this example")
        base = next(
            line.split()[1]
            for line in (project / "Dockerfile")
            .read_text(encoding="utf-8")
            .splitlines()
            if line.startswith("FROM dhi.io/")
        )
        probe = (
            subprocess.run(
                ["docker", "buildx", "imagetools", "inspect", base],
                env=render_env(),
                capture_output=True,
                check=False,
                timeout=60,
            )
            if shutil.which("docker")
            else None
        )
        if probe is None or probe.returncode:
            pytest.skip("needs Docker and a dhi.io login (docker login dhi.io)")
        _, run = _scratch_copy(project, tmp_path, mise)
        image = f"e2e-{secrets.token_hex(4)}:local"
        try:
            result = run("oci:build", OCI_IMAGE=image)
            assert result.returncode == 0, _output(result)
            result = run("oci:test-e2e", OCI_IMAGE=image)
            assert result.returncode == 0, _output(result)
            assert "PASS" in result.stdout
        finally:
            subprocess.run(
                ["docker", "image", "rm", "-f", image],
                env=render_env(),
                capture_output=True,
                check=False,
                timeout=60,
            )
