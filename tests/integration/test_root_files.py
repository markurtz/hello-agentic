# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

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
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest
import yaml

from hello_agentic.defaults import render_defaults
from hello_agentic.render import ROOT_DIR, render_example

pytestmark = pytest.mark.integration


def _answers(rendered: Path) -> dict[str, Any]:
    """The render's copier answers."""
    return yaml.safe_load(
        (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
    )


def _run(copy: Path, task: str, *args: str) -> subprocess.CompletedProcess[str]:
    """Run a standard-library file task with this interpreter."""
    return subprocess.run(
        [sys.executable, str(copy / ".config/mise/tasks" / task), *args],
        cwd=copy,
        check=False,
        capture_output=True,
        text=True,
        env={key: value for key, value in os.environ.items() if key != "VIRTUAL_ENV"}
        | {"MISE_TRUSTED_CONFIG_PATHS": str(copy), "PYTHONDONTWRITEBYTECODE": "1"},
        timeout=60,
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
        'source = { editable = "." }\n\n[[package]]\nname = "httpx2"\n'
        'version = "2.16.2"\nsource = { registry = "https://pypi.org/simple" }\n'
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


def _prepare_generated(src: Path, dest_parent: Path) -> Path:
    copy = _copy(src, dest_parent)
    for name, text in LOCKS.items():
        (copy / name).write_text(text, encoding="utf-8")
    result = _run(copy, "repo/gen")
    assert result.returncode == 0, result.stderr
    return copy


@pytest.fixture(scope="module")
def single_render(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """One polyglot render shared across mutating repo:gen logic tests."""
    return render_example(
        "polyglot",
        destination=tmp_path_factory.mktemp("root-single") / "polyglot",
        skip_tasks=True,
    )


@pytest.fixture(scope="module")
def generated(rendered: Path, tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A module-scoped copy of the render with sample lockfiles, after repo:gen."""
    return _prepare_generated(rendered, tmp_path_factory.mktemp("generated"))


@pytest.fixture
def generated_single(single_render: Path, tmp_path: Path) -> Path:
    """An isolated copy of the single polyglot render after repo:gen."""
    return _prepare_generated(single_render, tmp_path)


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
        """R18/G4: dev-only and test paths are left out of git archive tarballs."""
        attributes = (rendered / ".gitattributes").read_text(encoding="utf-8")
        for path in ("/.github", "/.agents", "/.devcontainer", "/.vscode"):
            assert f"{path} export-ignore" in attributes, path
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        for name in ("python", "rust", "web"):
            if name in blocks:
                folder = blocks[name]["folder"].lstrip("./")
                prefix = "" if folder in ("", ".") else f"{folder}/"
                assert f"/{prefix}tests export-ignore" in attributes
        if "web" in blocks:
            folder = blocks["web"]["folder"].lstrip("./")
            prefix = "" if folder in ("", ".") else f"{folder}/"
            assert f"/{prefix}e2e export-ignore" in attributes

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
        mise = (rendered / ".config/mise/config.toml").read_text(encoding="utf-8")
        assert "git config blame.ignoreRevsFile .git-blame-ignore-revs" in mise

    @pytest.mark.sanity
    def test_local_dx_files(self, rendered: Path) -> None:
        """T28: editorconfig, pre-commit, gitattributes and gitignore align cleanly."""
        editorconfig = (rendered / ".editorconfig").read_text(encoding="utf-8")
        assert "shell_variant = bash" in editorconfig
        assert "switch_case_indent = true" in editorconfig
        assert "agents/verify" in editorconfig
        assert "core/coverage-baseline" in editorconfig
        pre_commit = (rendered / ".pre-commit-config.yaml").read_text(encoding="utf-8")
        assert "--markdown-linebreak-ext=md" in pre_commit
        assert "without cloning the repo" not in pre_commit
        attributes = (rendered / ".gitattributes").read_text(encoding="utf-8")
        assert "*.py diff=python" in attributes
        assert ".config/mise/locks/** linguist-generated=true" in attributes
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        assert ("*.wasm binary" in attributes) == ("wasm" in blocks)
        assert (
            "crates/python-ext/python/**/*.pyi linguist-generated=true" in attributes
        ) == ("python-ext" in blocks)
        assert "\n*.pyi linguist-generated=true" not in attributes
        gitignore = (rendered / ".gitignore").read_text(encoding="utf-8")
        assert "/out/\n" in gitignore
        assert "\nout/\n" not in gitignore
        assert "\n\n\n# >>> hello-agentic:repo-gen" not in gitignore


class TestRoadmapAndAdopters:
    """R14: ROADMAP.md and ADOPTERS.md only behind the roadmap answer."""

    @pytest.mark.regression
    def test_off_by_default(self, rendered: Path) -> None:
        """Without the answer neither file nor page renders."""
        if _answers(rendered).get("roadmap"):
            pytest.skip("a matrix case turned roadmap on")
        assert not (rendered / "ROADMAP.md").exists()
        assert not (rendered / "ADOPTERS.md").exists()
        assert not (rendered / "docs/project/adopters.md").exists()

    @pytest.mark.sanity
    def test_on(self, tmp_path: Path) -> None:
        """With it, both root files render and the docs pages include them."""
        render = render_example(
            "python",
            destination=tmp_path / "python",
            skip_tasks=True,
            overrides={"roadmap": True},
        )
        roadmap_text = (render / "ROADMAP.md").read_text(encoding="utf-8")
        assert "## Next" in roadmap_text
        assert "feature_request.yml" in roadmap_text
        adopters_text = (render / "ADOPTERS.md").read_text(encoding="utf-8")
        assert "| Name |" in adopters_text
        assert "Contact column is optional" in adopters_text
        for page, root in (
            ("project/roadmap.md", "ROADMAP.md"),
            ("project/adopters.md", "ADOPTERS.md"),
        ):
            text = (render / "docs" / page).read_text(encoding="utf-8")
            assert f'include_root("{root}"' in text
        nav = (render / "zensical.toml").read_text(encoding="utf-8")
        assert '"project/adopters.md"' in nav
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
        assert data["header"]["last-updated"]
        assert data["header"]["last-reviewed"]
        for key in (
            "name",
            "administrators",
            "repositories",
            "vulnerability-reporting",
        ):
            assert data["project"][key], key
        assert data["project"]["vulnerability-reporting"]["policy"].endswith(
            "/.github/SECURITY.md"
        )
        if (generated / "docs/project/architecture.md").is_file():
            design = data["project"]["documentation"]["design"]
            assert design.endswith(
                ("project/architecture/", "/docs/project/architecture.md")
            )
        repo = data["repository"]
        for key in ("url", "status", "core-team", "license", "security"):
            assert repo[key], key
        assert repo["license"]["expression"] == "Apache-2.0"
        assert repo["documentation"]["dependency-management-policy"].endswith(
            "/DEVELOPING.md#dependency-policy"
        )
        assert repo["security"]["assessments"]["self"]["comment"]
        valid_types = {"SAST", "SCA", "secret", "container", "fuzzing", "other"}
        tools = repo["security"]["tools"]
        assert all(tool["type"] in valid_types for tool in tools)
        mise_config = (generated / ".config/mise/config.toml").read_text(
            encoding="utf-8"
        )
        expected_tools = {
            "gitleaks",
            "mise audit",
            "osv-scanner",
            "trivy",
            "zizmor",
            "CodeQL",
            "OpenSSF Scorecard",
        }
        if (generated / ".config/deny.toml").is_file():
            expected_tools.add("cargo-deny")
        if 'tasks."oci:security"' in mise_config:
            expected_tools.add("trivy-container")
        if 'tasks."rust:fuzz"' in mise_config:
            expected_tools.add("cargo-fuzz")
        assert {tool["name"] for tool in tools} >= expected_tools
        assert all("results" in tool for tool in tools)
        assert repo["release"]["distribution-points"][0]["uri"].endswith("/releases")

    @pytest.mark.regression
    def test_last_updated_follows_the_changelog(self, generated_single: Path) -> None:
        """The newest released CHANGELOG section stamps last-updated."""
        changelog = generated_single / "CHANGELOG.md"
        changelog.write_text(
            changelog.read_text(encoding="utf-8").replace(
                "## [Unreleased]", "## [Unreleased]\n\n## [1.0.0] - 2031-02-03", 1
            ),
            encoding="utf-8",
        )
        assert _run(generated_single, "repo/gen", "--check").returncode == 1
        assert _run(generated_single, "repo/gen").returncode == 0
        text = (generated_single / ".github/security-insights.yml").read_text(
            encoding="utf-8"
        )
        assert 'last-updated: "2031-02-03"' in text

    @pytest.mark.regression
    def test_last_reviewed_follows_community_toml(self, generated_single: Path) -> None:
        """[security] reviewed drives header.last-reviewed and SECURITY.md."""
        comm = generated_single / ".config/community.toml"
        comm.write_text(
            re.sub(
                r"(?m)^reviewed = \d+",
                'reviewed = "2027-02-14"',
                comm.read_text(encoding="utf-8"),
                count=1,
            ),
            encoding="utf-8",
        )
        assert _run(generated_single, "repo/gen").returncode == 0
        si = (generated_single / ".github/security-insights.yml").read_text(
            encoding="utf-8"
        )
        sec = (generated_single / ".github/SECURITY.md").read_text(encoding="utf-8")
        assert 'last-reviewed: "2027-02-14"' in si
        assert "last reviewed on 2027-02-14" in sec

    @pytest.mark.sanity
    def test_codemeta_and_publiccode(self, generated: Path) -> None:
        """R24: both files carry the CITATION.cff title and license."""
        codemeta = json.loads((generated / "codemeta.json").read_text(encoding="utf-8"))
        assert codemeta["@context"] == "https://w3id.org/codemeta/4.0"
        assert codemeta["license"] == "https://spdx.org/licenses/Apache-2.0"
        assert codemeta["author"]
        publiccode = yaml.safe_load(
            (generated / "publiccode.yml").read_text(encoding="utf-8")
        )
        assert publiccode["publiccodeYmlVersion"] == "0"
        assert publiccode["legal"]["license"] == "Apache-2.0"
        if (generated / "apps/desktop").is_dir():
            assert publiccode["softwareType"] == "standalone/desktop"
            assert publiccode["platforms"] == ["web", "linux", "mac", "windows"]
        description = publiccode["description"]["en"]
        assert len(description["shortDescription"]) <= 150
        assert len(description["longDescription"]) >= 150

    @pytest.mark.regression
    def test_citation_cff_valid_yaml(self, rendered: Path) -> None:
        """CITATION.cff parses cleanly as CFF 1.2.0 YAML with required keys."""
        cff = yaml.safe_load((rendered / "CITATION.cff").read_text(encoding="utf-8"))
        assert isinstance(cff, dict)
        assert cff["cff-version"] == "1.2.0"
        assert cff["title"]
        assert cff["message"]
        assert isinstance(cff["authors"], list)
        assert cff["authors"]

    @pytest.mark.sanity
    def test_notice_stays_minimal_and_propagates_copies(self, generated: Path) -> None:
        """Apache-2.0 NOTICE stays minimal (no lockfile dump) and copies propagate."""
        notice = generated / "NOTICE"
        text = notice.read_text(encoding="utf-8")
        assert "Copyright" in text
        assert "Third-party components" not in text
        for folder in (
            *(p.parent for p in (generated / "crates").glob("*/Cargo.toml")),
            *(p.parent for p in (generated / "packages").glob("*/pyproject.toml")),
            *(p.parent for p in (generated / "apps").glob("*/pyproject.toml")),
        ):
            assert (folder / "LICENSE").read_text(encoding="utf-8") == (
                generated / "LICENSE"
            ).read_text(encoding="utf-8")
            assert (folder / "NOTICE").read_text(encoding="utf-8") == text

    @pytest.mark.regression
    def test_notice_preserves_hand_edits_across_repo_gen(
        self, generated_single: Path
    ) -> None:
        """repo:gen leaves human-maintained NOTICE content untouched."""
        notice = generated_single / "NOTICE"
        original = notice.read_text(encoding="utf-8")
        notice.write_text(
            original + "\nIncludes code from Example.\n", encoding="utf-8"
        )
        assert _run(generated_single, "repo/gen").returncode == 0
        updated = notice.read_text(encoding="utf-8")
        assert "Includes code from Example." in updated
        assert "Third-party components" not in updated

    @pytest.mark.regression
    def test_npm_secrets_use_trusted_publisher(self, generated: Path) -> None:
        """SECRETS.md lists npm Trusted Publisher when npm publishing is enabled."""
        answers = _answers(generated)
        if "npm" not in answers.get("registries", []) or answers.get(
            "npm_dry_run", False
        ):
            pytest.skip("non-dry-run npm publishing is not enabled")
        secrets = (generated / ".github/SECRETS.md").read_text(encoding="utf-8")
        assert "Trusted Publisher" in secrets
        assert "--allow-stage-publish" not in secrets


class TestUniversalAgentsMd:
    """Every provider reads AGENTS.md natively or via config without root shims."""

    @pytest.mark.sanity
    def test_no_shims_and_gemini_context(self, rendered: Path, tmp_path: Path) -> None:
        """agents:gen omits root shims and sets Gemini context.fileName."""
        copy = _copy(rendered, tmp_path)
        agents = tomllib.loads(
            (copy / ".config/agents.toml").read_text(encoding="utf-8")
        )
        result = _run(copy, "agents/gen")
        assert result.returncode == 0, result.stderr
        assert (copy / "AGENTS.md").is_file()
        assert not (copy / "CLAUDE.md").exists()
        assert not (copy / "GEMINI.md").exists()
        assert not (copy / ".github/copilot-instructions.md").exists()
        if agents.get("providers", {}).get("gemini"):
            settings = json.loads(
                (copy / ".gemini/settings.json").read_text(encoding="utf-8")
            )
            assert settings["context"]["fileName"] == ["AGENTS.md", "GEMINI.md"]

    @pytest.mark.regression
    def test_agnix_excludes_concepts_without_disabled_rules(
        self, rendered: Path
    ) -> None:
        """agnix skips concept/agent docs while keeping all lint rules enabled."""
        config = tomllib.loads(
            (rendered / ".config/agnix.toml").read_text(encoding="utf-8")
        )
        assert "docs/concepts/**" in config.get("exclude", [])
        assert "docs/project/agents/**" in config.get("exclude", [])
        assert not config.get("rules", {}).get("disabled_rules")

    @pytest.mark.regression
    def test_gitleaks_gitattributes_and_developing_cadence(
        self, rendered: Path
    ) -> None:
        """gitleaks skips no .env.example; provider configs and PR cadence match."""
        gitleaks = tomllib.loads(
            (rendered / ".config/gitleaks.toml").read_text(encoding="utf-8")
        )
        allow_paths = [
            p
            for entry in gitleaks.get("allowlists", [])
            for p in entry.get("paths", [])
        ]
        assert not any("env" in p for p in allow_paths)
        attrs = (rendered / ".gitattributes").read_text(encoding="utf-8")
        for cfg in (".claude/settings.json", ".mcp.json", ".agents/hooks.json"):
            assert f"{cfg} linguist-generated=true" not in attrs
        precommit = (rendered / ".pre-commit-config.yaml").read_text(encoding="utf-8")
        assert "LICENSES/" in precommit
        developing = (rendered / "DEVELOPING.md").read_text(encoding="utf-8")
        assert "TEST_CADENCE=pr" in developing
        agents_toml = tomllib.loads(
            (rendered / ".config/agents.toml").read_text(encoding="utf-8")
        )
        assert agents_toml["permissions"]["ask_tasks"] == []
        assert "**/.cargo/**" in agents_toml["protected"]["paths"]
        assert ".vscode/**" in agents_toml["protected"]["paths"]


class TestLlmsTxt:
    """R9: with Pages, docs:build keeps llms.txt and .md sidecars in site/ only."""

    @pytest.mark.sanity
    def test_site_only_and_version_retention(self, rendered: Path) -> None:
        """Site-only llms.txt on Pages without root copies, keeping *.md."""
        answers = _answers(rendered)
        if "docs" not in (rendered / ".config/blocks.toml").read_text(
            encoding="utf-8"
        ) or not answers.get("pages"):
            pytest.skip("no docs site on Pages")
        mise = (rendered / ".config/mise/config.toml").read_text(encoding="utf-8")
        assert "--strict" in mise
        assert "for file in llms.txt" not in mise
        assert "docs: keep llms.txt on latest and dev only" not in mise
        workflows = "".join(
            path.read_text(encoding="utf-8")
            for path in (rendered / ".github/workflows").glob("*.yml")
        )
        assert "git status --porcelain -- llms.txt" not in workflows
        reuse = (rendered / "REUSE.toml").read_text(encoding="utf-8")
        assert '"llms.txt"' not in reuse
        assert '"llms-full.txt"' not in reuse
        attrs = (rendered / ".gitattributes").read_text(encoding="utf-8")
        assert "llms.txt linguist-generated" not in attrs
        assert "llms-full.txt linguist-generated" not in attrs


class TestBaselinePage:
    """R1: the docs site maps every OSPS Baseline Level 1, 2 and 3 control."""

    @pytest.mark.sanity
    def test_page(self, rendered: Path) -> None:
        """The page sits in the nav and names each control family and level."""
        page = rendered / "docs/project/security-baseline.md"
        if not (rendered / "zensical.toml").is_file():
            pytest.skip("docs block is off")
        text = page.read_text(encoding="utf-8")
        assert "v2026.08.28" in text
        assert "| Control | Level | What meets it |" in text
        assert "Third-party components" not in text
        assert "THIRD_PARTY_LICENSES.txt" in text
        for tier in ("| L1 |", "| L2 |", "| L3 |"):
            assert tier in text, tier
        for family in ("AC", "BR", "DO", "GV", "LE", "QA", "SA", "VM"):
            assert f"OSPS-{family}-" in text, family
        assert '"project/security-baseline.md"' in (
            rendered / "zensical.toml"
        ).read_text(encoding="utf-8")
        security = (rendered / ".github/SECURITY.md").read_text(encoding="utf-8")
        assert "## Threat Model" in security


class TestGithubDefaults:
    """R11: hello-agentic defaults renders the owner's .github repository."""

    @pytest.mark.smoke
    def test_render(self, tmp_path: Path) -> None:
        """Every community file renders, with no Jinja left and no funding."""
        out = render_defaults(tmp_path / "defaults")
        for path in (
            "README.md",
            "REUSE.toml",
            "ACCESSIBILITY.md",
            "CODE_OF_CONDUCT.md",
            "CONTRIBUTING.md",
            "SECURITY.md",
            "SUPPORT.md",
            ".github/PULL_REQUEST_TEMPLATE.md",
            ".github/VULNERABILITY_REPORT.yml",
            ".github/ISSUE_TEMPLATE/bug_report.yml",
            ".github/ISSUE_TEMPLATE/feature_request.yml",
            ".github/ISSUE_TEMPLATE/config.yml",
            "LICENSE",
            "LICENSES/CC-BY-SA-4.0.txt",
        ):
            text = (out / path).read_text(encoding="utf-8")
            assert "{{" not in text, path
            assert "{%" not in text, path
        readme = (out / "README.md").read_text(encoding="utf-8")
        assert "public or private" in readme
        assert "and the issue forms." in readme
        pr_template = (out / ".github/PULL_REQUEST_TEMPLATE.md").read_text(
            encoding="utf-8"
        )
        assert pr_template.startswith("## Description\n")
        for forbidden in ("SPDX-", "Do not edit", "Generated by"):
            assert forbidden not in pr_template
        assert "where required by the repository" in pr_template
        for doc in ("CONTRIBUTING.md", "SECURITY.md", "SUPPORT.md"):
            assert "Generated by `hello-agentic defaults`" in (out / doc).read_text(
                encoding="utf-8"
            ), doc
        assert not (out / ".github/FUNDING.yml").exists()
        assert not (out / "profile/README.md").exists()
        assert not (out / ".github/DISCUSSION_TEMPLATE/q-and-a.yml").exists()
        bug_form = yaml.safe_load(
            (out / ".github/ISSUE_TEMPLATE/bug_report.yml").read_text(encoding="utf-8")
        )
        assert bug_form["labels"] == ["bug"]
        assert "SECURITY.md" in bug_form["body"][0]["attributes"]["value"]
        bug_fields = {item["id"]: item for item in bug_form["body"] if "id" in item}
        assert bug_fields["logs"]["validations"]["required"] is False
        assert bug_fields["screenshots"]["validations"]["required"] is False
        feat_form = yaml.safe_load(
            (out / ".github/ISSUE_TEMPLATE/feature_request.yml").read_text(
                encoding="utf-8"
            )
        )
        assert feat_form["labels"] == ["enhancement"]
        pvr = yaml.safe_load(
            (out / ".github/VULNERABILITY_REPORT.yml").read_text(encoding="utf-8")
        )
        pvr_fields = {item["id"]: item for item in pvr["body"] if "id" in item}
        assert pvr_fields["details"]["validations"]["min_length"] == 150
        assert pvr_fields["ai_assistance"]["validations"]["required"] is True
        assert any(
            opt.get("required") is True
            for opt in pvr_fields["reproducer_verified"]["attributes"]["options"]
        )
        for form in (out / ".github/ISSUE_TEMPLATE").glob("*.yml"):
            assert yaml.safe_load(form.read_text(encoding="utf-8")), form.name
        subprocess.run(["git", "init", "--quiet", str(out)], check=True, timeout=60)
        reuse_res = subprocess.run(
            ["reuse", "--root", str(out), "lint"],
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        assert reuse_res.returncode == 0, reuse_res.stdout + reuse_res.stderr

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
        assert "conduct@acme.example" in (out / "CODE_OF_CONDUCT.md").read_text(
            encoding="utf-8"
        )
        assert "security@acme.example" in (out / "SECURITY.md").read_text(
            encoding="utf-8"
        )
        assert "github: [acme]" in (out / ".github/FUNDING.yml").read_text(
            encoding="utf-8"
        )

    @pytest.mark.sanity
    def test_org_defaults(self, tmp_path: Path) -> None:
        """is_org renders profile/README.md and q-and-a.yml cleanly."""
        out = render_defaults(
            tmp_path / "org-defaults",
            {"owner": "acme", "is_org": True},
        )
        for path in (
            "profile/README.md",
            ".github/DISCUSSION_TEMPLATE/q-and-a.yml",
        ):
            text = (out / path).read_text(encoding="utf-8")
            assert "{{" not in text, path
            assert "{%" not in text, path
            assert "acme" in text, path
        form = yaml.safe_load(
            (out / ".github/DISCUSSION_TEMPLATE/q-and-a.yml").read_text(
                encoding="utf-8"
            )
        )
        assert "name" not in form
        assert "description" not in form
        assert form["body"]
        subprocess.run(["git", "init", "--quiet", str(out)], check=True, timeout=60)
        reuse_res = subprocess.run(
            ["reuse", "--root", str(out), "lint"],
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        assert reuse_res.returncode == 0, reuse_res.stdout + reuse_res.stderr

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
                and "hello-agentic:conduct" not in line
            ]

        assert body(out / "CODE_OF_CONDUCT.md") == body(
            render / ".github/CODE_OF_CONDUCT.md"
        )
        assert (ROOT_DIR / ".config/defaults.yml").is_file()
