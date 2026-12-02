# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""Integration tests: the generator's shared tool configs match its own render."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest
import yaml

from hello_agentic import selfhost
from hello_agentic.render import ROOT_DIR
from hello_agentic.selfhost import render_self, self_files, self_host

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def self_render(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Render .config/self.yml once for all self-hosting parity checks."""
    return render_self(tmp_path_factory.mktemp("self-render") / "render")


class TestSelfHost:
    """The generator lints itself with the configs its renders get."""

    @pytest.mark.smoke
    def test_current(self) -> None:
        """No self-hosted file or shared tool pin has drifted from the render."""
        assert self_host(check=True) == []


class TestProjectOwnedParity:
    """PROJECT_OWNED files stay aligned with a fresh render of .config/self.yml."""

    EXACT_PARITY = frozenset(
        {
            ".git-blame-ignore-revs",
            ".config/community.toml",
            "conftest.py",
        }
    )
    STRUCTURAL_PARITY = frozenset(
        {
            ".config/agents.toml",
            "DEVELOPING.md",
            ".github/CONTRIBUTING.md",
            "CITATION.cff",
            "pyproject.toml",
            "zensical.toml",
            ".config/readme.toml",
            ".config/vale/styles/config/vocabularies/Project/accept.txt",
            "NOTICE",
        }
    )
    INTENTIONAL_GENERATOR_ONLY = frozenset(
        {
            "README.md",
            "CHANGELOG.md",
            "uv.lock",
            ".config/mise/conf.d/generator.toml",
        }
    )
    UNSEEDED_OR_GLOB = frozenset(
        {
            "src/**",
            "tests/**",
            "docs/**",
            "examples/**",
        }
    )
    SHARED_DOCS_EXACT = (
        "docs/assets/favicon.svg",
        "docs/project/accessibility.md",
        "docs/project/ai-policy.md",
        "docs/project/changelog.md",
        "docs/project/code-of-conduct.md",
        "docs/project/contributing.md",
        "docs/project/developing.md",
        "docs/project/governance.md",
        "docs/project/maintainers.md",
        "docs/project/security.md",
        "docs/project/support.md",
        "docs/project/versioning.md",
    )

    @pytest.mark.sanity
    def test_all_project_owned_entries_classified(self) -> None:
        """Every PROJECT_OWNED entry belongs to exactly one parity category."""
        groups = (
            self.EXACT_PARITY,
            self.STRUCTURAL_PARITY,
            self.INTENTIONAL_GENERATOR_ONLY,
            self.UNSEEDED_OR_GLOB,
        )
        union = set().union(*groups)
        assert sum(len(group) for group in groups) == len(union)
        assert set(selfhost.PROJECT_OWNED) == union

    @pytest.mark.smoke
    def test_agents_toml_protected_paths_parity(self, self_render: Path) -> None:
        """Root .config/agents.toml matches the template's [protected] paths."""
        root_cfg = tomllib.loads(
            (ROOT_DIR / ".config/agents.toml").read_text(encoding="utf-8")
        )
        render_cfg = tomllib.loads(
            (self_render / ".config/agents.toml").read_text(encoding="utf-8")
        )
        assert root_cfg["protected"]["paths"] == render_cfg["protected"]["paths"]
        assert set(root_cfg["permissions"]["ask_tasks"]) >= {
            "self",
            "snapshots",
            "render",
            "defaults",
        }
        assert set(root_cfg["protected"]["review"]) >= {
            "AGENTS.md",
            "**/AGENTS.md",
            ".agents/skills/**",
            "template/.github/**",
            "template/.agents/hooks/**",
            "template/.config/mise/**",
        }

    @pytest.mark.sanity
    def test_exact_parity_project_owned_files(self, self_render: Path) -> None:
        """Unmodified PROJECT_OWNED files and shared docs match the render verbatim."""
        wanted = self_files(self_render)
        for rel in (".git-blame-ignore-revs", ".config/community.toml"):
            seed = wanted[rel]
            assert isinstance(seed, selfhost.Seed)
            assert (ROOT_DIR / rel).read_text(encoding="utf-8") == seed.content

        rendered_conftest = (self_render / "conftest.py").read_text(encoding="utf-8")
        stripped_conftest = re.sub(
            r"^# Managed by markurtz/hello-agentic [^\n]*\n",
            "",
            rendered_conftest,
            flags=re.MULTILINE,
        )
        assert (ROOT_DIR / "conftest.py").read_text(
            encoding="utf-8"
        ) == stripped_conftest

        for rel in self.SHARED_DOCS_EXACT:
            entry = wanted[rel]
            content = entry.content if isinstance(entry, selfhost.Seed) else entry
            if isinstance(content, bytes):
                assert (ROOT_DIR / rel).read_bytes() == content
            else:
                assert isinstance(content, str)
                assert (ROOT_DIR / rel).read_text(encoding="utf-8") == content

        verifying_seed = wanted["docs/guides/verifying-releases.md"]
        assert isinstance(verifying_seed, selfhost.Seed)
        assert isinstance(verifying_seed.content, str)
        root_fm, root_body = _split_frontmatter(
            (ROOT_DIR / "docs/guides/verifying-releases.md").read_text(encoding="utf-8")
        )
        render_fm, render_body = _split_frontmatter(verifying_seed.content)
        assert root_fm == render_fm
        assert root_body == render_body

        assert not (ROOT_DIR / "docs/assets/logo-light.svg").exists()
        assert not (ROOT_DIR / "docs/assets/logo-dark.svg").exists()
        assert "docs/assets/logo-*.svg" in selfhost.UNSEEDED

    @pytest.mark.sanity
    def test_structural_and_boilerplate_parity(self, self_render: Path) -> None:
        """Customized PROJECT_OWNED files keep shared boilerplate and invariants."""
        developing = (ROOT_DIR / "DEVELOPING.md").read_text(encoding="utf-8")
        spdx_id = "-".join(("SPDX", "License", "Identifier"))
        spdx_copy = "-".join(("SPDX", "FileCopyrightText"))
        assert developing.startswith(
            f"<!--\n{spdx_id}: Apache-2.0\n"
            f"{spdx_copy}: Copyright contributors to the markurtz/hello-agentic"
            " project\n"
            "-->\n\n# Developing `markurtz/hello-agentic`\n"
        )
        assert "prek run -c .pre-commit-config.yaml --all-files" in developing
        assert "TEST_CADENCE=pr|main|nightly|weekly" in developing
        assert "TEST_CADENCE=pr" in developing
        assert "once gitversioned can write the changelog" not in developing
        for marker in ("prereqs", "verbs", "layout", "env", "ci", "packages"):
            assert f"<!-- >>> hello-agentic:{marker} -->" in developing
            assert f"<!-- <<< hello-agentic:{marker} -->" in developing

        contributing = (ROOT_DIR / ".github/CONTRIBUTING.md").read_text(
            encoding="utf-8"
        )
        assert "# Contributing to markurtz/hello-agentic" in contributing
        assert "`## Migration` note" in contributing
        assert (
            "still carry a human `Signed-off-by:` alongside an `Assisted-by:"
            in contributing
        )
        for marker in ("response", "scopes", "lifecycle"):
            assert f"<!-- >>> hello-agentic:{marker} -->" in contributing
            assert f"<!-- <<< hello-agentic:{marker} -->" in contributing

        citation = yaml.safe_load(
            (ROOT_DIR / "CITATION.cff").read_text(encoding="utf-8")
        )
        assert citation["cff-version"] == "1.2.0"
        assert citation["license"] == "Apache-2.0"
        assert citation["authors"]
        changelog = (ROOT_DIR / "CHANGELOG.md").read_text(encoding="utf-8")
        match = re.search(
            r"^## \[([^\]]+)\] - (\d{4}-\d{2}-\d{2})$", changelog, re.MULTILINE
        )
        assert match is not None
        assert citation["version"] == match.group(1)
        assert str(citation["date-released"]) == match.group(2)

        pyproject_text = (ROOT_DIR / "pyproject.toml").read_text(encoding="utf-8")
        assert not re.search(r"\((?:A\d+\.\d+|R\d+)\b", pyproject_text)
        root_pyproject = tomllib.loads(pyproject_text)
        render_pyproject = tomllib.loads(
            (self_render / "pyproject.toml").read_text(encoding="utf-8")
        )
        assert "conftest.py" in root_pyproject["tool"]["ty"]["src"]["include"]
        assert set(root_pyproject["tool"]["ruff"]["lint"]["select"]) >= set(
            render_pyproject["tool"]["ruff"]["lint"]["select"]
        )

        root_zensical = tomllib.loads(
            (ROOT_DIR / "zensical.toml").read_text(encoding="utf-8")
        )
        render_zensical = tomllib.loads(
            (self_render / "zensical.toml").read_text(encoding="utf-8")
        )
        assert (
            root_zensical["project"]["theme"]["features"]
            == render_zensical["project"]["theme"]["features"]
        )
        assert (
            "project/**/*.md"
            in root_zensical["project"]["plugins"]["llmstxt"]["sections"]["Optional"]
        )

        readme_toml_text = (ROOT_DIR / ".config/readme.toml").read_text(
            encoding="utf-8"
        )
        readme_cfg = tomllib.loads(readme_toml_text)
        assert readme_cfg["readme"]["size"] == "general"
        assert readme_cfg["readme"]["publish"] == []
        assert ".github/settings.toml" in readme_toml_text

        root_accept = set(
            (ROOT_DIR / ".config/vale/styles/config/vocabularies/Project/accept.txt")
            .read_text(encoding="utf-8")
            .splitlines()
        )
        render_accept = {
            line
            for line in (
                self_render
                / ".config/vale/styles/config/vocabularies/Project/accept.txt"
            )
            .read_text(encoding="utf-8")
            .splitlines()
            if line.strip()
        }
        assert render_accept <= root_accept

        notice = (ROOT_DIR / "NOTICE").read_text(encoding="utf-8")
        assert notice.startswith("markurtz/hello-agentic\n")
        assert "Copyright contributors to the markurtz/hello-agentic project" in notice
        assert "this NOTICE does not apply to them" in notice

    @pytest.mark.sanity
    def test_intentional_generator_owned_entries_present(self) -> None:
        """Generator-only PROJECT_OWNED files and directories exist at root."""
        for rel in (
            "README.md",
            "CHANGELOG.md",
            "uv.lock",
            ".config/mise/conf.d/generator.toml",
            "examples/manifest.toml",
        ):
            assert (ROOT_DIR / rel).is_file(), rel
        assert (ROOT_DIR / "src/hello_agentic").is_dir()
        assert (ROOT_DIR / "tests").is_dir()
        assert {
            "src/**",
            "tests/**",
            "examples/**",
            "conftest.py",
            "docs/assets/logo-*.svg",
        } <= set(selfhost.UNSEEDED)


def _split_frontmatter(text: str) -> tuple[dict[str, object], str]:
    """Split YAML frontmatter and Markdown body from a doc page."""
    parts = text.split("---\n", 2)
    assert len(parts) == 3
    assert parts[0] == ""
    data = yaml.safe_load(parts[1])
    assert isinstance(data, dict)
    return data, parts[2]
