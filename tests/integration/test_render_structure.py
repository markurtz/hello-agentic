# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""Integration tests: structural checks on every example render (A4.10)."""

from __future__ import annotations

import ast
import importlib.util
import json
import re
import subprocess
import tomllib
from pathlib import Path
from typing import Any

import pytest
import yaml

from extensions import versions
from template_tools.render import EXAMPLES_DIR, readme_module, readme_text
from template_tools.snapshots import compare_snapshot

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
            for path in (rendered / ".mise/tasks").rglob("*")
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
            assert f"<!-- >>> template:{region} -->" in readme, region
        for region in self.REGIONS:
            start = readme.index(f"<!-- >>> template:{region} -->\n")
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
        """No rendered file cites the generator's internal spec (A1.4) or phases."""
        pattern = re.compile(r"\bA[0-5]\.[0-9]+\b|\bphase [0-9]\b", re.IGNORECASE)
        leaks = [
            f"{path.relative_to(rendered).as_posix()}: {match.group()}"
            for path in rendered.rglob("*")
            if path.is_file() and ".git" not in path.parts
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
        mise = tomllib.loads((rendered / "mise.toml").read_text(encoding="utf-8"))
        tasks_dir = rendered / ".mise/tasks"
        file_tasks = (
            {
                str(path.relative_to(tasks_dir)).replace("/", ":")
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
        subprocess.run(["cp", "-r", str(rendered), str(copy)], check=True)
        subprocess.run(["git", "init", "--quiet", str(copy)], check=True)
        result = subprocess.run(
            ["reuse", "--root", str(copy), "lint"],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stdout

    @pytest.mark.regression
    def test_headers_name_the_project(self, rendered: Path) -> None:
        """Rendered SPDX headers credit the rendered project, not the generator."""
        header = (rendered / "mise.toml").read_text(encoding="utf-8").splitlines()[:2]
        assert header[0].endswith("Apache-2.0")
        assert header[0].startswith("# SPDX-License-Identifier")
        assert "markurtz/template project" not in header[1]


class TestCoreBlock:
    """The core block renders its community files, tool configs and tasks (A1.3)."""

    COMMUNITY_FILES = (
        "README.md",
        "CHANGELOG.md",
        "CITATION.cff",
        "CODE_OF_CONDUCT.md",
        "CONTRIBUTING.md",
        "DEVELOPING.md",
        "SECURITY.md",
        "SUPPORT.md",
        "GOVERNANCE.md",
        "MAINTAINERS.md",
        "AI_POLICY.md",
        "ACCESSIBILITY.md",
    )
    TOOL_CONFIGS = (
        "gitleaks.toml",
        "lychee.toml",
        "osv-scanner.toml",
        "pre-commit.yaml",
        "rumdl.toml",
        "taplo.toml",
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
                if name == "CODE_OF_CONDUCT.md"
                else SPDX_LICENSE_TAG
            )
            assert tag in text, name

    @pytest.mark.smoke
    def test_tool_configs(self, rendered: Path) -> None:
        """Every core tool config renders under .config/."""
        for name in self.TOOL_CONFIGS:
            assert (rendered / ".config" / name).is_file(), name

    @pytest.mark.sanity
    def test_file_tasks_are_executable(self, rendered: Path) -> None:
        """Core file tasks keep their executable bit; the sourced helper does not."""
        tasks = rendered / ".mise/tasks/core"
        for name in ("format", "lint", "security", "test-int"):
            assert (tasks / name).stat().st_mode & 0o111, name
            assert (tasks / name).read_text(encoding="utf-8").startswith("#!")
        assert not (tasks / "_lib.sh").stat().st_mode & 0o111
        others = rendered / ".mise/tasks"
        for name in (
            "release/verify",
            "release/build",
            "release/publish",
            "release/pr",
            "repo/pr",
            "template/update",
        ):
            assert (others / name).stat().st_mode & 0o111, name

    @pytest.mark.sanity
    def test_issue_forms(self, rendered: Path) -> None:
        """Bug, feature and agent-task forms carry a name, description and body."""
        forms = rendered / ".github/ISSUE_TEMPLATE"
        for name in ("bug_report.yml", "feature_request.yml", "agent-task.yml"):
            form = yaml.safe_load((forms / name).read_text(encoding="utf-8"))
            assert {"name", "description", "body"} <= form.keys(), name
        config = yaml.safe_load((forms / "config.yml").read_text(encoding="utf-8"))
        assert config["blank_issues_enabled"] is False

    @pytest.mark.regression
    def test_questions_have_a_home(self, rendered: Path) -> None:
        """Without Discussions, SUPPORT.md sends questions to a real Question form."""
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        question = rendered / ".github/ISSUE_TEMPLATE/question.yml"
        support = (rendered / "SUPPORT.md").read_text(encoding="utf-8")
        if answers.get("github_discussions"):
            assert not question.exists()
            assert "/discussions/new" in support
        else:
            form = yaml.safe_load(question.read_text(encoding="utf-8"))
            assert form["labels"] == ["type:question"]
            assert "/issues/new?template=question.yml" in support

    @pytest.mark.sanity
    def test_editor_settings_merge_blocks(self, rendered: Path) -> None:
        """VS Code and the devcontainer recommend the same extensions."""
        extensions = json.loads(
            (rendered / ".vscode/extensions.json").read_text(encoding="utf-8")
        )["recommendations"]
        devcontainer = json.loads(
            (rendered / ".devcontainer/devcontainer.json").read_text(encoding="utf-8")
        )
        assert "hverlin.mise-vscode" in extensions
        assert devcontainer["customizations"]["vscode"]["extensions"] == extensions
        assert devcontainer["postCreateCommand"] == "mise run setup"

    @pytest.mark.regression
    def test_links_use_repo_name(self, rendered: Path) -> None:
        """Repo links use the repo_name answer, which may differ from the slug."""
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        readme = (rendered / "README.md").read_text(encoding="utf-8")
        assert f"github.com/{answers['owner']}/{answers['repo_name']}" in readme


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
        "use-with-ai.md",
        "project/changelog.md",
        "project/upgrade.md",
        "project/versioning.md",
        "community/index.md",
        "community/architecture.md",
        "community/contributing.md",
        "community/ai-policy.md",
        "assets/logo-light.svg",
        "assets/logo-dark.svg",
        ".scripts/macros.py",
    )

    @pytest.mark.smoke
    def test_site_files_follow_the_block(self, rendered: Path) -> None:
        """zensical.toml and docs/ exist exactly when the docs block is on."""
        enabled = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        assert (rendered / "zensical.toml").is_file() == ("docs" in enabled)
        assert (rendered / "docs").is_dir() == ("docs" in enabled)

    @pytest.mark.sanity
    def test_pages(self, rendered: Path) -> None:
        """Every standard page renders when the docs block is on."""
        if not (rendered / "docs").is_dir():
            pytest.skip("docs block is off for this example")
        for page in self.PAGES:
            assert (rendered / "docs" / page).is_file(), page

    @pytest.mark.regression
    def test_community_pages_cover_root_files(self, rendered: Path) -> None:
        """Every root file the macros map to a page has that page."""
        if not (rendered / "docs").is_dir():
            pytest.skip("docs block is off for this example")
        macros = (rendered / "docs/.scripts/macros.py").read_text(encoding="utf-8")
        pairs = re.findall(
            r'"([A-Z_]+\.md)": "((?:community|project)/[a-z-]+\.md)"', macros
        )
        assert pairs
        for root_file, page in pairs:
            if (rendered / root_file).is_file():
                assert (rendered / "docs" / page).is_file(), page


class TestPythonBlock:
    """The python block renders a root package only when it is on (A1.4, A3.2)."""

    FILES = (
        "pyproject.toml",
        ".python-version",
        "conftest.py",
        "tests/README.md",
        "tests/conftest.py",
        ".mise/tasks/python/format",
        ".mise/tasks/python/lint",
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
        # A Rust-first or web-first root keeps its own src/ at the root.
        rooted = any(
            info["folder"] == "."
            for name, info in enabled.items()
            if name in {"rust", "web"}
        )
        if not rooted:
            assert (rendered / "src").is_dir() == ("python" in enabled)

    @pytest.mark.sanity
    def test_pyproject_follows_the_answers(self, rendered: Path) -> None:
        """Name, Python floor, classifiers and the console script come from answers."""
        if not (rendered / "pyproject.toml").is_file():
            pytest.skip("python block is off for this example")
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        project = tomllib.loads(
            (rendered / "pyproject.toml").read_text(encoding="utf-8")
        )["project"]
        versions = sorted(
            answers["python_versions"], key=lambda v: tuple(map(int, v.split(".")))
        )
        assert project["name"] == answers["slug"]
        assert project["requires-python"] == f">={versions[0]}"
        assert (rendered / ".python-version").read_text().strip() == versions[0]
        for version in versions:
            assert (
                f"Programming Language :: Python :: {version}" in project["classifiers"]
            )
        package = answers["package_name"]
        assert project["scripts"][answers["slug"]] == f"{package}.__main__:main"
        assert (rendered / "src" / package / "__init__.py").is_file()
        assert (rendered / "src" / package / "py.typed").is_file()

    @pytest.mark.regression
    def test_tiers_carry_their_markers(self, rendered: Path) -> None:
        """Every test module sets its tier marker, and every test one intent marker."""
        if not (rendered / "tests/unit").is_dir():
            pytest.skip("python block is off for this example")
        tiers = {"unit": "unit", "integration": "integration", "e2e": "e2e"}
        for folder, marker in tiers.items():
            for module in (rendered / "tests" / folder).glob("test_*.py"):
                text = module.read_text(encoding="utf-8")
                assert f"pytestmark = pytest.mark.{marker}" in text, module
                tests = len(re.findall(r"^    def test_", text, re.MULTILINE))
                intents = len(
                    re.findall(r"@pytest\.mark\.(smoke|sanity|regression)", text)
                )
                assert tests == intents, module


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
        assert handler["paths"] == ["src"]
        extension = handler["options"]["extensions"][0]
        assert (rendered / extension.split(":")[0]).is_file()
        assert (rendered / ".mise/tasks/python/docs").is_file()
        autonav = config["project"]["plugins"]["api-autonav"]
        package = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )["package_name"]
        assert autonav["modules"] == [f"src/{package}"]
        assert autonav["api_root_uri"] == "reference/python"
        assert autonav["exclude_private"] is True
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        assert "/docs/reference/cli.md" in blocks["python"]["ignore"]
        assert "docs" in blocks["python"]["verbs"]

    @pytest.mark.regression
    def test_generator_copy_matches(self, rendered: Path) -> None:
        """The generator's own docs use the same extension as the template."""
        source = rendered / "docs/.scripts/griffe_code_blocks.py"
        if not source.is_file():
            pytest.skip("needs the docs and python blocks")
        copy = (
            Path(__file__).resolve().parents[2] / "docs/.scripts/griffe_code_blocks.py"
        )
        body = source.read_text(encoding="utf-8").splitlines()[3:]
        assert copy.read_text(encoding="utf-8").splitlines()[4:] == body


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


class TestAgentSources:
    """The sources agents:gen and repo:gen read render from the answers (A5.1)."""

    SKILLS = (
        "run-checks",
        "write-tests",
        "fix-ci",
        "update-docs",
        "release",
        "add-package",
        "adopt-template-update",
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
        for skill in self.SKILLS:
            text = (rendered / ".agents/skills" / skill / "SKILL.md").read_text(
                encoding="utf-8"
            )
            front = yaml.safe_load(text.split("---")[1])
            assert front["name"] == skill
            assert front["description"]

    @pytest.mark.sanity
    def test_gen_scripts_are_pep723(self, rendered: Path) -> None:
        """The gen and apply tasks are executable uv scripts with no dependencies."""
        for task in ("agents/gen", "repo/gen", "repo/apply"):
            path = rendered / ".mise/tasks" / task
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
                if ref.startswith("./"):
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
        """Each stage gate needs every job of its stage and the gate before it."""
        jobs = self._load(rendered / ".github/workflows/ci.yml")["jobs"]
        gates = [job_id for job_id in jobs if job_id.startswith("stage-")]
        assert gates[0] == "stage-quality"
        previous = None
        for gate in gates:
            needs = set(jobs[gate]["needs"])
            members = {
                job_id
                for job_id, job in jobs.items()
                if not job_id.startswith("stage-")
                and job_id != "changes"
                and set(job.get("needs", [])) == {"changes", previous} - {None}
            }
            assert members, gate
            assert members | {"changes"} | ({previous} - {None}) == needs, gate
            previous = gate

    @pytest.mark.regression
    def test_filters_cover_every_block(self, rendered: Path) -> None:
        """The changes job outputs a filter for every enabled block plus shared."""
        enabled = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        outputs = self._load(rendered / ".github/workflows/ci.yml")["jobs"]["changes"][
            "outputs"
        ]
        assert set(outputs) == {"shared", *enabled}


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
            # The database runs a published image, so only compose.yaml names it.
            extra = database if name == "compose.yaml" else set()
            assert set(data["services"]) == services | extra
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
            assert release["jobs"]["ghcr"]["environment"] == "ghcr"
            tags = str(release["jobs"]["ghcr"]["steps"])
            assert "pattern={{major}}.{{minor}}" in tags

    @pytest.mark.regression
    def test_release_build_skips_images(self, oci: Path) -> None:
        """release:build builds packages only; the ghcr job builds the image."""
        text = (oci / ".mise/tasks/release/build").read_text(encoding="utf-8")
        assert re.search(r"^OCI_BUILD=skip .*mise run --quiet build$", text, re.M)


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
        if core_dir == rust:
            core = workspace
            assert core["package"]["name"] == answers["slug"]
            package = answers.get("package_name", answers["slug"].replace("-", "_"))
            assert core["lib"]["name"] == package
            assert not (rust / "crates/core").exists()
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
        """The workspace lists the core crate only once a crate depends on it.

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
        assert listed is bool(consumers)

    @pytest.mark.regression
    def test_cargo_updates_run_at_the_root(self, rust: Path) -> None:
        """repo:gen points Dependabot at the workspace's one Cargo.lock, at the root."""
        text = (rust / ".mise/tasks/repo/gen").read_text(encoding="utf-8")
        match = re.search(
            r"ROOT_ECOSYSTEMS: Annotated\[.*?frozenset\((\{.*?\})\)", text, re.S
        )
        assert match is not None
        assert "cargo" in ast.literal_eval(match.group(1))

    @pytest.mark.sanity
    def test_ci_runs_every_rust_stage(self, rust: Path) -> None:
        """ci.yml has every rust stage: quality, tests, coverage, security, build."""
        jobs = yaml.safe_load(
            (rust / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        )["jobs"]
        expected = {"rust-quality", "rust-test", "rust-cov", "rust-security"}
        assert expected | {"rust-compat", "rust-build"} <= set(jobs)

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
        mise = tomllib.loads((rust / "mise.toml").read_text(encoding="utf-8"))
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
        """The root pyproject lists the binding as member, source and fast extra."""
        root = tomllib.loads((ext / "pyproject.toml").read_text(encoding="utf-8"))
        binding = tomllib.loads(
            (ext / "crates/python-ext/pyproject.toml").read_text(encoding="utf-8")
        )
        name = binding["project"]["name"]
        assert name == f"{root['project']['name']}-core"
        assert root["tool"]["uv"]["workspace"]["members"][0] == "crates/python-ext"
        assert root["tool"]["uv"]["sources"][name] == {"workspace": True}
        assert root["project"]["optional-dependencies"]["fast"] == [name]
        assert binding["project"]["dependencies"] == []

    @pytest.mark.sanity
    def test_abi3_floor_is_the_oldest_python(self, ext: Path) -> None:
        """pyo3's abi3 feature and requires-python name the same oldest version."""
        workspace = tomllib.loads((ext / "Cargo.toml").read_text(encoding="utf-8"))
        binding = tomllib.loads(
            (ext / "crates/python-ext/pyproject.toml").read_text(encoding="utf-8")
        )
        floor = binding["project"]["requires-python"].removeprefix(">=")
        features = workspace["workspace"]["dependencies"]["pyo3"]["features"]
        assert features == [f"abi3-py{floor.replace('.', '')}"]

    @pytest.mark.regression
    def test_stubs_are_committed(self, ext: Path) -> None:
        """The pyo3-stub-gen output ships with the render, so lint passes on day 0."""
        stubs = list(ext.glob("crates/python-ext/python/*_core/_native/__init__.pyi"))
        assert len(stubs) == 1
        assert "def analyze(" in stubs[0].read_text(encoding="utf-8")

    @pytest.mark.regression
    def test_release_builds_every_wheel(self, ext: Path) -> None:
        """release.yml builds the wheel matrix and publishes the binding to PyPI."""
        release = yaml.safe_load(
            (ext / ".github/workflows/release.yml").read_text(encoding="utf-8")
        )
        wheels = release["jobs"]["wheels"]
        names = {entry["name"] for entry in wheels["strategy"]["matrix"]["include"]}
        assert {"linux-x86_64", "macos-arm64", "windows-x64"} <= names
        assert "wheels" in release["jobs"]["approve"]["needs"]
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
        rooted = answers.get("primary") == "rust"
        name = f"{answers['slug']}-cli" if rooted else answers["slug"]
        assert crate["package"]["name"] == name
        assert crate["bin"] == [{"name": answers["slug"], "path": "src/main.rs"}]
        assert crate["package"]["metadata"]["dist"]["dist"] is True

    @pytest.mark.sanity
    def test_dist_never_writes_its_workflow(self, cli: Path) -> None:
        """dist plans GitHub releases but its own workflow is not used."""
        dist = tomllib.loads((cli / "Cargo.toml").read_text(encoding="utf-8"))[
            "workspace"
        ]["metadata"]["dist"]
        assert dist["ci"] == "github"
        assert dist["allow-dirty"] == ["ci"]
        assert dist["precise-builds"] is True
        assert not (cli / ".github/workflows/dist.yml").exists()

    @pytest.mark.regression
    def test_release_targets_match_dist(self, cli: Path) -> None:
        """The release's cli matrix builds exactly the targets dist lists."""
        dist = tomllib.loads((cli / "Cargo.toml").read_text(encoding="utf-8"))[
            "workspace"
        ]["metadata"]["dist"]
        release = yaml.safe_load(
            (cli / ".github/workflows/release.yml").read_text(encoding="utf-8")
        )
        matrix = release["jobs"]["cli"]["strategy"]["matrix"]["include"]
        assert sorted(entry["target"] for entry in matrix) == sorted(dist["targets"])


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
        text = (rust / ".mise/tasks/release/build").read_text(encoding="utf-8")
        assert text.index("release:stamp") < text.index("mise run --quiet build")
        assert (rust / ".mise/tasks/release/stamp").stat().st_mode & 0o111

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
        """pnpm waits 7 days for new versions and runs no unlisted build scripts."""
        workspace = yaml.safe_load(
            (node / "pnpm-workspace.yaml").read_text(encoding="utf-8")
        )
        assert workspace["minimumReleaseAge"] == 10080
        assert workspace["strictDepBuilds"] is True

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
        """The npm package is <scope>/<slug> and ships only the built files."""
        answers = yaml.safe_load(
            (wasm / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        package = json.loads(
            (wasm / "crates/wasm/package.json").read_text(encoding="utf-8")
        )
        assert package["name"] == f"{answers['npm_scope']}/{answers['slug']}"
        assert package["version"] == "0.0.0"
        assert all(
            path.startswith("pkg/") or path == "NOTICE" for path in package["files"]
        )
        assert package["exports"]["."]["types"] == package["types"]

    @pytest.mark.sanity
    def test_bindgen_crate_and_cli_agree(self, wasm: Path) -> None:
        """wasm-bindgen is pinned exactly, at the CLI version mise installs."""
        deps = tomllib.loads((wasm / "Cargo.toml").read_text(encoding="utf-8"))[
            "workspace"
        ]["dependencies"]
        pins = tomllib.loads(
            (wasm / ".config/mise/conf.d/wasm.toml").read_text(encoding="utf-8")
        )["tools"]
        assert deps["wasm-bindgen"] == "=" + pins["github:wasm-bindgen/wasm-bindgen"]
        toolchain = tomllib.loads(
            (wasm / "rust-toolchain.toml").read_text(encoding="utf-8")
        )
        assert toolchain["toolchain"]["targets"] == ["wasm32-unknown-unknown"]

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
        stamp = (wasm / ".mise/tasks/release/stamp").read_text(encoding="utf-8")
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
        assert (app / "astro.config.mjs").is_file() is not next_app
        assert (app / "src/pages/index.astro").is_file() is not next_app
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

    @pytest.mark.regression
    def test_size_budget_reads_the_build_output(self, web: Path) -> None:
        """size-limit measures the folder the framework builds into; git ignores it."""
        out = "out"
        package = json.loads(
            (_folder(web, "web") / "package.json").read_text(encoding="utf-8")
        )
        assert package["size-limit"][0]["path"] == f"{out}/**/*.js"
        blocks = tomllib.loads(
            (web / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        assert f"/{_prefix(web, 'web')}{out}/" in blocks["web"]["ignore"]

    @pytest.mark.regression
    def test_pages_deploys_the_app_and_scores_previews(self, web: Path) -> None:
        """With Pages, main deploys /app/ and PR previews run Lighthouse CI."""
        answers = yaml.safe_load(
            (web / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        pages = "docs" in answers["blocks"] and answers.get("pages", False)
        previews = web / ".github/workflows/previews.yml"
        assert previews.is_file() is pages
        main = (web / ".github/workflows/main.yml").read_text(encoding="utf-8")
        assert ("web:deploy --push" in main) is pages
        if pages:
            text = previews.read_text(encoding="utf-8")
            assert "web:preview" in text
            assert "lhci autorun" in text
            config = json.loads(
                (_folder(web, "web") / "lighthouserc.json").read_text(encoding="utf-8")
            )
            # Reports stay in the run's artifacts, never on a public server.
            assert config["ci"]["upload"]["target"] == "filesystem"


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
            "pr / title",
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
    def test_matches_snapshot(self, rendered: Path) -> None:
        """A change to rendered output must come with `mise run snapshots`."""
        if not (EXAMPLES_DIR / rendered.name / "answers.yml").is_file():
            pytest.skip("variants have no snapshot")
        problems = compare_snapshot(rendered.name, rendered)
        assert not problems, (
            "render differs from tests/snapshots/; run `mise run snapshots` and "
            "review the diff:\n" + "\n".join(problems[:50])
        )


class TestShellPortability:
    """Shell tasks run on macOS's Bash 3.2 as well as Linux (DEVELOPING.md)."""

    BASH4_ONLY = re.compile(
        r"\b(mapfile|readarray|coproc)\b|declare -A|local -n|\$\{\w+(,,|\^\^)"
        r"|&>>|\|&|(?<!\+)\"\$\{\w+\[@\]\}\""
    )

    @pytest.mark.sanity
    def test_no_bash4_constructs(self, rendered: Path) -> None:
        """No mapfile, associative arrays, case filters or bare empty-array use."""
        offenders = []
        for path in (rendered / ".mise/tasks").rglob("*"):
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
            rendered / "mise.toml",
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

    @pytest.mark.smoke
    def test_workspace_member(self, api: Path) -> None:
        """apps/api joins the uv workspace and depends on the root package."""
        root = tomllib.loads((api / "pyproject.toml").read_text(encoding="utf-8"))
        assert "apps/api" in root["tool"]["uv"]["workspace"]["members"]
        member = tomllib.loads(
            (api / "apps/api/pyproject.toml").read_text(encoding="utf-8")
        )
        slug = root["project"]["name"]
        assert member["project"]["name"] == f"{slug}-api"
        assert slug in member["project"]["dependencies"]
        assert member["tool"]["uv"]["sources"][slug] == {"workspace": True}
        assert "Private :: Do Not Upload" in member["project"]["classifiers"]
        mise = tomllib.loads((api / "mise.toml").read_text(encoding="utf-8"))
        assert "--all-packages" in mise["tasks"]["python:setup"]["run"]

    @pytest.mark.sanity
    def test_image_and_compose(self, api: Path) -> None:
        """The API image installs wheels over frozen dependencies; compose runs it."""
        dockerfile = (api / "apps/api/Dockerfile").read_text(encoding="utf-8")
        assert "uv sync --frozen --package" in dockerfile
        assert "target=apps/api/pyproject.toml" in dockerfile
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
        assert "uv sync --frozen --no-install-project" in dockerfile
        assert "target=apps/api/pyproject.toml" in dockerfile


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
        assert manifest["exports"]["."]["default"] == "./dist/index.js"
        config = (contract / "packages/client/openapi-ts.config.ts").read_text(
            encoding="utf-8"
        )
        assert '"../../apps/api/openapi.json"' in config
        workspace = yaml.safe_load(
            (contract / "pnpm-workspace.yaml").read_text(encoding="utf-8")
        )
        assert "packages/client" in workspace["packages"]

    @pytest.mark.sanity
    def test_generated_code_is_never_committed(self, contract: Path) -> None:
        """src/generated and dist are ignored, covered by REUSE and skipped by oxc."""
        blocks = tomllib.loads(
            (contract / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        ignore = blocks["contract"]["ignore"]
        assert ignore == ["/packages/client/src/generated/", "/packages/client/dist/"]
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
        mise = tomllib.loads((contract / "mise.toml").read_text(encoding="utf-8"))
        assert mise["tasks"]["web:types"]["depends"] == ["contract:build"]
        assert "WEB_API_URL=" in mise["tasks"]["web:test-e2e"]["run"]

    @pytest.mark.regression
    def test_operations_are_named_after_their_functions(self, contract: Path) -> None:
        """The API names operations by route function, so the client reads health()."""
        source = next((contract / "apps/api/src").glob("*_api/__init__.py"))
        assert "generate_unique_id_function=_operation_id" in source.read_text(
            encoding="utf-8"
        )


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
        groups = tomllib.loads(
            (notebooks / "pyproject.toml").read_text(encoding="utf-8")
        )["dependency-groups"]
        names = {dep.split(">")[0] for dep in groups["notebooks"]}
        assert names == {"marimo", "altair"}
        assert {"include-group": "notebooks"} in groups["dev"]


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
        """The window loads the web build, and every bundle icon exists."""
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
        assert re.fullmatch(r"io\.github\.[a-z0-9-]+\.[a-z0-9-]+", config["identifier"])
        for icon in config["bundle"]["icon"]:
            assert (desktop / "apps/desktop/src-tauri" / icon).is_file(), icon

    @pytest.mark.sanity
    def test_own_cargo_workspace(self, desktop: Path) -> None:
        """src-tauri is a workspace of its own, apart from the root crates."""
        crate = tomllib.loads(
            (desktop / "apps/desktop/src-tauri/Cargo.toml").read_text(encoding="utf-8")
        )
        assert "workspace" in crate
        assert crate["package"]["publish"] is False
        root = tomllib.loads((desktop / "Cargo.toml").read_text(encoding="utf-8"))
        assert "apps/desktop/src-tauri" not in root["workspace"].get("members", [])
        stamp = (desktop / ".mise/tasks/release/stamp").read_text(encoding="utf-8")
        assert "apps/desktop/src-tauri" in stamp

    @pytest.mark.sanity
    def test_ci_and_release_jobs(self, desktop: Path) -> None:
        """PRs build a .deb; releases build every OS's installers and attach them."""
        jobs = yaml.safe_load(
            (desktop / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        )["jobs"]
        assert "desktop-build" in jobs
        release = yaml.safe_load(
            (desktop / ".github/workflows/release.yml").read_text(encoding="utf-8")
        )["jobs"]
        assert release["desktop"]["strategy"]["matrix"]["os"] == [
            "ubuntu-24.04",
            "macos-15",
            "windows-2025",
        ]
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
        first = db / "apps/api/migrations/versions/0001_create_analyses.py"
        assert 'op.create_table(\n        "analyses"' in first.read_text(
            encoding="utf-8"
        )
        assert (db / "apps/api/migrations/versions/README.md").is_file()
        member = tomllib.loads(
            (db / "apps/api/pyproject.toml").read_text(encoding="utf-8")
        )
        names = {
            dep.split(">")[0].split("[")[0] for dep in member["project"]["dependencies"]
        }
        assert {"sqlmodel", "alembic", "psycopg"} <= names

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
        strip = (db / ".mise/tasks/template/strip").read_text(encoding="utf-8")
        assert '["mise", "run", "api:openapi"]' in strip
