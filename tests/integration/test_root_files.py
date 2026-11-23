# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""
Integration tests: the other root files (R1-R26).

Covers the archive and blame files, the opt-in roadmap and adopters, the
generated metadata (NOTICE, Security Insights, CodeMeta and publiccode.yml),
the Copilot stub, the committed llms.txt, the OSPS Baseline page and the owner's
.github defaults. The generators run with this interpreter on copies of
skip-task renders, so these tests need no network and no tools.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest
import yaml

from template_tools.defaults import render_defaults
from template_tools.render import ROOT_DIR, render_example

pytestmark = pytest.mark.integration


def _answers(rendered: Path) -> dict[str, Any]:
    """The render's copier answers."""
    return yaml.safe_load(
        (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
    )


def _run(copy: Path, task: str, *args: str) -> subprocess.CompletedProcess[str]:
    """Run a standard-library file task with this interpreter."""
    return subprocess.run(
        [sys.executable, str(copy / ".mise/tasks" / task), *args],
        cwd=copy,
        check=False,
        capture_output=True,
        text=True,
        env={key: value for key, value in os.environ.items() if key != "VIRTUAL_ENV"},
    )


def _copy(rendered: Path, tmp_path: Path) -> Path:
    """Copy a render, so the shared one stays as copier wrote it."""
    copy = tmp_path / rendered.name
    shutil.copytree(
        rendered, copy, ignore=shutil.ignore_patterns("node_modules", ".venv")
    )
    return copy


LOCKS: dict[str, str] = {
    "uv.lock": (
        'version = 1\n\n[[package]]\nname = "demo"\nversion = "0.1.0"\n'
        'source = { editable = "." }\n\n[[package]]\nname = "httpx"\n'
        'version = "0.28.1"\nsource = { registry = "https://pypi.org/simple" }\n'
    ),
    "Cargo.lock": (
        'version = 4\n\n[[package]]\nname = "demo-core"\nversion = "0.1.0"\n\n'
        '[[package]]\nname = "serde"\nversion = "1.0.0"\n'
        'source = "registry+https://github.com/rust-lang/crates.io-index"\n'
    ),
    "pnpm-lock.yaml": (
        "lockfileVersion: '9.0'\n\nimporters:\n\n  .: {}\n\npackages:\n\n"
        "  '@biomejs/biome@2.0.0':\n    resolution: {integrity: x}\n\n"
        "  typescript@5.9.0:\n    resolution: {integrity: y}\n\nsnapshots: {}\n"
    ),
}


@pytest.fixture
def generated(rendered: Path, tmp_path: Path) -> Path:
    """A copy of the render with sample lockfiles, after repo:gen."""
    copy = _copy(rendered, tmp_path)
    for name, text in LOCKS.items():
        (copy / name).write_text(text, encoding="utf-8")
    result = _run(copy, "repo/gen")
    assert result.returncode == 0, result.stderr
    return copy


class TestArchiveAndBlame:
    """Archives carry the version but not the dev files; blame skips format commits."""

    @pytest.mark.smoke
    def test_git_archival(self, rendered: Path) -> None:
        """R8: .git_archival.txt has the fields git archive fills in (export-subst)."""
        text = (rendered / ".git_archival.txt").read_text(encoding="utf-8")
        assert text.splitlines() == [
            "node: $Format:%H$",
            "node-date: $Format:%cI$",
            "describe-name: $Format:%(describe:tags=true,match=v[0-9]*)$",
        ]
        attributes = (rendered / ".gitattributes").read_text(encoding="utf-8")
        assert ".git_archival.txt export-subst" in attributes
        assert "* text=auto eol=lf" in attributes

    @pytest.mark.sanity
    def test_export_ignore(self, rendered: Path) -> None:
        """R18: development-only paths are left out of git archive tarballs."""
        attributes = (rendered / ".gitattributes").read_text(encoding="utf-8")
        for path in ("/.github", "/.agents", "/.devcontainer", "/.vscode"):
            assert f"{path} export-ignore" in attributes, path

    @pytest.mark.sanity
    def test_blame_ignore_revs(self, rendered: Path) -> None:
        """R7: the file exists, has only comments, and setup points git at it."""
        lines = (
            (rendered / ".git-blame-ignore-revs")
            .read_text(encoding="utf-8")
            .splitlines()
        )
        assert lines
        assert all(line.startswith("#") for line in lines)
        mise = (rendered / "mise.toml").read_text(encoding="utf-8")
        assert "git config blame.ignoreRevsFile .git-blame-ignore-revs" in mise


class TestRoadmapAndAdopters:
    """R14: ROADMAP.md and ADOPTERS.md only behind the roadmap answer."""

    @pytest.mark.regression
    def test_off_by_default(self, rendered: Path) -> None:
        """Without the answer neither file nor page renders."""
        if _answers(rendered).get("roadmap"):
            pytest.skip("a matrix case turned roadmap on")
        assert not (rendered / "ROADMAP.md").exists()
        assert not (rendered / "ADOPTERS.md").exists()
        assert not (rendered / "docs/community/adopters.md").exists()

    @pytest.mark.sanity
    def test_on(self, tmp_path: Path) -> None:
        """With it, both root files render and the docs pages include them."""
        render = render_example(
            "python",
            destination=tmp_path / "python",
            skip_tasks=True,
            overrides={"roadmap": True},
        )
        assert "## Next" in (render / "ROADMAP.md").read_text(encoding="utf-8")
        assert "| Name |" in (render / "ADOPTERS.md").read_text(encoding="utf-8")
        for page, root in (
            ("project/roadmap.md", "ROADMAP.md"),
            ("community/adopters.md", "ADOPTERS.md"),
        ):
            text = (render / "docs" / page).read_text(encoding="utf-8")
            assert f'include_root("{root}"' in text
        nav = (render / "zensical.toml").read_text(encoding="utf-8")
        assert '"community/adopters.md"' in nav
        assert '"project/roadmap.md"' in nav


class TestGeneratedMetadata:
    """repo:gen writes NOTICE, Security Insights, CodeMeta and publiccode.yml."""

    @pytest.mark.smoke
    def test_current_after_gen(self, generated: Path) -> None:
        """A second run finds nothing to change (--check passes)."""
        result = _run(generated, "repo/gen", "--check")
        assert result.returncode == 0, result.stderr

    @pytest.mark.sanity
    def test_security_insights(self, generated: Path) -> None:
        """R2: a single-repo Security Insights 2.2.0 file with the required keys."""
        data = yaml.safe_load(
            (generated / ".github/security-insights.yml").read_text(encoding="utf-8")
        )
        assert data["header"]["schema-version"] == "2.2.0"
        assert data["header"]["url"].startswith("https://raw.githubusercontent.com/")
        for key in (
            "name",
            "administrators",
            "repositories",
            "vulnerability-reporting",
        ):
            assert data["project"][key], key
        repo = data["repository"]
        for key in ("url", "status", "core-team", "license", "security"):
            assert repo[key], key
        assert repo["license"]["expression"] == "Apache-2.0"
        assert repo["security"]["assessments"]["self"]["comment"]
        assert {tool["name"] for tool in repo["security"]["tools"]} >= {"gitleaks"}
        assert all("results" in tool for tool in repo["security"]["tools"])
        assert repo["release"]["distribution-points"][0]["uri"].endswith("/releases")

    @pytest.mark.regression
    def test_last_updated_follows_the_changelog(self, generated: Path) -> None:
        """The newest released CHANGELOG section stamps last-updated."""
        changelog = generated / "CHANGELOG.md"
        changelog.write_text(
            changelog.read_text(encoding="utf-8").replace(
                "## [Unreleased]", "## [Unreleased]\n\n## [1.0.0] - 2031-02-03", 1
            ),
            encoding="utf-8",
        )
        assert _run(generated, "repo/gen", "--check").returncode == 1
        assert _run(generated, "repo/gen").returncode == 0
        text = (generated / ".github/security-insights.yml").read_text(encoding="utf-8")
        assert 'last-updated: "2031-02-03"' in text

    @pytest.mark.sanity
    def test_codemeta_and_publiccode(self, generated: Path) -> None:
        """R24: both files carry the CITATION.cff title and license."""
        codemeta = json.loads((generated / "codemeta.json").read_text(encoding="utf-8"))
        assert codemeta["@context"] == "https://w3id.org/codemeta/3.0"
        assert codemeta["license"] == "https://spdx.org/licenses/Apache-2.0"
        assert codemeta["author"]
        publiccode = yaml.safe_load(
            (generated / "publiccode.yml").read_text(encoding="utf-8")
        )
        assert publiccode["publiccodeYmlVersion"] == "0.4"
        assert publiccode["legal"]["license"] == "Apache-2.0"
        description = publiccode["description"]["en"]
        assert len(description["shortDescription"]) <= 150
        assert len(description["longDescription"]) >= 150

    @pytest.mark.sanity
    def test_notice_lists_lockfile_components(self, generated: Path) -> None:
        """R15: third-party names from every lockfile, never the repo's own packages."""
        text = (generated / "NOTICE").read_text(encoding="utf-8")
        assert "Copyright" in text.split("Third-party components")[0]
        for name in ("httpx", "serde", "@biomejs/biome", "typescript"):
            assert f"  {name}\n" in text, name
        assert "  demo\n" not in text
        assert "  demo-core\n" not in text
        for crate in (generated / "crates").glob("*/NOTICE"):
            assert crate.read_text(encoding="utf-8") == text

    @pytest.mark.regression
    def test_notice_keeps_the_attribution(self, generated: Path) -> None:
        """Lines above the generated section survive a regeneration."""
        notice = generated / "NOTICE"
        head, tail = notice.read_text(encoding="utf-8").split("\nThird-party", 1)
        notice.write_text(head + "\nIncludes code from Example.\n\nThird-party" + tail)
        assert _run(generated, "repo/gen").returncode == 0
        assert "Includes code from Example." in notice.read_text(encoding="utf-8")


class TestCopilotStub:
    """R3: agents:gen writes .github/copilot-instructions.md for copilot."""

    @pytest.mark.sanity
    def test_stub(self, rendered: Path, tmp_path: Path) -> None:
        """The stub points at AGENTS.md and goes away with the provider."""
        copy = _copy(rendered, tmp_path)
        agents = tomllib.loads(
            (copy / ".config/agents.toml").read_text(encoding="utf-8")
        )
        if not agents.get("providers", {}).get("copilot"):
            pytest.skip("copilot provider is off")
        result = _run(copy, "agents/gen")
        assert result.returncode == 0, result.stderr
        stub = (copy / ".github/copilot-instructions.md").read_text(encoding="utf-8")
        assert "`AGENTS.md`" in stub
        assert "mise run check" in stub


class TestLlmsTxt:
    """R9: with Pages, docs:build keeps committed root copies that CI checks."""

    @pytest.mark.sanity
    def test_build_copies_and_ci_checks(self, rendered: Path) -> None:
        """The build copies both files; the docs build job fails on drift."""
        answers = _answers(rendered)
        if "docs" not in (rendered / ".config/blocks.toml").read_text(
            encoding="utf-8"
        ) or not answers.get("pages"):
            pytest.skip("no docs site on Pages")
        mise = (rendered / "mise.toml").read_text(encoding="utf-8")
        assert "for file in llms.txt llms-full.txt; do sed" in mise
        assert "/latest/|g" in mise
        workflows = "".join(
            path.read_text(encoding="utf-8")
            for path in (rendered / ".github/workflows").glob("*.yml")
        )
        assert "git status --porcelain -- llms.txt llms-full.txt" in workflows
        reuse = (rendered / "REUSE.toml").read_text(encoding="utf-8")
        assert '"llms-full.txt"' in reuse


class TestBaselinePage:
    """R1: the docs site maps every OSPS Baseline Level 1 and 2 control."""

    @pytest.mark.sanity
    def test_page(self, rendered: Path) -> None:
        """The page sits in the nav and names each control family."""
        page = rendered / "docs/project/security-baseline.md"
        if not (rendered / "zensical.toml").is_file():
            pytest.skip("docs block is off")
        text = page.read_text(encoding="utf-8")
        for family in ("AC", "BR", "DO", "GV", "LE", "QA", "SA", "VM"):
            assert f"OSPS-{family}-" in text, family
        assert '"project/security-baseline.md"' in (
            rendered / "zensical.toml"
        ).read_text(encoding="utf-8")
        security = (rendered / "SECURITY.md").read_text(encoding="utf-8")
        assert "## Threat Model" in security


class TestGithubDefaults:
    """R11: template-tools defaults renders the owner's .github repository."""

    @pytest.mark.smoke
    def test_render(self, tmp_path: Path) -> None:
        """Every community file renders, with no Jinja left and no funding."""
        out = render_defaults(tmp_path / "defaults")
        for path in (
            "README.md",
            "CODE_OF_CONDUCT.md",
            "CONTRIBUTING.md",
            "SECURITY.md",
            "SUPPORT.md",
            ".github/ISSUE_TEMPLATE/bug_report.yml",
            ".github/ISSUE_TEMPLATE/feature_request.yml",
            ".github/ISSUE_TEMPLATE/config.yml",
            "LICENSE",
            "LICENSES/CC-BY-SA-4.0.txt",
        ):
            text = (out / path).read_text(encoding="utf-8")
            assert "{{" not in text, path
            assert "{%" not in text, path
        assert not (out / ".github/FUNDING.yml").exists()
        for form in (out / ".github/ISSUE_TEMPLATE").glob("*.yml"):
            assert yaml.safe_load(form.read_text(encoding="utf-8")), form.name

    @pytest.mark.sanity
    def test_answers(self, tmp_path: Path) -> None:
        """Contacts and funding come from the answers."""
        out = render_defaults(
            tmp_path / "defaults",
            {
                "owner": "acme",
                "conduct_contact": "conduct@acme.example",
                "security_contact": "security@acme.example",
                "funding": "acme",
            },
        )
        assert "conduct@acme.example" in (out / "CODE_OF_CONDUCT.md").read_text()
        assert "security@acme.example" in (out / "SECURITY.md").read_text()
        assert "github: [acme]" in (out / ".github/FUNDING.yml").read_text()

    @pytest.mark.regression
    def test_same_covenant(self, tmp_path: Path) -> None:
        """The defaults use the template's Code of Conduct, bar the report line."""
        out = render_defaults(tmp_path / "defaults")
        render = render_example(
            "minimal", destination=tmp_path / "minimal", skip_tasks=True
        )

        def body(path: Path) -> list[str]:
            return [
                line
                for line in path.read_text(encoding="utf-8").strip().splitlines()
                if "To report a possible violation" not in line
            ]

        assert body(out / "CODE_OF_CONDUCT.md") == body(render / "CODE_OF_CONDUCT.md")
        assert (ROOT_DIR / ".config/defaults.yml").is_file()
