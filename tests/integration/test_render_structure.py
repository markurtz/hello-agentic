# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""Integration tests: structural checks on every example render (A4.10)."""

from __future__ import annotations

import ast
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tomllib
import warnings
from pathlib import Path
from typing import Any
from xml.parsers import expat

import pytest
import yaml

from extensions import fmt, versions
from hello_agentic.render import (
    EXAMPLES_DIR,
    readme_module,
    readme_text,
    render_example,
)
from hello_agentic.snapshots import SNAPSHOTS_DIR, compare_snapshot

pytestmark = pytest.mark.integration

# Built at runtime so reuse does not read this file's own literal as a tag.
SPDX_LICENSE_TAG = "-".join(("SPDX", "License", "Identifier")) + ": Apache-2.0"


def _files(root: Path, *suffixes: str) -> list[Path]:
    return [
        path for path in root.rglob("*") if path.is_file() and path.suffix in suffixes
    ]


def _folder(rendered: Path, block: str) -> Path:
    """Return a block's folder in a render, from the rendered .config/blocks.toml."""
    blocks = tomllib.loads(
        (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
    )
    return rendered / blocks[block]["folder"]


def _prefix(rendered: Path, block: str) -> str:
    """Return a block's folder as a path prefix: ``""`` at the root, else ``"dir/"``."""
    folder = _folder(rendered, block).relative_to(rendered).as_posix()
    return "" if folder == "." else f"{folder}/"


class TestRenderedFiles:
    """Every rendered file is fully rendered and parses."""

    @pytest.mark.smoke
    def test_no_jinja_leftovers(self, rendered: Path) -> None:
        """No .jinja suffix or unrendered condition survives in a path."""
        leftovers = [
            path
            for path in rendered.rglob("*")
            if path.suffix == ".jinja" or "{%" in path.name
        ]
        assert not leftovers

    @pytest.mark.regression
    def test_file_tasks_are_executable(self, rendered: Path) -> None:
        """mise only lists a file task whose file is executable."""
        tasks = [
            path
            for path in (rendered / ".config/mise/tasks").rglob("*")
            if path.is_file() and path.read_bytes().startswith(b"#!")
        ]
        assert tasks
        assert [path for path in tasks if not path.stat().st_mode & 0o111] == []

    @pytest.mark.sanity
    def test_toml_parses(self, rendered: Path) -> None:
        """Every TOML file parses."""
        for path in _files(rendered, ".toml"):
            tomllib.loads(path.read_text(encoding="utf-8"))

    @pytest.mark.sanity
    def test_yaml_parses(self, rendered: Path) -> None:
        """Every YAML file parses."""
        for path in _files(rendered, ".yml", ".yaml"):
            list(yaml.safe_load_all(path.read_text(encoding="utf-8")))

    @pytest.mark.sanity
    def test_json_parses(self, rendered: Path) -> None:
        """Every JSON file parses."""
        for path in _files(rendered, ".json"):
            json.loads(path.read_text(encoding="utf-8"))

    @pytest.mark.regression
    def test_managed_headers_omit_volatile_versions(self, rendered: Path) -> None:
        """Managed headers point to .copier-answers.yml with no versions or dates."""
        binary = {
            ".png",
            ".jpg",
            ".jpeg",
            ".gif",
            ".ico",
            ".icns",
            ".webp",
            ".pdf",
            ".woff",
            ".woff2",
            ".zip",
            ".gz",
        }
        version_or_date = re.compile(r"\bv?\d+\.\d+\.\d+\b|\b20\d{2}-\d{2}-\d{2}\b")
        for path in rendered.rglob("*"):
            if (
                not path.is_file()
                or ".git" in path.parts
                or path.suffix.lower() in binary
            ):
                continue
            head = path.read_text(encoding="utf-8", errors="ignore").splitlines()[:12]
            for line in head:
                if "Managed by markurtz/hello-agentic" not in line:
                    continue
                rel = path.relative_to(rendered).as_posix()
                assert "(version in .copier-answers.yml)" in line, rel
                assert not version_or_date.search(line), f"{rel}: {line}"


class TestReadmeStandard:
    """README.md and the package READMEs follow the README standard."""

    REGIONS = (
        "header",
        "badges",
        "links",
        "docs",
        "contributing",
        "support",
        "license",
    )

    @pytest.mark.sanity
    def test_regions_filled_and_current(self, rendered: Path) -> None:
        """Every region is marked, the fixed ones are filled, and gen keeps them."""
        module = readme_module(rendered)
        assert module is not None
        readme = (rendered / "README.md").read_text(encoding="utf-8")
        for region in module.REGIONS:
            assert f"<!-- >>> hello-agentic:{region} -->" in readme, region
        for region in self.REGIONS:
            start = readme.index(f"<!-- >>> hello-agentic:{region} -->\n")
            assert not readme[start:].split("\n", 2)[1].startswith("<!-- <<<"), region
        assert readme_text(module, rendered) == readme
        assert "Open Issues" not in readme
        assert "Component Architecture" not in readme

    @pytest.mark.sanity
    def test_checks_pass(self, rendered: Path) -> None:
        """core:readme finds nothing: publish-safe links, tagline parity, budget."""
        module = readme_module(rendered)
        assert module is not None
        assert module.check(rendered) == ([], [])

    @pytest.mark.regression
    def test_best_practices_answer(self, rendered: Path) -> None:
        """bestpractices_id reaches .config/readme.toml."""
        config = tomllib.loads(
            (rendered / ".config/readme.toml").read_text(encoding="utf-8")
        )
        assert config["readme"]["bestpractices_id"] == ""


class TestBlockWiring:
    """Blocks are wired consistently through blocks.toml, pins and tasks."""

    @pytest.mark.smoke
    def test_blocks_toml_and_pins(self, rendered: Path) -> None:
        """blocks.toml starts with core and every block has a pin file."""
        enabled = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        assert next(iter(enabled)) == "core"
        pins = {path.name for path in (rendered / ".config/mise/conf.d").iterdir()}
        assert pins == {f"{name}.toml" for name in enabled}

    @pytest.mark.regression
    def test_no_nameless_files(self, rendered: Path) -> None:
        """A conditional file name never renders to a bare extension such as .toml."""
        bare = {".toml", ".yml", ".yaml", ".json", ".md", ".py", ".sh", ".txt"}
        nameless = [
            path.relative_to(rendered).as_posix()
            for path in rendered.rglob("*")
            if path.name in bare and ".git" not in path.parts
        ]
        assert nameless == []

    @pytest.mark.regression
    def test_no_spec_references(self, rendered: Path) -> None:
        """No rendered file cites the generator's internal decision IDs or phases."""
        pattern = re.compile(r"\b[ADEMRSW][0-9]{1,2}(?:\.[0-9]+)?\b|\b[Pp]hase [0-9]\b")
        leaks = [
            f"{path.relative_to(rendered).as_posix()}: {match.group()}"
            for path in rendered.rglob("*")
            if path.is_file()
            and ".git" not in path.parts
            and not path.name.endswith((".lock", ".lock.yml", "-lock.yaml"))
            and path.suffix not in {".png", ".ico", ".icns", ".woff2"}
            for match in [
                pattern.search(path.read_text(encoding="utf-8", errors="ignore"))
            ]
            if match
        ]
        assert leaks == []

    @pytest.mark.sanity
    def test_every_declared_verb_has_a_task(self, rendered: Path) -> None:
        """Every verb a block declares exists as a mise task (A4.10 lint check)."""
        enabled = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        mise = tomllib.loads(
            (rendered / ".config/mise/config.toml").read_text(encoding="utf-8")
        )
        tasks_dir = rendered / ".config/mise/tasks"
        file_tasks = (
            {
                ":".join(path.relative_to(tasks_dir).parts)
                for path in tasks_dir.rglob("*")
                if path.is_file() and not path.name.startswith("_")
            }
            if tasks_dir.is_dir()
            else set()
        )
        known = set(mise.get("tasks", {})) | file_tasks
        missing = [
            f"{name}:{verb}"
            for name, info in enabled.items()
            for verb in info["verbs"]
            if f"{name}:{verb}" not in known
        ]
        assert not missing, f"blocks declare verbs with no task: {missing}"

    @pytest.mark.regression
    def test_docs_only_when_enabled(self, rendered: Path) -> None:
        """Docs block files appear only when the docs block is on."""
        enabled = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        assert (rendered / ".config/mise/conf.d/docs.toml").exists() == (
            "docs" in enabled
        )


class TestLicensing:
    """Every render is REUSE compliant with the rendered project's own notices."""

    @pytest.mark.smoke
    def test_legal_files(self, rendered: Path) -> None:
        """LICENSE, LICENSES/Apache-2.0.txt, NOTICE and REUSE.toml render."""
        for name in ("LICENSE", "LICENSES/Apache-2.0.txt", "NOTICE", "REUSE.toml"):
            assert (rendered / name).is_file(), name

    @pytest.mark.sanity
    def test_reuse_lint(self, rendered: Path, tmp_path: Path) -> None:
        """reuse lint passes on a git copy of the render."""
        copy = tmp_path / rendered.name
        shutil.copytree(rendered, copy, symlinks=True)
        subprocess.run(["git", "init", "--quiet", str(copy)], check=True, timeout=60)
        result = subprocess.run(
            ["reuse", "--root", str(copy), "lint"],
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        assert result.returncode == 0, result.stdout

    @pytest.mark.regression
    def test_headers_name_the_project(self, rendered: Path) -> None:
        """Rendered SPDX headers credit the rendered project, not the generator."""
        header = (
            (rendered / ".config/mise/config.toml")
            .read_text(encoding="utf-8")
            .splitlines()[:2]
        )
        assert header[0].endswith("Apache-2.0")
        assert header[0].startswith("# SPDX-License-Identifier")
        assert "markurtz/hello-agentic project" not in header[1]

    @pytest.mark.regression
    def test_reuse_precedence_is_closest(self, rendered: Path) -> None:
        """REUSE.toml uses closest precedence so per-file headers keep priority."""
        reuse = tomllib.loads((rendered / "REUSE.toml").read_text(encoding="utf-8"))
        annotations = reuse.get("annotations", [])
        assert annotations
        assert annotations[0].get("precedence") == "closest"


class TestCoreBlock:
    """The core block renders its community files, tool configs and tasks (A1.3)."""

    COMMUNITY_FILES = (
        "README.md",
        "CHANGELOG.md",
        "CITATION.cff",
        ".github/CODE_OF_CONDUCT.md",
        ".github/CONTRIBUTING.md",
        "DEVELOPING.md",
        ".github/SECURITY.md",
        ".github/SUPPORT.md",
        "GOVERNANCE.md",
        "MAINTAINERS.md",
        ".github/AI_POLICY.md",
        ".github/ACCESSIBILITY.md",
    )
    TOOL_CONFIGS = (
        "agnix.toml",
        "gitleaks.toml",
        "jactionlint.yaml",
        "lychee.toml",
        "osv-scanner.toml",
        "oxfmtrc.json",
        "rumdl.toml",
        "tombi.toml",
        "trivy.yaml",
        "typos.toml",
        "yamlfmt.yaml",
        "yamllint.yaml",
        "zizmor.yml",
    )

    @pytest.mark.smoke
    def test_community_files(self, rendered: Path) -> None:
        """Every community and policy file renders with its SPDX header."""
        for name in self.COMMUNITY_FILES:
            text = (rendered / name).read_text(encoding="utf-8")
            # The Contributor Covenant keeps its own license (CC-BY-SA-4.0).
            tag = (
                SPDX_LICENSE_TAG.replace("Apache-2.0", "CC-BY-SA-4.0")
                if name.endswith("CODE_OF_CONDUCT.md")
                else SPDX_LICENSE_TAG
            )
            assert tag in text, name

    @pytest.mark.smoke
    def test_tool_configs(self, rendered: Path) -> None:
        """Every core tool config renders under .config/."""
        for name in self.TOOL_CONFIGS:
            assert (rendered / ".config" / name).is_file(), name
        assert (rendered / ".config/mise/conf.d/core.toml").is_file()
        assert not (rendered / "mise.toml").exists()
        assert not (rendered / ".mise").exists()
        assert (rendered / ".pre-commit-config.yaml").is_file()
        assert not (rendered / ".config/.pre-commit-config.yaml").exists()

    @pytest.mark.sanity
    def test_file_tasks_are_executable(self, rendered: Path) -> None:
        """Core file tasks keep their executable bit; the sourced helper does not."""
        tasks = rendered / ".config/mise/tasks/core"
        for name in ("format", "lint", "security", "test-int"):
            assert (tasks / name).stat().st_mode & 0o111, name
            assert (tasks / name).read_text(encoding="utf-8").startswith("#!")
        assert not (tasks / "_lib.sh").stat().st_mode & 0o111
        others = rendered / ".config/mise/tasks"
        for name in (
            "release/verify",
            "release/build",
            "release/publish",
            "release/pr",
            "repo/pr",
            "hello-agentic/update",
        ):
            assert (others / name).stat().st_mode & 0o111, name

    @pytest.mark.sanity
    def test_issue_forms(self, rendered: Path) -> None:
        """Bug, feature and agent-task forms carry a name, description and body."""
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        forms = rendered / ".github/ISSUE_TEMPLATE"
        for name in ("bug_report.yml", "feature_request.yml"):
            form = yaml.safe_load((forms / name).read_text(encoding="utf-8"))
            assert {"name", "description", "body"} <= form.keys(), name
        bug = yaml.safe_load((forms / "bug_report.yml").read_text(encoding="utf-8"))
        bug_fields = {item["id"]: item for item in bug["body"] if "id" in item}
        assert bug_fields["logs"]["attributes"]["render"] == "shell"
        assert bug_fields["screenshots"]["type"] == "textarea"
        assert "render" not in bug_fields["screenshots"]["attributes"]
        agent_task = forms / "agent-task.yml"
        if "form" in answers.get("agent_intake", []):
            form = yaml.safe_load(agent_task.read_text(encoding="utf-8"))
            assert {"name", "description", "body"} <= form.keys()
        else:
            assert not agent_task.exists()
        config = yaml.safe_load((forms / "config.yml").read_text(encoding="utf-8"))
        assert config["blank_issues_enabled"] is False
        pr_template = (rendered / ".github/PULL_REQUEST_TEMPLATE.md").read_text(
            encoding="utf-8"
        )
        assert pr_template.startswith("<!--\nThanks for contributing")
        assert SPDX_LICENSE_TAG not in pr_template
        assert ".github/PULL_REQUEST_TEMPLATE.md" in (
            rendered / "REUSE.toml"
        ).read_text(encoding="utf-8")

    @pytest.mark.regression
    def test_agent_task_form_gated_by_intake(self, tmp_path: Path) -> None:
        """agent_intake gates agent-task.yml and chooses the right CI trigger text."""
        no_form = render_example(
            "general",
            destination=tmp_path / "no-form",
            skip_tasks=True,
            overrides={"agent_intake": ["local"]},
        )
        assert not (no_form / ".github/ISSUE_TEMPLATE/agent-task.yml").exists()
        assert "Agent Task" not in (no_form / ".github/CONTRIBUTING.md").read_text(
            encoding="utf-8"
        )
        assert "Agent Task" not in (no_form / ".github/SUPPORT.md").read_text(
            encoding="utf-8"
        )

        mention_only = render_example(
            "general",
            destination=tmp_path / "mention-only",
            skip_tasks=True,
            overrides={"agent_intake": ["form", "mention"]},
        )
        form_text = (mention_only / ".github/ISSUE_TEMPLATE/agent-task.yml").read_text(
            encoding="utf-8"
        )
        assert "`/agent`" in form_text
        assert "agent:ready" not in form_text

    @pytest.mark.regression
    def test_questions_have_a_home(self, rendered: Path) -> None:
        """Without Discussions, SUPPORT.md sends questions to a real Question form."""
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        question = rendered / ".github/ISSUE_TEMPLATE/question.yml"
        support = (rendered / ".github/SUPPORT.md").read_text(encoding="utf-8")
        if answers.get("github_discussions"):
            assert not question.exists()
            assert "/discussions/new" in support
        else:
            form = yaml.safe_load(question.read_text(encoding="utf-8"))
            assert form["labels"] == ["type:question"]
            assert "/issues/new?template=question.yml" in support

    @pytest.mark.sanity
    def test_editor_settings_merge_blocks(self, rendered: Path) -> None:
        """VS Code and devcontainer recommend the same extensions and hooks."""
        extensions = json.loads(
            (rendered / ".vscode/extensions.json").read_text(encoding="utf-8")
        )["recommendations"]
        settings = json.loads(
            (rendered / ".vscode/settings.json").read_text(encoding="utf-8")
        )
        devcontainer = json.loads(
            (rendered / ".devcontainer/devcontainer.json").read_text(encoding="utf-8")
        )
        assert "hverlin.mise-vscode" in extensions
        assert devcontainer["customizations"]["vscode"]["extensions"] == extensions
        assert (
            devcontainer["image"] == "mcr.microsoft.com/devcontainers/base:ubuntu-26.04"
        )
        assert devcontainer["updateContentCommand"] == "mise run setup"
        assert "postCreateCommand" not in devcontainer
        assert settings["[markdown]"]["files.trimTrailingWhitespace"] is False
        blocks = set(
            tomllib.loads(
                (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
            )
        )
        if "rust" in blocks:
            assert "ghcr.io/devcontainers/features/rust:1" in devcontainer["features"]
        else:
            assert (
                "ghcr.io/devcontainers/features/rust:1" not in devcontainer["features"]
            )
        if blocks & {"oci", "db"}:
            assert (
                "ghcr.io/devcontainers/features/docker-outside-of-docker:1"
                in devcontainer["features"]
            )
        else:
            assert (
                "ghcr.io/devcontainers/features/docker-outside-of-docker:1"
                not in devcontainer["features"]
            )
        if "notebooks" in blocks:
            assert "marimo-team.vscode-marimo" in extensions
        else:
            assert "marimo-team.vscode-marimo" not in extensions
        assert ("**/.venv" in settings.get("files.exclude", {})) == ("python" in blocks)
        assert ("site" in settings.get("search.exclude", {})) == ("docs" in blocks)
        if "python" in blocks:
            assert (
                settings["python.defaultInterpreterPath"] == "${workspaceFolder}/.venv"
            )
            assert "python.languageServer" not in settings
        if "node" in blocks:
            assert "[javascriptreact]" in settings
            assert "[typescriptreact]" in settings
        if blocks & {"rust", "desktop"}:
            on_create = devcontainer.get("onCreateCommand", "")
            assert "apt-get install -y" in on_create
        else:
            assert "onCreateCommand" not in devcontainer

    @pytest.mark.sanity
    def test_developing_and_mise_standards(self, rendered: Path) -> None:
        """DEVELOPING.md and mise config enforce redaction and setup order."""
        mise_cfg = tomllib.loads(
            (rendered / ".config/mise/config.toml").read_text(encoding="utf-8")
        )
        assert "*_TOKEN" in mise_cfg["redactions"]
        assert "DATABASE_URL" in mise_cfg["redactions"]
        blocks = set(
            tomllib.loads(
                (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
            )
        )
        if "python" in blocks:
            assert "core:setup" in mise_cfg["tasks"]["python:setup"]["wait_for"]
        if "node" in blocks:
            assert "core:setup" in mise_cfg["tasks"]["node:setup"]["wait_for"]
        developing = (rendered / "DEVELOPING.md").read_text(encoding="utf-8")
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        updater = answers.get("dependency_updater", "renovate")
        if updater == "renovate":
            assert "dependencies.yml" in developing
            assert "renovate.yml" not in developing
            assert "Renovate's `copier` manager" in developing
        elif updater == "dependabot":
            assert ".github/dependabot.yml" in developing
        assert "A weekly workflow opens" not in developing
        assert ".pre-commit-config.yaml" in developing
        assert ".config/.pre-commit-config.yaml" not in developing
        cloud_section = developing.split("### Cloud Agents", 1)[1].split("## ", 1)[0]
        assert "Windows is not tested" not in cloud_section
        if "rust" in blocks:
            assert "rustup" in developing
        env_example = (rendered / ".env.example").read_text(encoding="utf-8")
        assert "=# ---" not in env_example
        assert "=linux/amd64# ---" not in env_example
        agents_gen = (rendered / ".config/mise/tasks/agents/gen").read_text(
            encoding="utf-8"
        )
        assert "[AGENTS.md]({folder}/AGENTS.md)" in agents_gen
        assert "[README]({folder}/README.md)" in agents_gen

    @pytest.mark.regression
    def test_links_use_repo_name(self, rendered: Path) -> None:
        """Repo links use the repo_name answer, which may differ from the slug."""
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        readme = (rendered / "README.md").read_text(encoding="utf-8")
        assert f"github.com/{answers['owner']}/{answers['repo_name']}" in readme

    @pytest.mark.regression
    def test_gitattributes_generated_rules(self, rendered: Path) -> None:
        """Collapse OpenAPI specs when api is on and avoid lock duplicates."""
        attrs = (rendered / ".gitattributes").read_text(encoding="utf-8")
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        assert "uv.lock linguist-generated=true" not in attrs
        assert "Cargo.lock linguist-generated=true" not in attrs
        assert ("openapi.json linguist-generated=true" in attrs) == ("api" in blocks)


class TestDocsBlock:
    """The docs block renders a Zensical site only when it is on (A1.9, A3.6)."""

    PAGES = (
        "index.md",
        "getting-started/index.md",
        "getting-started/quickstart.md",
        "guides/index.md",
        "guides/verifying-releases.md",
        "concepts/index.md",
        "reference/index.md",
        "project/index.md",
        "project/changelog.md",
        "project/upgrade.md",
        "project/versioning.md",
        "project/architecture.md",
        "project/contributing.md",
        "project/ai-policy.md",
        "assets/logo-light.svg",
        "assets/logo-dark.svg",
        ".scripts/macros.py",
    )

    @pytest.mark.smoke
    def test_site_files_follow_the_block(self, rendered: Path) -> None:
        """zensical.toml and docs/index.md exist exactly when the docs block is on."""
        enabled = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        assert (rendered / "zensical.toml").is_file() == ("docs" in enabled)
        assert (rendered / "docs/index.md").is_file() == ("docs" in enabled)
        assert (rendered / "DEVELOPING.md").is_file()
        assert (rendered / "docs").is_dir() == ("docs" in enabled)

    @pytest.mark.sanity
    def test_pages(self, rendered: Path) -> None:
        """Every standard page renders when the docs block is on."""
        if not (rendered / "zensical.toml").is_file():
            pytest.skip("docs block is off for this example")
        for page in self.PAGES:
            assert (rendered / "docs" / page).is_file(), page

    @pytest.mark.regression
    def test_community_pages_cover_root_files(self, rendered: Path) -> None:
        """Every root file the macros map to a page has that page."""
        if not (rendered / "zensical.toml").is_file():
            pytest.skip("docs block is off for this example")
        macros = (rendered / "docs/.scripts/macros.py").read_text(encoding="utf-8")
        pattern = (
            r'"((?:\.github/|docs/)?[A-Z_]+\.md)": '
            r'"((?:community|project)/[a-z-]+\.md)"'
        )
        pairs = re.findall(pattern, macros)
        assert pairs
        for repo_file, page in pairs:
            if (rendered / repo_file).is_file():
                assert (rendered / "docs" / page).is_file(), page


class TestPythonBlock:
    """The python block renders a root package only when it is on (A1.4, A3.2)."""

    FILES = (
        "pyproject.toml",
        ".python-version",
        "conftest.py",
        ".config/mise/tasks/python/format",
        ".config/mise/tasks/python/lint",
        ".config/mise/conf.d/python.toml",
    )

    @pytest.mark.smoke
    def test_files_follow_the_block(self, rendered: Path) -> None:
        """The package, tests and Python config exist exactly when python is on."""
        enabled = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        for path in self.FILES:
            assert (rendered / path).exists() == ("python" in enabled), path
        if "python" in enabled:
            py_dir = _folder(rendered, "python")
            assert (py_dir / "tests/README.md").is_file()
            assert (py_dir / "tests/conftest.py").is_file()
            assert (py_dir / "src").is_dir()
            if py_dir != rendered:
                assert (py_dir / "pyproject.toml").is_file()
                assert (py_dir / "README.md").is_file()
                root_data = tomllib.loads(
                    (rendered / "pyproject.toml").read_text(encoding="utf-8")
                )
                assert "project" not in root_data
                assert (
                    py_dir.relative_to(rendered).as_posix()
                    in root_data["tool"]["uv"]["workspace"]["members"]
                )
            else:
                assert not (rendered / "packages/python").exists()
        else:
            # A Rust or web single-package root keeps its own src/ at the root.
            rooted = any(
                info["folder"] == "."
                for name, info in enabled.items()
                if name in {"rust", "web"}
            )
            if not rooted:
                assert not (rendered / "src").is_dir()

    @pytest.mark.sanity
    def test_pyproject_follows_the_answers(self, rendered: Path) -> None:
        """Name, Python floor, classifiers and the console script come from answers."""
        if not (rendered / "pyproject.toml").is_file():
            pytest.skip("python block is off for this example")
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        py_dir = _folder(rendered, "python")
        project = tomllib.loads(
            (py_dir / "pyproject.toml").read_text(encoding="utf-8")
        )["project"]
        versions = sorted(
            answers["python_versions"], key=lambda v: tuple(map(int, v.split(".")))
        )
        assert project["name"] == answers["slug"]
        assert project["requires-python"] == f">={versions[0]}"
        assert (rendered / ".python-version").read_text(
            encoding="utf-8"
        ).strip() == versions[0]
        for version in versions:
            assert (
                f"Programming Language :: Python :: {version}" in project["classifiers"]
            )
        package = answers["package_name"]
        assert project["scripts"][answers["slug"]] == f"{package}.__main__:main"
        assert (py_dir / "src" / package / "__init__.py").is_file()
        assert (py_dir / "src" / package / "py.typed").is_file()

    @pytest.mark.regression
    def test_tiers_carry_their_markers(self, rendered: Path) -> None:
        """Every test module sets its tier marker, and every test one intent marker."""
        if not (rendered / "pyproject.toml").is_file():
            pytest.skip("python block is off for this example")
        py_dir = _folder(rendered, "python")
        tiers = {"unit": "unit", "integration": "integration", "e2e": "e2e"}
        for folder, marker in tiers.items():
            for module in (py_dir / "tests" / folder).glob("test_*.py"):
                text = module.read_text(encoding="utf-8")
                assert f"pytestmark = pytest.mark.{marker}" in text, module
                tests = len(re.findall(r"^    def test_", text, re.MULTILINE))
                intents = len(
                    re.findall(r"@pytest\.mark\.(smoke|sanity|regression)", text)
                )
                assert tests == intents, module

    @pytest.mark.regression
    def test_pytest_and_nextest_config(self, rendered: Path) -> None:
        """Rendered pytest and nextest configs enforce markers and zero retries."""
        if (rendered / "pyproject.toml").is_file():
            raw_pyproject = (rendered / "pyproject.toml").read_text(encoding="utf-8")
            pyproject = tomllib.loads(raw_pyproject)
            assert "ini_options" not in pyproject.get("tool", {}).get("pytest", {})
            pytest_cfg = pyproject["tool"]["pytest"]
            assert pytest_cfg["minversion"] == "9.0"
            assert any(
                "pytest>=9.0.3,<9.2" in dep
                for dep in pyproject["dependency-groups"]["test"]
            )
            markers = "\n".join(pytest_cfg["markers"])
            for marker in ("on_pr", "on_main", "on_nightly", "on_weekly"):
                assert marker in markers
        if (rendered / ".config/nextest.toml").is_file():
            nextest = tomllib.loads(
                (rendered / ".config/nextest.toml").read_text(encoding="utf-8")
            )
            assert nextest["profile"]["ci"]["retries"] == 0


class TestDocsReference:
    """The Python API reference: generated pages and the code-block extension."""

    @pytest.mark.smoke
    def test_wiring(self, rendered: Path) -> None:
        """With docs and python on, the reference is generated, ignored and linked."""
        if (
            not (rendered / "zensical.toml").is_file()
            or not (rendered / "pyproject.toml").is_file()
        ):
            pytest.skip("needs the docs and python blocks")
        config = tomllib.loads((rendered / "zensical.toml").read_text(encoding="utf-8"))
        handler = config["project"]["plugins"]["mkdocstrings"]["handlers"]["python"]
        py_prefix = _prefix(rendered, "python")
        assert handler["paths"] == [f"{py_prefix}src"]
        extension = handler["options"]["extensions"][0]
        assert (rendered / extension.split(":")[0]).is_file()
        assert (rendered / ".config/mise/tasks/python/docs").is_file()
        autonav = config["project"]["plugins"]["api-autonav"]
        package = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )["package_name"]
        assert autonav["modules"] == [f"{py_prefix}src/{package}"]
        assert autonav["api_root_uri"] == "reference/python"
        assert autonav["exclude_private"] is True
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        assert "/docs/reference/cli.md" in blocks["python"]["ignore"]
        assert "docs" in blocks["python"]["verbs"]


class TestCodeBlocksExtension:
    """fence_code_blocks rewrites Sphinx code-block directives as fences."""

    @pytest.fixture
    def fence(self) -> Any:
        """The generator's copy of the extension's conversion function."""
        path = (
            Path(__file__).resolve().parents[2] / "docs/.scripts/griffe_code_blocks.py"
        )
        spec = importlib.util.spec_from_file_location("griffe_code_blocks", path)
        assert spec is not None
        assert spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.fence_code_blocks

    @pytest.mark.smoke
    def test_directive_becomes_a_fence(self, fence: Any) -> None:
        """The body is dedented and fenced; text after it is kept."""
        text = (
            "Summary.\n\nExample:\n    .. code-block:: python\n\n"
            "        x = 1\n\n        y = 2\n\nAfter."
        )
        assert fence(text) == (
            "Summary.\n\nExample:\n\n```python\nx = 1\n\ny = 2\n```\n\nAfter."
        )

    @pytest.mark.sanity
    def test_plain_text_unchanged(self, fence: Any) -> None:
        """Docstrings without directives come back as they were."""
        assert fence("One line.\n\n:param x: A value.") == (
            "One line.\n\n:param x: A value."
        )

    @pytest.mark.regression
    def test_directive_options_are_stripped(self, fence: Any) -> None:
        """Leading Sphinx :option: lines after .. code-block:: are omitted."""
        text = (
            "Example:\n"
            "    .. code-block:: python\n"
            "       :linenos:\n"
            "       :caption: Demo\n"
            "       :emphasize-lines: 1\n\n"
            "        x = 1\n"
        )
        assert fence(text) == "Example:\n\n```python\nx = 1\n```\n"


class TestAgentSources:
    """The sources agents:gen and repo:gen read render from the answers (A5.1)."""

    SKILLS = (
        "run-checks",
        "write-tests",
        "fix-ci",
        "release",
        "add-package",
        "adopt-hello-agentic-update",
    )

    @pytest.mark.smoke
    def test_agents_toml_follows_answers(self, rendered: Path) -> None:
        """agents.toml turns on exactly the providers and channels answered."""
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        agents = tomllib.loads(
            (rendered / ".config/agents.toml").read_text(encoding="utf-8")
        )
        enabled = {name for name, on in agents["providers"].items() if on}
        assert enabled == set(answers["providers"])
        assert agents["engine"]["default"] == answers["agent_engine"]
        assert agents["intake"]["review"] == answers["agent_review"]

    @pytest.mark.sanity
    def test_uses_name_enabled_blocks(self, rendered: Path) -> None:
        """The uses edges in blocks.toml (the package graph) name enabled blocks."""
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        for name, info in blocks.items():
            assert set(info["uses"]) <= set(blocks) - {name}, name
        if {"cli", "rust"} <= set(blocks):
            assert blocks["cli"]["uses"] == ["rust"]

    @pytest.mark.sanity
    def test_skills_have_front_matter(self, rendered: Path) -> None:
        """Every skill starts with front matter naming it and saying when to use it."""
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        skills = [*self.SKILLS, *(["update-docs"] if "docs" in blocks else [])]
        if "docs" not in blocks:
            assert not (rendered / ".agents/skills/update-docs").exists()
        for skill in skills:
            text = (rendered / ".agents/skills" / skill / "SKILL.md").read_text(
                encoding="utf-8"
            )
            front = yaml.safe_load(text.split("---")[1])
            assert front["name"] == skill
            assert front["description"]
        run_checks = (rendered / ".agents/skills/run-checks/SKILL.md").read_text(
            encoding="utf-8"
        )
        assert "jactionlint (`core:lint`), zizmor (`core:security`)" in run_checks
        if "api" in blocks:
            api_skill = (rendered / ".agents/skills/api-db/SKILL.md").read_text(
                encoding="utf-8"
            )
            py_folder = blocks.get("python", {}).get("folder", ".")
            if py_folder == ".":
                assert "the root package" in api_skill
            else:
                assert f"the Python package under `{py_folder}/`" in api_skill

    @pytest.mark.sanity
    def test_gen_scripts_are_pep723(self, rendered: Path) -> None:
        """The gen and apply tasks are executable uv scripts with no dependencies."""
        for task in ("agents/gen", "repo/gen", "repo/apply"):
            path = rendered / ".config/mise/tasks" / task
            text = path.read_text(encoding="utf-8")
            assert path.stat().st_mode & 0o111, task
            assert text.startswith("#!/usr/bin/env -S uv run --script")
            assert "# dependencies = []" in text
            compile(text, str(path), "exec")


class TestWorkflows:
    """Rendered workflows follow the A2.1 rules and wire ci-ok to every stage (A2.4)."""

    WORKFLOWS = (
        "ci.yml",
        "pr.yml",
        "pr-hygiene.yml",
        "main.yml",
        "nightly.yml",
        "weekly.yml",
        "release-pr.yml",
        "release.yml",
        "release-manual.yml",
        "security.yml",
        "maintenance.yml",
        "pr-report.yml",
    )
    PINNED = re.compile(r"^[\w.-]+/[\w./-]+@[0-9a-f]{40} # v\d")

    @staticmethod
    def _load(path: Path) -> dict:
        # yaml reads the `on:` key as True; put it back so lookups read naturally.
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        if True in data:
            data["on"] = data.pop(True)
        return data

    def _jobs(self, rendered: Path) -> dict[str, dict]:
        return {
            path.name: self._load(path)
            for path in (rendered / ".github/workflows").glob("*.yml")
        }

    @pytest.mark.smoke
    def test_workflow_files(self, rendered: Path) -> None:
        """Every core workflow renders; previews only with the docs block and Pages."""
        workflows = rendered / ".github/workflows"
        for name in self.WORKFLOWS:
            assert (workflows / name).is_file(), name
        assert not (workflows / "pr-title.yml").exists()
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        docs = "docs" in tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        assert (workflows / "previews.yml").is_file() == (docs and answers["pages"])

    @pytest.mark.sanity
    def test_agent_job_sources(self, rendered: Path) -> None:
        """Each agent job source parses, with a trigger, a prompt and a source note."""
        for source in (rendered / ".github/workflows").glob("agent-*.md"):
            _, front, prompt = source.read_text(encoding="utf-8").split("---", 2)
            data = yaml.safe_load(front)
            assert data.get(True) or data.get("on"), source.name
            assert "permissions" in data, source.name
            assert prompt.strip(), source.name
            assert f"Source of {source.stem}.lock.yml" in front, source.name

    @pytest.mark.sanity
    def test_least_privilege_and_timeouts(self, rendered: Path) -> None:
        """Every file starts with no permissions; every runner job has a timeout."""
        for name, workflow in self._jobs(rendered).items():
            assert workflow["permissions"] == {}, name
            for job_id, job in workflow["jobs"].items():
                assert "permissions" in job, f"{name}:{job_id}"
                if "uses" not in job:
                    assert job.get("timeout-minutes"), f"{name}:{job_id}"

    @pytest.mark.sanity
    def test_actions_are_pinned(self, rendered: Path) -> None:
        """Every remote action is pinned to a commit SHA with its version comment."""
        files = [
            *(rendered / ".github/workflows").glob("*.yml"),
            *(rendered / ".github/actions").glob("*/action.yml"),
        ]
        for path in files:
            for line in path.read_text(encoding="utf-8").splitlines():
                ref = line.strip().removeprefix("- ").removeprefix("uses: ")
                if not line.strip().removeprefix("- ").startswith("uses: "):
                    continue
                if ref.startswith(("./", "$/")):
                    continue
                assert self.PINNED.match(ref), f"{path.name}: {ref}"

    @pytest.mark.sanity
    def test_ci_ok_needs_everything(self, rendered: Path) -> None:
        """ci-ok needs every other pr.yml job and always runs."""
        jobs = self._load(rendered / ".github/workflows/pr.yml")["jobs"]
        assert jobs["ci-ok"]["if"] == "always()"
        assert set(jobs["ci-ok"]["needs"]) == set(jobs) - {"ci-ok"}

    @pytest.mark.regression
    def test_stage_gates_chain(self, rendered: Path) -> None:
        """Each stage gate chains prior gates and members on ubuntu-slim."""
        jobs = self._load(rendered / ".github/workflows/ci.yml")["jobs"]
        gates = [job_id for job_id in jobs if job_id.startswith("stage-")]
        assert gates[0] == "stage-quality"
        assert "stage-integrity" not in gates
        allowed_order = [
            g
            for g in ("stage-quality", "stage-functional", "stage-build", "stage-e2e")
            if g in gates
        ]
        assert gates == allowed_order
        prior_gates: list[str] = []
        seen_members: set[str] = set()
        for gate in gates:
            assert jobs[gate]["runs-on"] == "ubuntu-slim", gate
            assert jobs[gate]["if"] != "always()", gate
            assert "!= 'skipped'" in jobs[gate]["if"], gate
            needs = set(jobs[gate]["needs"])
            base = {"changes", *prior_gates}
            assert base < needs, gate
            members = needs - base
            assert members, gate
            for member in members:
                assert not member.startswith("stage-"), member
                assert member != "changes", member
                member_needs = set(jobs[member].get("needs", []))
                assert base <= member_needs <= base | members, f"{gate}:{member}"
            seen_members |= members
            prior_gates.append(gate)
        if "docs-build" in jobs:
            assert set(jobs["docs-build"]["needs"]) == {"changes", *gates}
        ignored = {"changes", *gates} | (
            {"docs-build"} if "docs-build" in jobs else set()
        )
        assert seen_members == set(jobs) - ignored

    @pytest.mark.regression
    def test_filters_cover_every_block(self, rendered: Path) -> None:
        """The changes job outputs every block a job gates on, plus shared.

        Core jobs always run, so `core` is an output only where the docs or
        Python jobs also gate on it; a core-only repo has no outputs at all.
        """
        enabled = set(
            tomllib.loads(
                (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
            )
        )
        outputs = self._load(rendered / ".github/workflows/ci.yml")["jobs"][
            "changes"
        ].get("outputs", {})
        gated = enabled - {"core"}
        expected = {"shared", *gated} if gated else set()
        if gated & {"docs", "python"}:
            expected.add("core")
        assert set(outputs) == expected


class TestOciBlock:
    """The oci block's Dockerfile, build context, compose files and publishing."""

    @pytest.fixture
    def oci(self, rendered: Path) -> Path:
        """The render, or a skip when the oci block is off."""
        if not (rendered / "Dockerfile").is_file():
            pytest.skip("oci block is off for this example")
        return rendered

    @pytest.mark.smoke
    def test_syntax_directive_comes_first(self, oci: Path) -> None:
        """BuildKit reads `# syntax=` only on the first line, before any comment."""
        first = (oci / "Dockerfile").read_text(encoding="utf-8").splitlines()[0]
        assert first == "# syntax=docker/dockerfile:1"

    @pytest.mark.sanity
    def test_bases_are_hardened_images(self, oci: Path) -> None:
        """Every base image comes from dhi.io; the runtime runs as nonroot (65532)."""
        text = (oci / "Dockerfile").read_text(encoding="utf-8")
        bases = re.findall(r"^FROM (\S+)", text, re.MULTILINE)
        assert bases
        assert all(base.startswith("dhi.io/") for base in bases)
        runtime = text.split(" AS runtime", 1)[1]
        assert "USER 65532:65532" in runtime

    @pytest.mark.regression
    def test_uv_image_matches_the_uv_pin(self, oci: Path) -> None:
        """The build stage's uv has the minor version that wrote uv.lock."""
        match = re.search(
            r"^FROM dhi\.io/uv:(\S+)",
            (oci / "Dockerfile").read_text(encoding="utf-8"),
            re.MULTILINE,
        )
        if match is None:
            pytest.skip("no uv stage without the python block")
        tools = tomllib.loads(
            (oci / ".config/mise/conf.d/core.toml").read_text(encoding="utf-8")
        )["tools"]
        pin = ".".join(str(tools["uv"]).split(".")[:2])
        assert match.group(1) == pin

    @pytest.mark.regression
    def test_context_is_an_allowlist(self, oci: Path) -> None:
        """The build context starts from nothing, so .git and .env never reach it."""
        lines = [
            line
            for line in (oci / ".dockerignore").read_text(encoding="utf-8").splitlines()
            if line and not line.startswith("#")
        ]
        assert lines[0] == "*"
        assert all(line.startswith("!") for line in lines[1:])
        assert "!LICENSE" in lines
        assert "!NOTICE" in lines

    @pytest.mark.sanity
    def test_compose_files_share_a_name(self, oci: Path) -> None:
        """All three compose files name the same project and built services."""
        services = {"app"} | ({"api"} if (oci / "apps/api").is_dir() else set())
        migrations = (oci / "apps/api/migrations").is_dir()
        services |= {"migrate"} if migrations else set()
        database = {"db"} if migrations else set()
        names = set()
        for name in ("compose.yaml", "compose.override.yaml", "compose.deploy.yaml"):
            data = yaml.safe_load((oci / name).read_text(encoding="utf-8"))
            names.add(data["name"])
            # Production deploy also fails closed on POSTGRES_PASSWORD for db.
            extra = (
                database if name in {"compose.yaml", "compose.deploy.yaml"} else set()
            )
            assert set(data["services"]) == services | extra
            if name == "compose.deploy.yaml" and migrations:
                pwd = data["services"]["db"]["environment"]["POSTGRES_PASSWORD"]
                assert "POSTGRES_PASSWORD:?" in pwd
        assert len(names) == 1

    @pytest.mark.regression
    def test_publishing_follows_the_registry_answer(self, oci: Path) -> None:
        """GHCR jobs exist only with ghcr in registries, in the ghcr environment."""
        answers = yaml.safe_load(
            (oci / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        main = yaml.safe_load(
            (oci / ".github/workflows/main.yml").read_text(encoding="utf-8")
        )
        release = yaml.safe_load(
            (oci / ".github/workflows/release.yml").read_text(encoding="utf-8")
        )
        publishes = "ghcr" in answers.get("registries", [])
        assert ("image-dev" in main["jobs"]) is publishes
        assert ("ghcr" in release["jobs"]) is publishes
        if publishes:
            env = release["jobs"]["ghcr"]["environment"]
            assert env["name"] == "ghcr"
            assert "/pkgs/container/" in env["url"]
            tags = str(release["jobs"]["ghcr"]["steps"])
            assert "pattern={{major}}.{{minor}}" in tags

    @pytest.mark.regression
    def test_release_build_skips_images(self, oci: Path) -> None:
        """release:build builds packages only; the ghcr job builds the image."""
        text = (oci / ".config/mise/tasks/release/build").read_text(encoding="utf-8")
        assert re.search(r"^OCI_BUILD=skip .*mise run --quiet build$", text, re.M)

    @pytest.mark.sanity
    def test_runtime_ships_license_and_notice(self, oci: Path) -> None:
        """Every OCI image copies LICENSE and NOTICE and verifies them via cst.yaml."""
        dockerfile = (oci / "Dockerfile").read_text(encoding="utf-8")
        runtime = dockerfile.split(" AS runtime", 1)[1]
        assert "COPY" in runtime
        assert "LICENSE NOTICE /usr/share/doc/" in runtime
        cst = yaml.safe_load((oci / ".config/cst.yaml").read_text(encoding="utf-8"))
        paths = {item["path"] for item in cst["fileExistenceTests"]}
        assert any(p.endswith("/LICENSE") for p in paths), paths
        assert any(p.endswith("/NOTICE") for p in paths), paths

    @pytest.mark.regression
    def test_buildkit_check_directive_is_second(self, oci: Path) -> None:
        """Dockerfiles enforce `# check=error=true` on line 2."""
        dockerfiles = [oci / "Dockerfile"]
        api_dockerfile = oci / "apps/api/Dockerfile"
        if api_dockerfile.is_file():
            dockerfiles.append(api_dockerfile)
        for path in dockerfiles:
            lines = path.read_text(encoding="utf-8").splitlines()
            assert lines[0] == "# syntax=docker/dockerfile:1", path
            assert lines[1] == "# check=error=true", path

    @pytest.mark.regression
    def test_dclint_and_compose_hardening(self, oci: Path) -> None:
        """Compose files enforce CIS bounds, loopback ports and DCLint coverage."""
        dclint = yaml.safe_load(
            (oci / ".config/dclint.yaml").read_text(encoding="utf-8")
        )
        assert dclint["rules"]["no-unbound-port-interfaces"] == 2

        compose = yaml.safe_load((oci / "compose.yaml").read_text(encoding="utf-8"))
        for service_name, service in compose["services"].items():
            assert service["cap_drop"] == ["ALL"], service_name
            assert service["read_only"] is True, service_name
            assert "no-new-privileges:true" in service["security_opt"], service_name
            assert service["pids_limit"] >= 100, service_name
            for mount in service["tmpfs"]:
                assert "noexec" in mount, f"{service_name}:{mount}"
                assert "nosuid" in mount, f"{service_name}:{mount}"
                assert "nodev" in mount, f"{service_name}:{mount}"

        mise_text = (oci / ".config/mise/config.toml").read_text(encoding="utf-8")
        examples_compose = oci / "examples/compose.yaml"
        if examples_compose.is_file():
            ex_data = yaml.safe_load(examples_compose.read_text(encoding="utf-8"))
            files_svc = ex_data["services"]["files"]
            assert files_svc["cap_drop"] == ["ALL"]
            assert files_svc["read_only"] is True
            assert "no-new-privileges:true" in files_svc["security_opt"]
            assert files_svc["pids_limit"] >= 100
            assert "examples/compose.yaml" in mise_text

        if (oci / "apps/api").is_dir():
            assert "--security-opt no-new-privileges:true" in mise_text


class TestRustBlock:
    """The rust block's Cargo workspace, core crate, toolchain and CI jobs."""

    @pytest.fixture
    def rust(self, rendered: Path) -> Path:
        """The render, or a skip when the rust block is off."""
        if not (rendered / "Cargo.toml").is_file():
            pytest.skip("rust block is off for this example")
        return rendered

    @pytest.mark.smoke
    def test_workspace_holds_the_core_crate(self, rust: Path) -> None:
        """A virtual workspace with the core crate under crates/, or rooted on it.

        A Rust-first repo's root manifest is both the workspace and the core
        crate, which takes the plain slug.
        """
        workspace = tomllib.loads((rust / "Cargo.toml").read_text(encoding="utf-8"))
        answers = yaml.safe_load(
            (rust / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        assert workspace["workspace"]["resolver"] == "3"
        core_dir = _folder(rust, "rust")
        assert (rust / ".config/deny.toml").is_file()
        assert not (rust / "deny.toml").exists()
        if core_dir == rust:
            core = workspace
            assert core["package"]["name"] == answers["slug"]
            package = answers.get("package_name", answers["slug"].replace("-", "_"))
            assert core["lib"]["name"] == package
            assert not (rust / "crates/core").exists()
            blocks = tomllib.loads(
                (rust / ".config/blocks.toml").read_text(encoding="utf-8")
            )
            if not ({"cli", "python-ext", "wasm"} & set(blocks)):
                assert not (rust / "crates").exists()
        else:
            assert "package" not in workspace
            # examples/*/rust: the examples' Rust legs (demo-marked).
            assert workspace["workspace"]["members"] in (
                ["crates/*"],
                ["crates/*", "examples/*/rust"],
            )
            core = tomllib.loads((core_dir / "Cargo.toml").read_text(encoding="utf-8"))
            assert core["package"]["name"] == f"{answers['slug']}-core"
        assert core["package"]["version"] == {"workspace": True}

    @pytest.mark.sanity
    def test_msrv_is_the_shared_pin(self, rust: Path) -> None:
        """rust-version is the MSRV pin; the toolchain is the pinned stable release."""
        workspace = tomllib.loads((rust / "Cargo.toml").read_text(encoding="utf-8"))
        assert workspace["workspace"]["package"]["rust-version"] == versions.RUST_MSRV
        toolchain = tomllib.loads(
            (rust / "rust-toolchain.toml").read_text(encoding="utf-8")
        )["toolchain"]
        assert toolchain["channel"] == versions.RUST_STABLE
        assert {"rustfmt", "clippy", "llvm-tools-preview"} <= set(
            toolchain["components"]
        )

    @pytest.mark.regression
    def test_core_dependency_waits_for_a_consumer(self, rust: Path) -> None:
        """The workspace lists the core crate when a wrapper or example needs it.

        cargo warns about an unused workspace dependency, and clippy runs with
        warnings as errors.
        """
        workspace = tomllib.loads((rust / "Cargo.toml").read_text(encoding="utf-8"))
        blocks = tomllib.loads(
            (rust / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        consumers = {"cli", "python-ext", "wasm"} & set(blocks)
        dependencies = workspace["workspace"]["dependencies"]
        core = _prefix(rust, "rust").rstrip("/") or "."
        listed = any(
            isinstance(spec, dict) and spec.get("path") == core
            for spec in dependencies.values()
        )
        assert listed is bool(consumers or core != ".")

    @pytest.mark.regression
    def test_cargo_updates_run_at_the_root(self, rust: Path) -> None:
        """repo:gen turns on Renovate's cargo manager for the root workspace."""
        text = (rust / ".config/mise/tasks/repo/gen").read_text(encoding="utf-8")
        assert '"cargo": "cargo"' in text
        blocks = tomllib.loads(
            (rust / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        assert any(e.startswith("cargo") for e in blocks["rust"].get("ecosystems", []))

    @pytest.mark.sanity
    def test_ci_runs_every_rust_stage(self, rust: Path) -> None:
        """ci.yml runs rust-quality (with security), rust-compat+semver, test, cov."""
        jobs = yaml.safe_load(
            (rust / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        )["jobs"]
        expected = {
            "rust-quality",
            "rust-test",
            "rust-cov",
            "rust-compat",
            "rust-build",
        }
        assert expected <= set(jobs)
        assert "rust-security" not in jobs
        quality_runs = [step.get("run", "") for step in jobs["rust-quality"]["steps"]]
        assert any("mise run rust:security" in cmd for cmd in quality_runs)
        assert not any("mise run rust:docs" in cmd for cmd in quality_runs)
        compat_steps = jobs["rust-compat"]["steps"]
        assert any(
            step.get("with", {}).get("fetch-depth") == 0 for step in compat_steps
        )
        compat_runs = [step.get("run", "") for step in compat_steps]
        assert any("mise run rust:compat" in cmd for cmd in compat_runs)
        assert any("mise run rust:semver" in cmd for cmd in compat_runs)

    @pytest.mark.regression
    def test_deny_and_about_allowlists_match(self, rust: Path) -> None:
        """cargo-deny and cargo-about share the identical SPDX license allowlist."""
        deny = tomllib.loads((rust / ".config/deny.toml").read_text(encoding="utf-8"))
        about = tomllib.loads((rust / ".config/about.toml").read_text(encoding="utf-8"))
        assert deny["licenses"]["allow"] == about["accepted"]

    @pytest.mark.regression
    def test_workspace_lints_and_mise_tasks(self, rust: Path) -> None:
        """Cargo workspace lints and rust mise tasks enforce hardened flags."""
        workspace = tomllib.loads((rust / "Cargo.toml").read_text(encoding="utf-8"))
        answers = yaml.safe_load(
            (rust / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        rust_lints = workspace["workspace"]["lints"]["rust"]
        assert rust_lints["unsafe_code"] == "forbid"
        assert rust_lints["missing_docs"] == "warn"
        assert rust_lints["unreachable_pub"] == "warn"
        assert ("unexpected_cfgs" in rust_lints) is bool(answers.get("fuzzing"))
        assert (
            workspace["workspace"]["lints"]["rustdoc"]["broken_intra_doc_links"]
            == "warn"
        )
        tasks = tomllib.loads(
            (rust / ".config/mise/config.toml").read_text(encoding="utf-8")
        )["tasks"]
        assert "cargo machete --with-metadata" in tasks["rust:lint"]["run"]
        assert "RUSTDOCFLAGS=" in tasks["rust:docs"]["run"]
        assert "--feature-powerset" in tasks["rust:compat"]["run"]
        assert "--baseline-rev" in tasks["rust:semver"]["run"]
        assert "--release-type minor" in tasks["rust:semver"]["run"]

    @pytest.mark.regression
    def test_target_is_ignored_everywhere(self, rust: Path) -> None:
        """repo:gen ignores target/, and the rust tools pin file is rendered."""
        blocks = tomllib.loads(
            (rust / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        assert "/target/" in blocks["rust"]["ignore"]
        assert (rust / ".config/mise/conf.d/rust.toml").is_file()

    @pytest.mark.sanity
    def test_benchmarks_follow_the_answer(self, rust: Path) -> None:
        """With benchmarks on, the core crate has a criterion bench and rust:bench."""
        answers = yaml.safe_load(
            (rust / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        core_dir = _folder(rust, "rust")
        core = tomllib.loads((core_dir / "Cargo.toml").read_text(encoding="utf-8"))
        mise = tomllib.loads(
            (rust / ".config/mise/config.toml").read_text(encoding="utf-8")
        )
        on = bool(answers.get("benchmarks"))
        assert (core_dir / "benches/analyze.rs").is_file() is on
        assert ("rust:bench" in mise["tasks"]) is on
        if on:
            assert core["bench"] == [{"name": "analyze", "harness": False}]
            assert core["dev-dependencies"]["criterion"] == {"workspace": True}

    @pytest.mark.sanity
    def test_fuzz_target_sits_outside_the_workspace(self, rust: Path) -> None:
        """With fuzzing on, the fuzz crate is its own workspace and runs weekly."""
        answers = yaml.safe_load(
            (rust / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        core_dir = _folder(rust, "rust")
        lib = (core_dir / "src/lib.rs").read_text(encoding="utf-8")
        if not answers.get("fuzzing"):
            assert not (core_dir / "fuzz").exists()
            assert "proptest" not in lib
            return
        assert "proptest!" in lib
        fuzz = tomllib.loads((core_dir / "fuzz/Cargo.toml").read_text(encoding="utf-8"))
        assert fuzz["workspace"] == {"members": ["."]}
        assert fuzz["package"]["metadata"]["cargo-fuzz"] is True
        assert [target["name"] for target in fuzz["bin"]] == ["analyze"]
        weekly = yaml.safe_load(
            (rust / ".github/workflows/weekly.yml").read_text(encoding="utf-8")
        )["jobs"]
        steps = [step.get("run", "") for step in weekly["fuzz"]["steps"]]
        assert "mise run rust:fuzz" in steps
        blocks = tomllib.loads(
            (rust / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        assert f"/{_prefix(rust, 'rust')}fuzz/target/" in blocks["rust"]["ignore"]
        artifacts = [
            step["with"]["path"]
            for step in weekly["fuzz"]["steps"]
            if "upload" in step.get("uses", "")
        ]
        assert artifacts == [f"{_prefix(rust, 'rust')}fuzz/artifacts/"]


class TestPythonExtBlock:
    """The python-ext block's binding crate, its uv workspace wiring and wheels."""

    @pytest.fixture
    def ext(self, rendered: Path) -> Path:
        """The render, or a skip when the python-ext block is off."""
        if not (rendered / "crates/python-ext").is_dir():
            pytest.skip("python-ext block is off for this example")
        return rendered

    @pytest.mark.smoke
    def test_binding_is_a_uv_workspace_member(self, ext: Path) -> None:
        """Workspace pyproject lists the binding as member, source and fast extra."""
        root = tomllib.loads((ext / "pyproject.toml").read_text(encoding="utf-8"))
        py_proj = tomllib.loads(
            (_folder(ext, "python") / "pyproject.toml").read_text(encoding="utf-8")
        )
        binding = tomllib.loads(
            (ext / "crates/python-ext/pyproject.toml").read_text(encoding="utf-8")
        )
        name = binding["project"]["name"]
        assert name == f"{py_proj['project']['name']}-core"
        assert "crates/python-ext" in root["tool"]["uv"]["workspace"]["members"]
        assert root["tool"]["uv"]["sources"][name] == {"workspace": True}
        assert py_proj["project"]["optional-dependencies"]["fast"] == [name]
        assert binding["project"]["dependencies"] == []
        assert binding["project"]["license"] == "Apache-2.0"
        assert binding["project"]["license-files"] == ["LICENSE", "NOTICE"]
        assert (
            "Programming Language :: Python :: Free Threading :: 3 - Stable"
            in binding["project"]["classifiers"]
        )
        cache_files = {entry["file"] for entry in binding["tool"]["uv"]["cache-keys"]}
        assert {"../../Cargo.toml", "../../Cargo.lock"} <= cache_files

    @pytest.mark.sanity
    def test_abi3_floor_is_the_oldest_python(self, ext: Path) -> None:
        """pyo3's abi3 feature names the oldest Python alongside abi3t-py315."""
        workspace = tomllib.loads((ext / "Cargo.toml").read_text(encoding="utf-8"))
        binding = tomllib.loads(
            (ext / "crates/python-ext/pyproject.toml").read_text(encoding="utf-8")
        )
        floor = binding["project"]["requires-python"].removeprefix(">=")
        features = workspace["workspace"]["dependencies"]["pyo3"]["features"]
        assert features == [f"abi3-py{floor.replace('.', '')}", "abi3t-py315"]

    @pytest.mark.regression
    def test_pyo3_builds_against_the_project_venv(self, ext: Path) -> None:
        """PYO3_PYTHON names .venv's Python, not the first python3 on PATH."""
        mise = tomllib.loads(
            (ext / ".config/mise/config.toml").read_text(encoding="utf-8")
        )
        assert mise["env"]["PYO3_PYTHON"].startswith("{{ config_root }}/.venv/")

    @pytest.mark.regression
    def test_stubs_are_committed(self, ext: Path) -> None:
        """The pyo3-stub-gen output ships with the render, so lint passes on day 0."""
        stubs = list(ext.glob("crates/python-ext/python/*_core/_native/__init__.pyi"))
        assert len(stubs) == 1
        assert "def analyze(" in stubs[0].read_text(encoding="utf-8")

    @pytest.mark.regression
    def test_binding_depends_on_core_crate(self, ext: Path) -> None:
        """The binding crate depends on core_crate and calls core_lib."""
        answers = yaml.safe_load(
            (ext / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        slug = answers["slug"]
        package = answers.get("package_name", slug.replace("-", "_"))
        rooted = _folder(ext, "rust") == ext
        core_crate = slug if rooted else f"{slug}-core"
        core_lib = package if rooted else f"{package}_core"
        crate = tomllib.loads(
            (ext / "crates/python-ext/Cargo.toml").read_text(encoding="utf-8")
        )
        assert crate["dependencies"][core_crate] == {"workspace": True}
        if rooted:
            assert f"{slug}-core" not in crate["dependencies"]
        lib_rs = (ext / "crates/python-ext/src/lib.rs").read_text(encoding="utf-8")
        assert f"{core_lib}::analyze(" in lib_rs

    @pytest.mark.regression
    def test_release_builds_every_wheel(self, ext: Path) -> None:
        """release.yml and ci.yml pin maturin, verify wheels, strip, and cover ARM64."""
        release = yaml.safe_load(
            (ext / ".github/workflows/release.yml").read_text(encoding="utf-8")
        )
        ci = yaml.safe_load(
            (ext / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        )
        wheels = release["jobs"]["wheels"]
        by_name = {
            entry["name"]: entry for entry in wheels["strategy"]["matrix"]["include"]
        }
        assert {
            "linux-x86_64",
            "linux-aarch64",
            "musllinux-x86_64",
            "musllinux-aarch64",
            "macos-arm64",
            "macos-x86_64",
            "windows-x64",
            "windows-arm64",
        } == set(by_name)
        assert by_name["linux-x86_64"]["manylinux"] == "2_28"
        assert by_name["linux-aarch64"]["manylinux"] == "2_28"
        assert by_name["musllinux-aarch64"]["manylinux"] == "musllinux_1_2"
        assert by_name["windows-arm64"]["os"] == "windows-11-arm"
        assert "wheels" in release["jobs"]["approve"]["needs"]
        for job_yaml in (wheels, ci["jobs"]["python-ext-wheels"]):
            text = yaml.dump(job_yaml)
            assert "maturin-version" in text
            assert "python-ext:check-wheel" in text
            assert "--strip" in text
        if "pypi" in release["jobs"]:
            assert "wheels-*" in str(release["jobs"]["pypi"]["steps"])


class TestCliBlock:
    """The cli block's crate, dist config and release archives."""

    @pytest.fixture
    def cli(self, rendered: Path) -> Path:
        """The render, or a skip when the cli block is off."""
        if not (rendered / "crates/cli").is_dir():
            pytest.skip("cli block is off for this example")
        return rendered

    @pytest.mark.smoke
    def test_crate_and_binary_take_the_slug(self, cli: Path) -> None:
        """The CLI takes the plain project name, or <slug>-cli under a Rust root.

        A Rust-first repo's core crate has the plain name, so the CLI crate is
        <slug>-cli; its binary keeps the plain name either way.
        """
        crate = tomllib.loads(
            (cli / "crates/cli/Cargo.toml").read_text(encoding="utf-8")
        )
        answers = yaml.safe_load(
            (cli / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        rooted = _folder(cli, "rust") == cli
        name = f"{answers['slug']}-cli" if rooted else answers["slug"]
        assert crate["package"]["name"] == name
        assert crate["bin"] == [{"name": answers["slug"], "path": "src/main.rs"}]
        assert crate["package"]["metadata"]["dist"]["dist"] is True

    @pytest.mark.sanity
    def test_dist_never_writes_its_workflow(self, cli: Path) -> None:
        """dist configures releases in dist-workspace.toml without dist.yml."""
        cargo = tomllib.loads((cli / "Cargo.toml").read_text(encoding="utf-8"))
        assert "dist" not in cargo.get("workspace", {}).get("metadata", {})
        dist = tomllib.loads((cli / "dist-workspace.toml").read_text(encoding="utf-8"))[
            "dist"
        ]
        assert dist["ci"] == "github"
        assert dist["allow-dirty"] == ["ci"]
        assert dist["precise-builds"] is True
        assert dist["install-path"] == [
            "$XDG_BIN_HOME/",
            "$XDG_DATA_HOME/../bin",
            "~/.local/bin",
        ]
        assert dist["min-glibc-version"] == {
            "*": "2.17",
            "aarch64-unknown-linux-gnu": "2.28",
        }
        assert "NOTICE" in dist["include"]
        assert "target/cli-assets/completions" in dist["include"]
        assert "target/cli-assets/man" in dist["include"]
        assert not (cli / ".github/workflows/dist.yml").exists()

    @pytest.mark.regression
    def test_release_targets_match_dist(self, cli: Path) -> None:
        """Release cli matrix matches dist targets and feeds cli-global."""
        dist = tomllib.loads((cli / "dist-workspace.toml").read_text(encoding="utf-8"))[
            "dist"
        ]
        release = yaml.safe_load(
            (cli / ".github/workflows/release.yml").read_text(encoding="utf-8")
        )
        matrix = release["jobs"]["cli"]["strategy"]["matrix"]["include"]
        assert sorted(entry["target"] for entry in matrix) == sorted(dist["targets"])
        assert len(matrix) == 8
        assert release["jobs"]["cli-global"]["needs"] == ["cli"]
        assert "cli-global" in release["jobs"]["approve"]["needs"]

    @pytest.mark.regression
    def test_readme_and_renovate_track_dist(self, cli: Path) -> None:
        """CLI README lists both installers."""
        cli_readme = (cli / "crates/cli/README.md").read_text(encoding="utf-8")
        assert "-installer.sh | sh" in cli_readme
        assert "-installer.ps1 | iex" in cli_readme
        root_readme = (cli / "README.md").read_text(encoding="utf-8")
        if "-installer.sh | sh" in root_readme:
            assert "-installer.ps1 | iex" in root_readme


class TestRustRelease:
    """Release wiring for the Cargo workspace: stamping and crates.io."""

    @pytest.fixture
    def rust(self, rendered: Path) -> Path:
        """The render, or a skip when the rust block is off."""
        if not (rendered / "Cargo.toml").is_file():
            pytest.skip("rust block is off for this example")
        return rendered

    @pytest.mark.smoke
    def test_stamp_runs_before_the_build(self, rust: Path) -> None:
        """release:build stamps the tag's version before building anything."""
        text = (rust / ".config/mise/tasks/release/build").read_text(encoding="utf-8")
        assert text.index("release:stamp") < text.index("mise run --quiet build")
        assert (rust / ".config/mise/tasks/release/stamp").stat().st_mode & 0o111

    @pytest.mark.regression
    def test_crates_job_follows_the_answers(self, rust: Path) -> None:
        """A crates job exists only with crates in registries; dry runs need no OIDC."""
        answers = yaml.safe_load(
            (rust / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        jobs = yaml.safe_load(
            (rust / ".github/workflows/release.yml").read_text(encoding="utf-8")
        )["jobs"]
        publishes = "crates" in answers.get("registries", [])
        assert ("crates" in jobs) is publishes
        if publishes:
            steps = str(jobs["crates"]["steps"])
            dry = answers.get("crates_dry_run", False)
            assert ("--dry-run" in steps) is dry
            assert ("id-token" in jobs["crates"]["permissions"]) is not dry

    @pytest.mark.regression
    def test_release_jobs_use_no_cache(self, rust: Path) -> None:
        """No release job restores a Rust build cache (cache poisoning)."""
        text = (rust / ".github/workflows/release.yml").read_text(encoding="utf-8")
        assert "rust-cache" not in text


def _expand(root: Path, patterns: list[str]) -> list[Path]:
    """The pnpm workspace folders: plain paths, and globs such as examples/*/ts."""
    folders: list[Path] = []
    for pattern in patterns:
        folders += sorted(root.glob(pattern)) if "*" in pattern else [root / pattern]
    return folders


class TestNodeWorkspace:
    """The internal node block: one pnpm workspace, catalog and lockfile."""

    @pytest.fixture
    def node(self, rendered: Path) -> Path:
        """The render, or a skip when no block needs the node workspace."""
        if not (rendered / "pnpm-workspace.yaml").is_file():
            pytest.skip("no npm package in this example")
        return rendered

    @pytest.mark.smoke
    def test_workspace_lists_each_package(self, node: Path) -> None:
        """Every package folder in pnpm-workspace.yaml has a package.json."""
        workspace = yaml.safe_load(
            (node / "pnpm-workspace.yaml").read_text(encoding="utf-8")
        )
        assert workspace["packages"]
        for folder in _expand(node, workspace["packages"]):
            assert (folder / "package.json").is_file()
        root = json.loads((node / "package.json").read_text(encoding="utf-8"))
        assert root["private"] is True

    @pytest.mark.sanity
    def test_every_dependency_comes_from_the_catalog(self, node: Path) -> None:
        """Packages name `catalog:` or a workspace member, and versions are exact."""
        workspace = yaml.safe_load(
            (node / "pnpm-workspace.yaml").read_text(encoding="utf-8")
        )
        catalog = workspace["catalog"]
        manifests = [node / "package.json"] + [
            folder / "package.json" for folder in _expand(node, workspace["packages"])
        ]
        members = {
            json.loads(manifest.read_text(encoding="utf-8"))["name"]
            for manifest in manifests[1:]
        }
        for manifest in manifests:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            for field in ("dependencies", "devDependencies"):
                for name, spec in data.get(field, {}).items():
                    if name in members:
                        assert spec == "workspace:*", f"{manifest}: {name}"
                        continue
                    assert spec == "catalog:", f"{manifest}: {name}"
                    assert name in catalog
        assert all(re.fullmatch(r"\d+\.\d+\.\d+", str(v)) for v in catalog.values())

    @pytest.mark.regression
    def test_supply_chain_settings(self, node: Path) -> None:
        """pnpm waits 7 days, enforces strict catalogs, and prunes stale excludes."""
        workspace = yaml.safe_load(
            (node / "pnpm-workspace.yaml").read_text(encoding="utf-8")
        )
        assert workspace["catalogMode"] == "strict"
        assert workspace["catalogPrune"] is True
        assert workspace["minimumReleaseAge"] == 10080
        assert workspace["minimumReleaseAgeExcludePrune"] is True
        assert workspace["strictDepBuilds"] is True
        assert workspace["blockExoticSubdeps"] is True
        assert workspace["trustPolicy"] == "no-downgrade"
        assert workspace["trustPolicyIgnoreAfter"] == 10080
        assert workspace["trustPolicyExcludePrune"] is True

    @pytest.mark.regression
    def test_oxlint_and_editor_config(self, node: Path) -> None:
        """Oxlint targets es2026 (plus Next rootDir) and VS Code fixes on save."""
        oxlint = json.loads(
            (node / ".config/oxlintrc.json").read_text(encoding="utf-8")
        )
        assert oxlint["env"]["es2026"] is True
        if (node / "apps/web/next.config.ts").is_file():
            assert oxlint["settings"]["next"]["rootDir"] == "apps/web/"
        vscode = json.loads(
            (node / ".vscode/settings.json").read_text(encoding="utf-8")
        )
        for lang in (
            "[javascript]",
            "[javascriptreact]",
            "[typescript]",
            "[typescriptreact]",
        ):
            assert (
                vscode[lang]["editor.codeActionsOnSave"]["source.fixAll.oxc"]
                == "explicit"
            )

    @pytest.mark.regression
    def test_npmrc_is_protected(self, node: Path) -> None:
        """Protected-path and node-block path rules cover .npmrc in node renders."""
        agents = tomllib.loads(
            (node / ".config/agents.toml").read_text(encoding="utf-8")
        )
        assert ".npmrc" in agents["protected"]["paths"]
        blocks = tomllib.loads(
            (node / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        assert ".npmrc" in blocks["node"]["paths"]

    @pytest.mark.regression
    def test_node_pin_is_the_newest_lts_line(self, node: Path) -> None:
        """mise pins a release of the newest node_lts line; engines take the oldest."""
        answers = yaml.safe_load(
            (node / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        lines: list[str] = sorted(
            (str(line) for line in answers.get("node_lts", versions.NODE_LTS)), key=int
        )
        pins = tomllib.loads(
            (node / ".config/mise/conf.d/node.toml").read_text(encoding="utf-8")
        )
        assert pins["tools"]["node"] == versions.NODE_RELEASES[lines[-1]]
        root = json.loads((node / "package.json").read_text(encoding="utf-8"))
        assert root["engines"]["node"] == f">={lines[0]}"


class TestWasmBlock:
    """The wasm block's crate, npm package and release job."""

    @pytest.fixture
    def wasm(self, rendered: Path) -> Path:
        """The render, or a skip when the wasm block is off."""
        if not (rendered / "crates/wasm").is_dir():
            pytest.skip("wasm block is off for this example")
        return rendered

    @pytest.mark.smoke
    def test_package_is_the_scoped_slug(self, wasm: Path) -> None:
        """The npm package is <scope>/<slug> with multi-target ESM and tsc."""
        answers = yaml.safe_load(
            (wasm / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        package = json.loads(
            (wasm / "crates/wasm/package.json").read_text(encoding="utf-8")
        )
        assert package["name"] == f"{answers['npm_scope']}/{answers['slug']}"
        assert package["version"] == "0.0.0"
        assert package["sideEffects"] == ["./pkg/node.js"]
        assert all(
            path.startswith("pkg/") or path == "NOTICE" for path in package["files"]
        )
        assert {"pkg/node.js", "pkg/node.d.ts"} <= set(package["files"])
        dot_export = package["exports"]["."]
        assert dot_export["default"] == {
            "types": package["types"],
            "default": "./pkg/index.js",
        }
        assert dot_export["node"] == {
            "types": "./pkg/node.d.ts",
            "default": "./pkg/node.js",
        }
        assert {
            "publint": "catalog:",
            "typescript": "catalog:",
        }.items() <= package["devDependencies"].items()
        assert (wasm / "crates/wasm/tsconfig.json").is_file()
        assert (wasm / "crates/wasm/tests/node.test.mjs").is_file()

    @pytest.mark.sanity
    def test_bindgen_crate_and_cli_agree(self, wasm: Path) -> None:
        """wasm-bindgen is pinned cleanly, tsify drives types, and tasks stay scoped."""
        cargo_root = tomllib.loads((wasm / "Cargo.toml").read_text(encoding="utf-8"))
        deps = cargo_root["workspace"]["dependencies"]
        pins = tomllib.loads(
            (wasm / ".config/mise/conf.d/wasm.toml").read_text(encoding="utf-8")
        )["tools"]
        assert deps["wasm-bindgen"] == "=" + pins["github:wasm-bindgen/wasm-bindgen"]
        wasm_release = cargo_root["profile"]["wasm-release"]
        assert wasm_release["inherits"] == "release"
        assert wasm_release["opt-level"] == "z"
        crate_toml = tomllib.loads(
            (wasm / "crates/wasm/Cargo.toml").read_text(encoding="utf-8")
        )
        assert "tsify" in crate_toml["dependencies"]
        assert "serde-wasm-bindgen" not in crate_toml["dependencies"]
        assert (
            crate_toml["package"]["metadata"]["wasm-pack"]["profile"]["release"][
                "wasm-opt"
            ]
            is False
        )
        assert "wasm-release" not in crate_toml["package"]["metadata"]["wasm-pack"].get(
            "profile", {}
        )
        toolchain = tomllib.loads(
            (wasm / "rust-toolchain.toml").read_text(encoding="utf-8")
        )
        assert toolchain["toolchain"]["targets"] == ["wasm32-unknown-unknown"]
        mise_cfg = (wasm / ".config/mise/config.toml").read_text(encoding="utf-8")
        assert "awk -F'\"'" in mise_cfg
        assert "--profile wasm-release" in mise_cfg
        assert "--no-opt" in mise_cfg
        assert "tsc --noEmit" in mise_cfg
        assert "node --test crates/wasm/tests/node.test.mjs" in mise_cfg
        answers = yaml.safe_load(
            (wasm / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        wasm_lib = f"{answers['slug'].replace('-', '_')}_wasm"
        assert crate_toml["lib"]["name"] == wasm_lib
        web_rs = (wasm / "crates/wasm/tests/web.rs").read_text(encoding="utf-8")
        assert f"use {wasm_lib} as lib;" in web_rs
        assert "lib::analyze(" in web_rs
        assert "top: Option<f64>" in (wasm / "crates/wasm/src/lib.rs").read_text(
            encoding="utf-8"
        )
        assert 'if [ "${CI:-}" != "true" ]; then' in mise_cfg
        assert "publint --strict" in mise_cfg
        assert "rm -f dist/" in mise_cfg
        ci_jobs = yaml.safe_load(
            (wasm / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        )["jobs"]
        browser_setup = next(
            step
            for step in ci_jobs["wasm-test-browser"]["steps"]
            if "actions/setup" in step.get("uses", "")
        )
        assert "github:WebAssembly/binaryen" in browser_setup["with"]["tools"]
        build_setup = next(
            step
            for step in ci_jobs["wasm-build"]["steps"]
            if "actions/setup" in step.get("uses", "")
        )
        assert "npm:npm" in build_setup["with"]["tools"]
        assert "github:WebAssembly/binaryen" in build_setup["with"]["tools"]

    @pytest.mark.regression
    def test_build_output_is_ignored(self, wasm: Path) -> None:
        """repo:gen ignores pkg/ and node_modules/; the license copies are committed."""
        blocks = tomllib.loads(
            (wasm / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        assert "/crates/wasm/pkg/" in blocks["wasm"]["ignore"]
        assert "/crates/wasm/LICENSE" not in blocks["wasm"]["ignore"]
        assert "node_modules/" in blocks["node"]["ignore"]

    @pytest.mark.regression
    def test_npm_job_follows_the_answers(self, wasm: Path) -> None:
        """An npm job exists only with npm in registries; dry runs need no OIDC."""
        answers = yaml.safe_load(
            (wasm / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        jobs = yaml.safe_load(
            (wasm / ".github/workflows/release.yml").read_text(encoding="utf-8")
        )["jobs"]
        publishes = "npm" in answers.get("registries", [])
        assert ("npm" in jobs) is publishes
        if publishes:
            steps = str(jobs["npm"]["steps"])
            dry = answers.get("npm_dry_run", False)
            assert ("--dry-run" in steps) is dry
            assert ("id-token" in jobs["npm"]["permissions"]) is not dry
            assert "npm" in jobs["github-release"]["needs"]
        stamp = (wasm / ".config/mise/tasks/release/stamp").read_text(encoding="utf-8")
        assert "crates/wasm/package.json" in stamp


class TestWebBlock:
    """The web block's app, its framework files and its Pages wiring."""

    @pytest.fixture
    def web(self, rendered: Path) -> Path:
        """The render, or a skip when the web block is off."""
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        if "web" not in blocks:
            pytest.skip("web block is off for this example")
        return rendered

    @staticmethod
    def _framework(web: Path) -> str:
        answers = yaml.safe_load(
            (web / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        return str(answers.get("web_framework", "next"))

    @pytest.mark.smoke
    def test_framework_files_follow_the_answer(self, web: Path) -> None:
        """Exactly one framework's config, entry page and dependency are rendered."""
        next_app = self._framework(web) == "next"
        app = _folder(web, "web")
        assert (app / "next.config.ts").is_file() is next_app
        assert (app / "src/app/page.tsx").is_file() is next_app
        assert (app / "src/app/not-found.tsx").is_file() is next_app
        assert (app / "astro.config.mjs").is_file() is not next_app
        assert (app / "src/pages/index.astro").is_file() is not next_app
        assert (app / "src/pages/404.astro").is_file() is not next_app
        package = json.loads((app / "package.json").read_text(encoding="utf-8"))
        assert package["private"] is True
        assert ("next" in package["dependencies"]) is next_app
        assert ("astro" in package["dependencies"]) is not next_app

    @pytest.mark.sanity
    def test_typescript_is_strict(self, web: Path) -> None:
        """tsconfig turns on strict mode and the stricter index and optional checks."""
        options = json.loads(
            (_folder(web, "web") / "tsconfig.json").read_text(encoding="utf-8")
        )["compilerOptions"]
        assert options["strict"] is True
        assert options["noUncheckedIndexedAccess"] is True
        assert options["exactOptionalPropertyTypes"] is True
        assert options["erasableSyntaxOnly"] is True

    @pytest.mark.regression
    def test_size_budget_reads_the_build_output(self, web: Path) -> None:
        """size-limit measures the folder the framework builds into; git ignores it."""
        out = "out"
        package = json.loads(
            (_folder(web, "web") / "package.json").read_text(encoding="utf-8")
        )
        assert package["size-limit"] == [
            {"name": "JavaScript", "path": f"{out}/**/*.js", "limit": "200 kB"},
            {"name": "CSS", "path": f"{out}/**/*.css", "limit": "50 kB"},
        ]
        blocks = tomllib.loads(
            (web / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        assert f"/{_prefix(web, 'web')}{out}/" in blocks["web"]["ignore"]

    @pytest.mark.regression
    def test_web_hardening_a11y_and_conditional_docs(self, web: Path) -> None:
        """Web checks WCAG 2.2 AA, 404, telemetry, serve, and gated TypeDoc."""
        answers = yaml.safe_load(
            (web / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        next_app = self._framework(web) == "next"
        has_docs = "docs" in answers["blocks"]
        app = _folder(web, "web")

        if next_app:
            next_cfg = (app / "next.config.ts").read_text(encoding="utf-8")
            assert "typedRoutes: true" in next_cfg
            assert "reactStrictMode" not in next_cfg

        spec = (app / "e2e/home.spec.ts").read_text(encoding="utf-8")
        assert "wcag22aa" in spec
        assert "best-practice" in spec
        assert "./missing-page/" in spec

        assert not (app / "e2e/serve.mjs").exists()
        pw_cfg = (app / "playwright.config.ts").read_text(encoding="utf-8")
        assert "pnpm exec serve out" in pw_cfg
        assert "NO_UPDATE_CHECK" in pw_cfg
        for browser in ("chromium", "firefox", "webkit"):
            assert f'name: "{browser}"' in pw_cfg

        mise_cfg = tomllib.loads(
            (web / ".config/mise/config.toml").read_text(encoding="utf-8")
        )
        telemetry_key = (
            "NEXT_TELEMETRY_DISABLED" if next_app else "ASTRO_TELEMETRY_DISABLED"
        )
        assert mise_cfg["env"][telemetry_key] == "1"
        assert "web:docs" in mise_cfg["tasks"]
        e2e_run = mise_cfg["tasks"]["web:test-e2e"]["run"]
        assert "--project=chromium" in e2e_run
        assert "chromium firefox webkit" in e2e_run
        assert "size-limit --ignore-missing" in mise_cfg["tasks"]["web:build"]["run"]

        env_example = (web / ".env.example").read_text(encoding="utf-8")
        assert "WEB_BASE_PATH=" in env_example
        assert "WEB_E2E_SKIP_BUILD=" in env_example

        package = json.loads((app / "package.json").read_text(encoding="utf-8"))
        assert (app / "typedoc.json").is_file() is has_docs
        assert ("typedoc" in package["devDependencies"]) is has_docs
        assert "serve" in package["devDependencies"]

        ci_text = (web / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        assert "playwright install --with-deps chromium firefox webkit" in ci_text
        blocks = tomllib.loads(
            (web / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        assert "wasm" not in blocks["web"]["uses"]
        if "contract" in blocks:
            assert blocks["web"]["uses"] == ["contract"]
        web_build_yaml = yaml.safe_dump(yaml.safe_load(ci_text)["jobs"]["web-build"])
        assert "rust-cache" not in web_build_yaml
        assert "setup-uv" not in web_build_yaml

    @pytest.mark.regression
    def test_pages_deploys_the_app_and_scores_static_site(self, web: Path) -> None:
        """With Pages, main deploys /app/ and CI scores static web-out."""
        answers = yaml.safe_load(
            (web / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        pages = "docs" in answers["blocks"] and answers.get("pages", False)
        previews = web / ".github/workflows/previews.yml"
        assert previews.is_file() is pages
        main = (web / ".github/workflows/main.yml").read_text(encoding="utf-8")
        assert ("web:deploy --push" in main) is pages
        ci_text = (web / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        assert "lhci autorun --collect.staticDistDir=./out" in ci_text
        config = json.loads(
            (_folder(web, "web") / "lighthouserc.json").read_text(encoding="utf-8")
        )
        # Reports stay in the run's artifacts, never on a public server.
        assert config["ci"]["upload"]["target"] == "filesystem"
        if pages:
            text = previews.read_text(encoding="utf-8")
            assert "web:preview" not in text
            assert "lhci autorun" not in text


class TestSettings:
    """settings.toml renders every A2.15 area for repo:apply."""

    @pytest.mark.smoke
    def test_settings_areas(self, rendered: Path) -> None:
        """The settings file names the repo and holds each area's table."""
        settings = tomllib.loads(
            (rendered / ".github/settings.toml").read_text(encoding="utf-8")
        )
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        assert settings["repo"] == f"{answers['owner']}/{answers['repo_name']}"
        for area in ("repository", "security", "actions", "environments", "rulesets"):
            assert settings[area], area
        assert settings["rulesets"]["main"]["required_status_checks"] == [
            "ci-ok",
            "pr | hygiene",
        ]
        assert settings["repository"]["allow_merge_commit"] is False

    @pytest.mark.regression
    def test_maintainer_owns_reviews(self, rendered: Path) -> None:
        """CODEOWNERS and release approvals name the maintainer, a team for an org."""
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        maintainer = answers["maintainer"]
        settings = tomllib.loads(
            (rendered / ".github/settings.toml").read_text(encoding="utf-8")
        )
        assert settings["environments"]["release"]["reviewers"] == [maintainer]
        # repo:gen writes CODEOWNERS from each block's owners in blocks.toml.
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        owners = {
            block["owners"]
            for block in blocks.values()
            if isinstance(block, dict) and "owners" in block
        }
        assert owners == {f"@{maintainer}"}


class TestSnapshots:
    """Every example render matches its committed snapshot (A4.10)."""

    @pytest.mark.smoke
    def test_snapshot_directories_match_examples(self) -> None:
        """Every example in examples/ has a snapshot directory and vice versa."""
        snapshots = {p.name for p in SNAPSHOTS_DIR.iterdir() if p.is_dir()}
        examples = {p.parent.name for p in EXAMPLES_DIR.glob("*/answers.yml")}
        assert snapshots == examples

    @pytest.mark.smoke
    def test_matches_snapshot(self, rendered: Path) -> None:
        """A change to rendered output must come with `mise run snapshots`."""
        if not (EXAMPLES_DIR / rendered.name / "answers.yml").is_file():
            pytest.skip("variants have no snapshot")
        problems = compare_snapshot(rendered.name, rendered)
        assert not problems, (
            "render differs from tests/snapshots/; run `mise run snapshots` and "
            "review the diff:\n" + "\n".join(problems[:50])
        )

    @pytest.mark.sanity
    def test_snapshot_ruff_lint_and_format(self) -> None:
        """Every snapshot passes ruff check and format --check without writing cache."""
        repo_root = EXAMPLES_DIR.parent
        for snap in sorted(p for p in SNAPSHOTS_DIR.iterdir() if p.is_dir()):
            config = (
                snap / "pyproject.toml"
                if (snap / "pyproject.toml").is_file()
                else repo_root / "pyproject.toml"
            )
            for args in (
                ("check", "--no-cache", "--config", str(config), "."),
                ("format", "--check", "--no-cache", "--config", str(config), "."),
            ):
                result = subprocess.run(
                    [sys.executable, "-m", "ruff", *args],
                    cwd=snap,
                    capture_output=True,
                    text=True,
                    check=False,
                    timeout=30,
                )
                assert result.returncode == 0, (
                    f"{snap.name} ruff {' '.join(args[:2])} failed:\n"
                    f"{result.stdout}\n{result.stderr}"
                )

    @pytest.mark.sanity
    def test_snapshot_dclint(self) -> None:
        """Every OCI snapshot passes dclint on its compose files when dclint exists."""
        dclint = shutil.which("dclint")
        if dclint is None:
            pytest.skip("dclint binary is not installed offline")
        for snap in sorted(p for p in SNAPSHOTS_DIR.iterdir() if p.is_dir()):
            if not (snap / ".config/dclint.yaml").is_file():
                continue
            compose_files = [
                rel
                for rel in (
                    "compose.yaml",
                    "compose.override.yaml",
                    "compose.deploy.yaml",
                    "examples/compose.yaml",
                )
                if (snap / rel).is_file()
            ]
            if not compose_files:
                continue
            result = subprocess.run(
                [dclint, "--config", ".config/dclint.yaml", *compose_files],
                cwd=snap,
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
            assert result.returncode == 0, (
                f"{snap.name} dclint failed:\n{result.stdout}\n{result.stderr}"
            )


class TestShellPortability:
    """Shell tasks run on macOS's Bash 3.2 as well as Linux (DEVELOPING.md)."""

    BASH4_ONLY = re.compile(
        r"\b(mapfile|readarray|coproc)\b|declare -A|local -n|\$\{\w+(,,|\^\^)"
        r"|shopt\s+-s\s+globstar\b|&>>|\|&|(?<!\+)\"\$\{\w+\[@\]\}\""
    )

    @pytest.mark.sanity
    def test_no_bash4_constructs(self, rendered: Path) -> None:
        """No mapfile, associative arrays, case filters or bare empty-array use."""
        offenders = []
        for path in (rendered / ".config/mise/tasks").rglob("*"):
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8")
            if not (text.startswith("#!/usr/bin/env bash") or path.suffix == ".sh"):
                continue
            for number, line in enumerate(text.splitlines(), 1):
                if not line.lstrip().startswith("#") and self.BASH4_ONLY.search(line):
                    offenders.append(
                        f"{path.relative_to(rendered)}:{number}: {line.strip()}"
                    )
        assert not offenders, "\n".join(offenders)

    BASHISM = re.compile(r"\b\w+\+?=\(|\[\[ |<\(|pipefail|\$\{\w+\[@\]")

    @staticmethod
    def _inline_tasks(rendered: Path) -> dict[str, str]:
        files = [
            rendered / ".config/mise/config.toml",
            *(rendered / ".config/mise/conf.d").glob("*.toml"),
        ]
        scripts = {}
        for path in files:
            if not path.is_file():
                continue
            for name, task in (
                tomllib.loads(path.read_text(encoding="utf-8")).get("tasks", {}).items()
            ):
                run = task.get("run", "") if isinstance(task, dict) else ""
                scripts[f"{path.name}:{name}"] = (
                    "\n".join(run) if isinstance(run, list) else run
                )
        return scripts

    @pytest.mark.sanity
    def test_inline_bash_tasks_say_so(self, rendered: Path) -> None:
        """mise runs inline tasks with sh: Bash syntax needs a bash shebang."""
        offenders = [
            name
            for name, script in self._inline_tasks(rendered).items()
            if self.BASHISM.search(script)
            and not script.startswith("#!/usr/bin/env bash")
        ]
        assert not offenders, offenders

    @pytest.mark.sanity
    def test_inline_bash_tasks_are_bash32(self, rendered: Path) -> None:
        """Inline Bash tasks avoid Bash 4 constructs too."""
        offenders = [
            f"{name}: {line.strip()}"
            for name, script in self._inline_tasks(rendered).items()
            if script.startswith("#!/usr/bin/env bash")
            for line in script.splitlines()
            if not line.lstrip().startswith("#") and self.BASH4_ONLY.search(line)
        ]
        assert not offenders, "\n".join(offenders)

    @pytest.mark.regression
    def test_inline_tasks_render_in_tera(self, rendered: Path) -> None:
        """mise renders inline scripts with Tera: only its own variables use braces."""
        offenders = [
            f"{name}: {match}"
            for name, script in self._inline_tasks(rendered).items()
            for match in re.findall(r"\{[{%]-?\s*([^}%]*)", script)
            if not re.match(
                r"(vars|env|config_root|cwd|arg|option|flag|usage)\b", match
            )
        ]
        assert not offenders, "\n".join(offenders)


class TestApiBlock:
    """The api block's workspace member, image, compose service and CI jobs."""

    @pytest.fixture
    def api(self, rendered: Path) -> Path:
        """The render, or a skip when the api block is off."""
        if not (rendered / "apps/api").is_dir():
            pytest.skip("api block is off for this example")
        return rendered

    @pytest.mark.regression
    def test_single_package_web_has_no_apps_dir(self, rendered: Path) -> None:
        """G1: single-package web renders keep apps/ absent when api/desktop are off."""
        enabled = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        if "web" not in enabled or _folder(rendered, "web") != rendered:
            pytest.skip("single-package web size only")
        assert (rendered / "package.json").is_file()
        if not ({"api", "desktop"} & set(enabled)):
            assert not (rendered / "apps").exists()

    @pytest.mark.smoke
    def test_workspace_member(self, api: Path) -> None:
        """apps/api joins the uv workspace and depends on the Python package."""
        root = tomllib.loads((api / "pyproject.toml").read_text(encoding="utf-8"))
        assert "apps/api" in root["tool"]["uv"]["workspace"]["members"]
        member = tomllib.loads(
            (api / "apps/api/pyproject.toml").read_text(encoding="utf-8")
        )
        py_dir = _folder(api, "python")
        slug = tomllib.loads((py_dir / "pyproject.toml").read_text(encoding="utf-8"))[
            "project"
        ]["name"]
        assert member["project"]["name"] == f"{slug}-api"
        assert slug in member["project"]["dependencies"]
        assert member["tool"]["uv"]["sources"][slug] == {"workspace": True}
        assert "Private :: Do Not Upload" in member["project"]["classifiers"]
        assert member["project"]["license"] == "Apache-2.0"
        assert member["project"]["license-files"] == ["LICENSE", "NOTICE"]
        mise = tomllib.loads(
            (api / ".config/mise/config.toml").read_text(encoding="utf-8")
        )
        assert "--all-packages" in mise["tasks"]["python:setup"]["run"]

    @pytest.mark.sanity
    def test_image_and_compose(self, api: Path) -> None:
        """The API image installs wheels over frozen dependencies; compose runs it."""
        dockerfile = (api / "apps/api/Dockerfile").read_text(encoding="utf-8")
        assert "uv sync --frozen --package" in dockerfile
        assert "target=apps/api/pyproject.toml" in dockerfile
        assert "COPY LICENSE NOTICE /usr/share/doc/" in dockerfile
        ignore = (api / ".dockerignore").read_text(encoding="utf-8")
        assert "!apps/api/pyproject.toml" in ignore
        compose = yaml.safe_load((api / "compose.yaml").read_text(encoding="utf-8"))
        assert compose["services"]["api"]["image"].endswith("-api:${IMAGE_TAG:-dev}")
        assert compose["services"]["api"]["read_only"] is True

    @pytest.mark.sanity
    def test_ci_and_release_jobs(self, api: Path) -> None:
        """CI lints, tests and builds the API; main and releases push its image."""
        jobs = yaml.safe_load(
            (api / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        )["jobs"]
        assert {"api-quality", "api-test", "api-build"} <= set(jobs)
        answers = yaml.safe_load(
            (api / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        release = yaml.safe_load(
            (api / ".github/workflows/release.yml").read_text(encoding="utf-8")
        )["jobs"]
        assert ("ghcr-api" in release) is ("ghcr" in answers["registries"])

    @pytest.mark.regression
    def test_root_image_reads_every_member(self, api: Path) -> None:
        """With workspace members, the root image syncs frozen with their manifests."""
        dockerfile = (api / "Dockerfile").read_text(encoding="utf-8")
        py_dir = _folder(api, "python")
        if py_dir != api:
            assert "uv sync --frozen --package " in dockerfile
            assert "--no-install-workspace" in dockerfile
            assert "target=packages/python/pyproject.toml" in dockerfile
        else:
            assert "uv sync --frozen --no-install-project" in dockerfile
        assert "target=apps/api/pyproject.toml" in dockerfile

    @pytest.mark.sanity
    def test_runtime_guardrails_and_deploy_guide(self, api: Path) -> None:
        """The API sets body limits, docs toggle, workers, drain, and Compose docs."""
        pkg = next((api / "apps/api/src").glob("*_api"))
        init_text = (pkg / "__init__.py").read_text(encoding="utf-8")
        settings_text = (pkg / "settings.py").read_text(encoding="utf-8")
        main_text = (pkg / "__main__.py").read_text(encoding="utf-8")
        assert "max_body_size=" in init_text
        assert "docs_enabled" in settings_text
        assert "WEB_CONCURRENCY" in settings_text
        assert "timeout_graceful_shutdown=30" in main_text
        deploy = api / "docs/guides/deploy.md"
        if deploy.is_file():
            assert (
                "docker compose -f compose.yaml -f compose.deploy.yaml up -d"
                in deploy.read_text(encoding="utf-8")
            )


class TestContractBlock:
    """The contract block's generated client package and the web app's save path."""

    @pytest.fixture
    def contract(self, rendered: Path) -> Path:
        """The render, or a skip when the contract block is off."""
        if not (rendered / "packages/client").is_dir():
            pytest.skip("contract block is off for this example")
        return rendered

    @pytest.mark.smoke
    def test_client_package(self, contract: Path) -> None:
        """A private workspace member generated from the API's committed schema."""
        manifest = json.loads(
            (contract / "packages/client/package.json").read_text(encoding="utf-8")
        )
        assert manifest["name"].endswith("-client")
        assert manifest["private"] is True
        assert manifest["dependencies"] == {"valibot": "catalog:"}
        assert manifest["exports"]["."]["default"] == "./dist/index.js"
        config = (contract / "packages/client/openapi-ts.config.ts").read_text(
            encoding="utf-8"
        )
        assert '"../../apps/api/openapi.json"' in config
        assert 'importFileExtension: ".js"' in config
        assert '"valibot"' in config
        assert "validator: true" in config
        index_ts = (contract / "packages/client/src/index.ts").read_text(
            encoding="utf-8"
        )
        assert './generated/valibot.gen.js"' in index_ts
        tsconfig_build = json.loads(
            (contract / "packages/client/tsconfig.build.json").read_text(
                encoding="utf-8"
            )
        )
        assert tsconfig_build["compilerOptions"]["declarationMap"] is True
        mise_cfg = tomllib.loads(
            (contract / ".config/mise/config.toml").read_text(encoding="utf-8")
        )
        contract_gen = mise_cfg["tasks"]["contract:gen"]
        assert "../../pnpm-lock.yaml" in contract_gen["sources"]
        assert "rm -rf src/generated" in contract_gen["run"]
        assert "rm -rf dist" in mise_cfg["tasks"]["contract:build"]["run"]
        workspace = yaml.safe_load(
            (contract / "pnpm-workspace.yaml").read_text(encoding="utf-8")
        )
        assert "packages/client" in workspace["packages"]
        assert "valibot" in workspace["catalog"]

    @pytest.mark.sanity
    def test_generated_code_is_never_committed(self, contract: Path) -> None:
        """src/generated and dist are ignored, covered by REUSE and skipped by oxc."""
        blocks = tomllib.loads(
            (contract / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        ignore = blocks["contract"]["ignore"]
        assert ignore == [
            "/packages/client/src/generated/",
            "/packages/client/dist/",
            "/packages/client/coverage/",
        ]
        reuse = tomllib.loads((contract / "REUSE.toml").read_text(encoding="utf-8"))
        paths = {path for note in reuse["annotations"] for path in note["path"]}
        assert "packages/client/src/generated/**" in paths
        oxfmt = json.loads(
            (contract / ".config/oxfmtrc.json").read_text(encoding="utf-8")
        )
        assert "packages/client/src/generated/**" in oxfmt["ignorePatterns"]

    @pytest.mark.sanity
    def test_web_saves_through_the_client(self, contract: Path) -> None:
        """With web and db, the app uses the client and Playwright runs the API."""
        if (
            not (contract / "apps/web").is_dir()
            or not (contract / "apps/api/migrations").is_dir()
        ):
            pytest.skip("the save path needs the web and db blocks")
        client = json.loads(
            (contract / "packages/client/package.json").read_text(encoding="utf-8")
        )["name"]
        web = json.loads(
            (contract / "apps/web/package.json").read_text(encoding="utf-8")
        )
        assert web["dependencies"][client] == "workspace:*"
        playwright = (contract / "apps/web/playwright.config.ts").read_text(
            encoding="utf-8"
        )
        assert "alembic upgrade head" in playwright
        assert "API_CORS_ORIGINS" in playwright
        mise = tomllib.loads(
            (contract / ".config/mise/config.toml").read_text(encoding="utf-8")
        )
        assert mise["tasks"]["web:types"]["depends"] == ["contract:build"]
        assert "WEB_API_URL=" in mise["tasks"]["web:test-e2e"]["run"]

    @pytest.mark.regression
    def test_operations_are_named_after_their_functions(self, contract: Path) -> None:
        """The API names operations by route function, so the client reads health()."""
        source = next((contract / "apps/api/src").glob("*_api/__init__.py"))
        init_text = source.read_text(encoding="utf-8")
        assert "generate_unique_id_function=_operation_id" in init_text
        blocks = tomllib.loads(
            (contract / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        if "db" in blocks:
            assert "class ErrorDetail(BaseModel):" in init_text
            assert "503:" in init_text
            assert "404:" in init_text
        app_tests = (contract / "apps/api/tests/test_app.py").read_text(
            encoding="utf-8"
        )
        assert 'operation["operationId"]' in app_tests


class TestNotebooksBlock:
    """The notebooks block's marimo apps, dependency group and lint rules."""

    @pytest.fixture
    def notebooks(self, rendered: Path) -> Path:
        """The render, or a skip when the notebooks block is off."""
        if not (rendered / "notebooks").is_dir():
            pytest.skip("notebooks block is off for this example")
        return rendered

    @pytest.mark.smoke
    def test_notebooks_are_marimo_apps(self, notebooks: Path) -> None:
        """Every notebook is a marimo app that runs as a script."""
        files = sorted((notebooks / "notebooks").glob("*.py"))
        assert [path.name for path in files][:1] == ["explore.py"]
        for path in files:
            text = path.read_text(encoding="utf-8")
            assert "app = marimo.App(" in text, path.name
            assert text.rstrip().endswith("app.run()"), path.name

    @pytest.mark.sanity
    def test_dependency_group(self, notebooks: Path) -> None:
        """marimo and altair come from a notebooks group that dev includes."""
        pyproject = tomllib.loads(
            (notebooks / "pyproject.toml").read_text(encoding="utf-8")
        )
        groups = pyproject["dependency-groups"]
        names = {dep.split(">")[0] for dep in groups["notebooks"]}
        assert names == {"marimo", "altair"}
        assert {"include-group": "notebooks"} in groups["dev"]
        marimo = pyproject["tool"]["marimo"]
        assert marimo["formatting"]["line_length"] == 88
        assert marimo["package_management"]["manager"] == "uv"
        assert marimo["diagnostics"]["enabled"] is True
        assert marimo["language_servers"]["ty"]["enabled"] is True

    @pytest.mark.sanity
    def test_tasks_ci_and_env_docs(self, notebooks: Path) -> None:
        """notebooks:run, fail-fast CI quality gate, and API_URL docs stay wired."""
        mise_tasks = tomllib.loads(
            (notebooks / ".config/mise/config.toml").read_text(encoding="utf-8")
        )["tasks"]
        assert "notebooks:run" in mise_tasks
        assert "--all-packages" in mise_tasks["notebooks:lint"]["run"]
        readme = (notebooks / "notebooks/README.md").read_text(encoding="utf-8")
        assert "notebooks:run" in readme

        ci_jobs = yaml.safe_load(
            (notebooks / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        )["jobs"]
        assert (
            "needs.changes.outputs.notebooks == 'true'"
            in ci_jobs["python-quality"]["if"]
        )
        py_runs = [s.get("run") for s in ci_jobs["python-quality"]["steps"]]
        assert "mise run notebooks:lint" in py_runs
        nb_runs = [s.get("run") for s in ci_jobs["notebooks-test"]["steps"]]
        assert "mise run notebooks:lint" not in nb_runs
        assert "mise run notebooks:test-int" in nb_runs

        if (notebooks / "apps/api").is_dir():
            env_text = (notebooks / ".env.example").read_text(encoding="utf-8")
            assert "# API_URL=" in env_text

    @pytest.mark.sanity
    def test_gitignore_scoping(self, rendered: Path) -> None:
        """Marimo ignores belong solely in notebooks-enabled repositories."""
        gitignore = (rendered / ".gitignore").read_text(encoding="utf-8")
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        assert "marimo/_static/" not in gitignore
        assert "marimo/_lsp/" not in gitignore
        assert "__marimo__/" not in gitignore
        if (rendered / "notebooks").is_dir():
            assert "__marimo__/" in blocks["notebooks"]["ignore"]
            assert "/notebooks/__marimo__/" in blocks["notebooks"]["ignore"]
        else:
            assert "notebooks" not in blocks


class TestDesktopBlock:
    """The desktop block's Tauri app, its own Cargo workspace and release job."""

    @pytest.fixture
    def desktop(self, rendered: Path) -> Path:
        """The render, or a skip when the desktop block is off."""
        if not (rendered / "apps/desktop").is_dir():
            pytest.skip("desktop block is off for this example")
        return rendered

    @pytest.mark.smoke
    def test_tauri_config(self, desktop: Path) -> None:
        """Window loads the web build with locked caps and ad-hoc signing."""
        config = json.loads(
            (desktop / "apps/desktop/src-tauri/tauri.conf.json").read_text(
                encoding="utf-8"
            )
        )
        app = _folder(desktop, "web")
        out = "out"
        src_tauri = desktop / "apps/desktop/src-tauri"
        assert (src_tauri / config["build"]["frontendDist"]).resolve() == (
            app / out
        ).resolve()
        assert (
            config["build"]["beforeBuildCommand"]
            == "mise run --quiet --skip-deps desktop:web"
        )
        assert config["build"]["removeUnusedCommands"] is True
        assert config["app"]["security"]["capabilities"] == ["default"]
        assert re.fullmatch(r"io\.github\.[a-z0-9-]+\.[a-z0-9-]+", config["identifier"])
        assert config["bundle"]["license"] == "Apache-2.0"
        assert config["bundle"]["licenseFile"] == "../../../LICENSE"
        assert config["bundle"]["macOS"] == {"signingIdentity": "-"}
        for icon in config["bundle"]["icon"]:
            assert (desktop / "apps/desktop/src-tauri" / icon).is_file(), icon
        default_cap = json.loads(
            (desktop / "apps/desktop/src-tauri/capabilities/default.json").read_text(
                encoding="utf-8"
            )
        )
        assert default_cap["local"] is True
        assert default_cap["permissions"] == ["core:default"]

    @pytest.mark.sanity
    def test_own_cargo_workspace(self, desktop: Path) -> None:
        """src-tauri has an isolated workspace, release profile, test, and env docs."""
        crate = tomllib.loads(
            (desktop / "apps/desktop/src-tauri/Cargo.toml").read_text(encoding="utf-8")
        )
        assert "workspace" in crate
        assert crate["package"]["publish"] is False
        assert crate["profile"]["release"]["panic"] == "abort"
        assert crate["dependencies"]["tauri"]["version"] == "2.12.7"
        assert crate["build-dependencies"]["tauri-build"]["version"] == "2.7.6"
        assert crate["dev-dependencies"]["tauri"] == {
            "version": "2.12.7",
            "features": ["test"],
        }
        lib_rs = (desktop / "apps/desktop/src-tauri/src/lib.rs").read_text(
            encoding="utf-8"
        )
        assert "tauri::test::mock_builder()" in lib_rs
        root = tomllib.loads((desktop / "Cargo.toml").read_text(encoding="utf-8"))
        assert "apps/desktop/src-tauri" not in root["workspace"].get("members", [])
        stamp = (desktop / ".config/mise/tasks/release/stamp").read_text(
            encoding="utf-8"
        )
        assert "apps/desktop/src-tauri" in stamp
        blocks = tomllib.loads(
            (desktop / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        assert blocks["desktop"]["ecosystems"] == ["cargo@apps/desktop/src-tauri"]
        assert {"file", "wget"} <= set(blocks["desktop"]["system"])
        env_example = (desktop / ".env.example").read_text(encoding="utf-8")
        for key in ("DESKTOP_BUNDLES=", "DESKTOP_TARGET=", "DESKTOP_BUILD="):
            assert key in env_example

    @pytest.mark.sanity
    def test_ci_and_release_jobs(self, desktop: Path) -> None:
        """CI builds desktop across OS matrices; releases build 5 platform targets."""
        ci_text = (desktop / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        jobs = yaml.safe_load(ci_text)["jobs"]
        desktop_build = jobs["desktop-build"]
        assert "desktop-build" in jobs
        assert "inputs.matrix" in desktop_build["strategy"]["matrix"]["os"]
        steps_yaml = yaml.safe_dump(desktop_build["steps"])
        assert "Create the Python environment pyo3 builds against" not in steps_yaml
        assert "report-build-desktop-build-" in steps_yaml

        release_text = (desktop / ".github/workflows/release.yml").read_text(
            encoding="utf-8"
        )
        release = yaml.safe_load(release_text)["jobs"]
        targets = release["desktop"]["strategy"]["matrix"]["include"]
        assert targets == [
            {
                "name": "linux-x86_64",
                "os": "ubuntu-22.04",
                "target": "",
                "bundles": "",
            },
            {
                "name": "linux-aarch64",
                "os": "ubuntu-22.04-arm",
                "target": "",
                "bundles": "",
            },
            {
                "name": "macos-universal",
                "os": "macos-26",
                "target": "universal-apple-darwin",
                "bundles": "",
            },
            {
                "name": "windows-x64",
                "os": "windows-2025",
                "target": "",
                "bundles": "",
            },
            {
                "name": "windows-arm64",
                "os": "windows-11-arm",
                "target": "",
                "bundles": "nsis",
            },
        ]
        release_steps_yaml = yaml.safe_dump(release["desktop"]["steps"])
        assert "ports.ubuntu.com" in release_steps_yaml
        assert (
            "Create the Python environment pyo3 builds against"
            not in release_steps_yaml
        )
        assert "*/release/bundle/*" in release_steps_yaml
        assert "desktop" in release["approve"]["needs"]


class TestDbBlock:
    """The db block's migrations, compose service, strip step and CI jobs."""

    @pytest.fixture
    def db(self, rendered: Path) -> Path:
        """The render, or a skip when the db block is off."""
        if not (rendered / "apps/api/migrations").is_dir():
            pytest.skip("db block is off for this example")
        return rendered

    @pytest.mark.smoke
    def test_migrations(self, db: Path) -> None:
        """Alembic finds the migrations and the first one creates the demo table."""
        ini = (db / "apps/api/alembic.ini").read_text(encoding="utf-8")
        assert "script_location = %(here)s/migrations" in ini
        first = (db / "apps/api/migrations/versions/0001_create_analyses.py").read_text(
            encoding="utf-8"
        )
        assert 'op.create_table(\n        "analyses"' in first
        assert 'op.f("pk_analyses")' in first
        env_text = (db / "apps/api/migrations/env.py").read_text(encoding="utf-8")
        assert "compare_server_default=True" in env_text
        assert "run_async_migrations" in env_text
        assert (db / "apps/api/migrations/versions/README.md").is_file()
        blocks_cfg = tomllib.loads(
            (db / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        assert "apps/api/src/*/migrate.py" in blocks_cfg["db"]["paths"]
        member = tomllib.loads(
            (db / "apps/api/pyproject.toml").read_text(encoding="utf-8")
        )
        names = {
            dep.split(">")[0].split("[")[0] for dep in member["project"]["dependencies"]
        }
        assert {"sqlalchemy", "aiosqlite", "alembic", "psycopg"} <= names
        assert "sqlmodel" not in names

    @pytest.mark.sanity
    def test_compose_database(self, db: Path) -> None:
        """compose runs Postgres, migrates it once ready, then starts the API."""
        compose = yaml.safe_load((db / "compose.yaml").read_text(encoding="utf-8"))
        service = compose["services"]["db"]
        assert service["image"].startswith("dhi.io/postgres:")
        assert service["healthcheck"]["test"][1] == "pg_isready"
        assert "db-data" in compose["volumes"]
        migrate = compose["services"]["migrate"]
        assert migrate["depends_on"]["db"]["condition"] == "service_healthy"
        assert migrate["entrypoint"] == [f"{db.name}-api-migrate"] or migrate[
            "entrypoint"
        ][0].endswith("-api-migrate")
        api = compose["services"]["api"]
        assert (
            api["depends_on"]["migrate"]["condition"]
            == "service_completed_successfully"
        )
        assert api["environment"]["DATABASE_URL"].startswith("postgresql+psycopg://")

    @pytest.mark.sanity
    def test_ci_jobs(self, db: Path) -> None:
        """CI checks the migrations against the models, on SQLite and on Postgres."""
        jobs = yaml.safe_load(
            (db / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        )["jobs"]
        assert {"db-quality", "db-test", "db-test-e2e"} <= set(jobs)
        assert jobs["db-test-e2e"]["environment"] == "dhi"

    @pytest.mark.regression
    def test_strip_refreshes_the_schema(self, db: Path) -> None:
        """Stripping the demo routes rewrites openapi.json, so api:lint stays green."""
        strip = (db / ".config/mise/tasks/hello-agentic/strip").read_text(
            encoding="utf-8"
        )
        assert '["mise", "run", "api:openapi"]' in strip


def _assert_all_structured_files_parse(rendered: Path) -> None:
    """Parse every TOML, YAML, JSON, and Python file in ``rendered``."""
    for path in sorted(rendered.rglob("*")):
        if not path.is_file() or ".git" in path.parts:
            continue
        if path.suffix not in {".toml", ".yml", ".yaml", ".json", ".py"}:
            continue
        raw = path.read_text(encoding="utf-8")
        if path.suffix == ".toml":
            tomllib.loads(raw)
        elif path.suffix in {".yml", ".yaml"}:
            yaml.safe_load(raw)
        elif path.suffix == ".json":
            json.loads(raw)
        elif path.suffix == ".py":
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", (DeprecationWarning, SyntaxWarning))
                ast.parse(raw, filename=str(path))


_SURROGATE_ESCAPE_RE = re.compile(r"\\ud[89a-f][0-9a-f]{2}", re.IGNORECASE)


def _assert_utf8_strings(value: object, context: Path) -> None:
    """Verify every string inside ``value`` encodes cleanly as UTF-8."""
    if isinstance(value, str):
        try:
            value.encode("utf-8")
        except UnicodeEncodeError as error:
            raise AssertionError(
                f"{context}: invalid UTF-8 string {value!r}: {error}"
            ) from error
    elif isinstance(value, dict):
        for key, item in value.items():
            _assert_utf8_strings(key, context)
            _assert_utf8_strings(item, context)
    elif isinstance(value, list):
        for item in value:
            _assert_utf8_strings(item, context)


def _assert_docs_frontmatter_and_comments(
    rendered: Path, project_name: str, description: str
) -> None:
    """Verify docs markdown frontmatter, period deduplication, SVGs, and comments."""
    for rel in (
        "concepts/text-statistics.md",
        "getting-started/installation.md",
        "guides/deploy.md",
        "project/adopters.md",
        "project/roadmap.md",
        "reference/errors.md",
    ):
        assert (rendered / "docs" / rel).is_file(), rel
    for md_path in sorted((rendered / "docs").rglob("*.md")):
        text = md_path.read_text(encoding="utf-8")
        assert text.startswith("---\n"), md_path
        head = text.split("\n---\n", 1)[0][4:]
        assert not _SURROGATE_ESCAPE_RE.search(head), (
            f"{md_path}: UTF-16 surrogate escape in YAML frontmatter"
        )
        front = yaml.safe_load(head)
        assert isinstance(front, dict), md_path
        _assert_utf8_strings(front, md_path)
        assert isinstance(front.get("title"), str), md_path
        assert front["title"], md_path
        front["title"].encode("utf-8")
        assert isinstance(front.get("description"), str), md_path
        assert front["description"], md_path
        front["description"].encode("utf-8")
    index_front = yaml.safe_load(
        (rendered / "docs/index.md")
        .read_text(encoding="utf-8")
        .split("\n---\n", 1)[0][4:]
    )
    assert index_front["title"] == project_name
    assert index_front["description"] == description

    for rel in (
        "README.md",
        "docs/index.md",
        "docs/getting-started/index.md",
        "docs/blog/posts/introducing.md",
    ):
        assert f"{description}." not in (rendered / rel).read_text(encoding="utf-8"), (
            rel
        )

    for svg in sorted((rendered / "docs/assets").glob("*.svg")):
        expat.ParserCreate().Parse(svg.read_text(encoding="utf-8"), True)
    comment_re = re.compile(r"<!--(.*?)-->", re.DOTALL)
    for rel in (
        "docs/assets/favicon.svg",
        "docs/assets/logo-dark.svg",
        "docs/assets/logo-light.svg",
        "docs/overrides/partials/integrations/analytics/custom.html",
        "docs/index.md",
        "README.md",
        "DEVELOPING.md",
    ):
        body = (rendered / rel).read_text(encoding="utf-8")
        for match in comment_re.finditer(body):
            assert "--" not in match.group(1), f"{rel}: {match.group(1)!r}"


def _assert_special_desktop_and_docker(rendered: Path, project_name: str) -> None:
    """Verify Tauri, Rust, and Dockerfile escaping under special characters."""
    tauri = json.loads(
        (rendered / "apps/desktop/src-tauri/tauri.conf.json").read_text(
            encoding="utf-8"
        )
    )
    assert tauri["identifier"] == "io.github.acmeorg.app-desktop"
    assert tauri["app"]["windows"][0]["title"] == project_name
    assert not (set(tauri["productName"]) & set(r'\/:*?"<>|'))
    desktop_cargo = tomllib.loads(
        (rendered / "apps/desktop/src-tauri/Cargo.toml").read_text(encoding="utf-8")
    )
    assert desktop_cargo["package"]["description"] == f"Desktop app of {project_name}"
    lib_rs = (rendered / "apps/desktop/src-tauri/src/lib.rs").read_text(
        encoding="utf-8"
    )
    assert f"pub const PRODUCT: &str = {fmt.rust_str(project_name)};" in lib_rs
    assert "\\u00" not in lib_rs
    for rel in ("Dockerfile", "apps/api/Dockerfile"):
        df_text = (rendered / rel).read_text(encoding="utf-8")
        for esc in ("\\u0027", "\\u0026", "\\u003c", "\\u003e"):
            assert esc not in df_text, f"{rel} leaked {esc}"


class TestSpecialCharactersAndMetadata:
    """Special-character escaping, XML/HTML comments, CITATION, and metadata."""

    @pytest.mark.regression
    def test_special_chars_frontmatter_xml_comments_and_metadata(
        self, tmp_path: Path
    ) -> None:
        """Special chars render valid YAML, XML, TOML, JSON, Python, Rust, Docker."""
        project_name = 'Mark\'s "Café" & Co \\ -- <v1> 🚀'
        description = 'Line: "one" & \\two — 🚀.'
        author_name = "Acme, Inc. 🚀"
        citation_title = 'Paper: "Quoted" & \\ Café 🚀'
        rendered = render_example(
            "polyglot",
            destination=tmp_path / "special",
            skip_tasks=True,
            overrides={
                "project_name": project_name,
                "description": description,
                "slug": "app",
                "owner": "AcmeOrg",
                "author_name": author_name,
                "license_holder": 'Acme, Inc. & "Co" \\ 🚀',
                "docs_blog": True,
                "roadmap": True,
                "docs_errors_page": True,
                "docs_analytics": True,
                "docs_analytics_provider": "custom",
                "preferred_citation": {
                    "type": "article",
                    "title": citation_title,
                    "authors": [{"family-names": "Doe", "given-names": "Jane"}],
                    "year": 2026,
                },
            },
        )
        _assert_all_structured_files_parse(rendered)
        _assert_docs_frontmatter_and_comments(rendered, project_name, description)

        community = tomllib.loads(
            (rendered / ".config/community.toml").read_text(encoding="utf-8")
        )
        _assert_utf8_strings(community, rendered / ".config/community.toml")
        assert community["maintainers"][0]["name"] == author_name

        answers_text = (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        assert not _SURROGATE_ESCAPE_RE.search(answers_text)
        answers = yaml.safe_load(answers_text)
        _assert_utf8_strings(answers, rendered / ".copier-answers.yml")
        assert answers["author_name"] == author_name
        assert answers["maintainers"][0]["name"] == author_name

        zensical = tomllib.loads(
            (rendered / "zensical.toml").read_text(encoding="utf-8")
        )
        assert (
            f"{description} Append index.md"
            in (zensical["project"]["plugins"]["llmstxt"]["markdown_description"])
        )

        # DEVELOPING.md keeps a blank line after the SPDX comment before H1.
        developing = (rendered / "DEVELOPING.md").read_text(encoding="utf-8")
        assert f"-->\n\n# Developing `{project_name}`" in developing
        assert "prek run -c .pre-commit-config.yaml --all-files" in developing
        assert "CARGO_REGISTRY_GLOBAL_MIN_PUBLISH_AGE=0" in developing

        # CITATION.cff uses org name and block YAML for preferred-citation.
        cff_text = (rendered / "CITATION.cff").read_text(encoding="utf-8")
        assert "preferred-citation:\n" in cff_text
        cff = yaml.safe_load(cff_text)
        assert cff["authors"][0]["name"] == author_name
        assert cff["preferred-citation"]["title"] == citation_title

        # Lowercase owner in GitHub Pages and npm scopes, no trailing slash on docs.
        py_pkg = tomllib.loads(
            (rendered / "pyproject.toml").read_text(encoding="utf-8")
        )
        assert py_pkg["project"]["urls"]["Documentation"] == (
            "https://acmeorg.github.io/app"
        )
        lychee = tomllib.loads(
            (rendered / ".config/lychee.toml").read_text(encoding="utf-8")
        )
        assert any(r"acmeorg\.github\.io" in item for item in lychee["exclude"])
        assert any("app-core" in item for item in lychee["exclude"])
        wasm_pkg = json.loads(
            (rendered / "crates/wasm/package.json").read_text(encoding="utf-8")
        )
        assert wasm_pkg["name"] == "@acmeorg/app"

        _assert_special_desktop_and_docker(rendered, project_name)
