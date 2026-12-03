# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
The structure of a rendered repo: every file, why it exists and what turns it on.

A render's files come from two places:

- **Template files** under ``template/``. copier renders each path, and a path
  segment that renders empty drops the file, so a segment that wraps its
  name in a Jinja ``if`` tag (``Dockerfile`` inside an ``if 'oci' in
  enabled_blocks`` tag) carries the file's condition.
  :func:`template_entries` reads every path and its conditions;
  :func:`rendered_files` evaluates them for one set of answers.
- **Derived files** that ``mise run gen`` writes after the first render (and
  on every ``gen`` after that) from ``.config/*.toml`` and the block metadata:
  AGENTS.md, CODEOWNERS, the provider files and the rest. They are listed in
  :data:`DERIVED_FILES` with the task that writes each.

:func:`structure_manifest` puts both into ``docs/schema/structure.json`` (with
its own schema), which ``mise run schema`` keeps current and the docs site
turns into the structure reference. Folder purposes come from
:data:`FOLDER_PURPOSES`; a test fails when a rendered folder has none.

Example:
    .. code-block:: python

        from hello_agentic.structure import rendered_files

        files = rendered_files(
            {"project_name": "demo", "size": "general", "blocks": []}
        )
        assert "README.md" in files
"""

from __future__ import annotations

import fnmatch
import re
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from functools import cache
from pathlib import Path
from typing import Annotated, Any

from jinja2 import Environment, meta

from extensions.blocks import BlocksContext, load_blocks
from extensions.fmt import json_doc
from hello_agentic.render import ROOT_DIR
from hello_agentic.schema import (
    SCHEMA_DIR,
    SCHEMA_URL,
    _environment,
    load_questions,
    resolve_answers,
)

__all__ = [
    "CONTEXT_NAMES",
    "DERIVED_FILES",
    "EXCLUDED",
    "FILE_PATTERNS",
    "FILE_PURPOSES",
    "FOLDER_PURPOSES",
    "STRUCTURE_FILE",
    "TEMPLATE_DIR",
    "DerivedFile",
    "TemplateEntry",
    "answer_usage",
    "describe_condition",
    "file_purpose",
    "folder_purpose",
    "render_context",
    "rendered_files",
    "structure_manifest",
    "structure_text",
    "template_entries",
    "write_structure",
]

TEMPLATE_DIR: Annotated[Path, "copier's _subdirectory: the rendered tree."] = (
    ROOT_DIR / "template"
)
STRUCTURE_FILE: Annotated[Path, "The committed structure manifest."] = (
    SCHEMA_DIR / "structure.json"
)
EXCLUDED: Annotated[
    tuple[str, ...],
    "copier.yml's _exclude patterns, matched against each path segment.",
] = ("copier.yml", "~*", "*.py[co]", "__pycache__", ".DS_Store")
SUMMARY_LINES: Annotated[
    int,
    "Most leading comment lines a file's summary joins.",
] = 3
SHORT_TEXT: Annotated[int, "Summaries shorter than this are kept whole."] = 160
LONGEST_TEXT: Annotated[int, "Summaries are cut near this many characters."] = 200
CONTEXT_NAMES: Annotated[
    frozenset[str],
    "Render-context names that are not questions: the BlocksContext hook's "
    "additions and the extensions' globals.",
] = frozenset(
    {
        "enabled_blocks",
        "block_folders",
        "example_surfaces",
        "core_crate",
        "core_lib",
        "cli_crate",
        "agent_workflows",
    }
)
_IF = re.compile(r"\{%-?\s*if\s+(.*?)\s*-?%\}(.*?)\{%-?\s*endif\s*-?%\}", re.S)
_FOLDER = re.compile(r"\{\{\s*block_folders\[\s*'([a-z-]+)'\s*\]\s*\}\}")
_EXPR = re.compile(r"\{\{\s*([A-Za-z_][\w]*)[^}]*\}\}")
_BLOCK_TEST = re.compile(r"'([a-z][a-z-]*)'\s+in\s+enabled_blocks")
_BLOCK_LIST = re.compile(r"select\('in',\s*\[([^\]]*)\]\)")
_COMMENT = re.compile(r"^(?:#|//!|///|//|--|;|\*)\s*(.+)$")


@dataclass(frozen=True)
class TemplateEntry:
    """
    One file under ``template/``, as a rendered path and its conditions.

    :param source: Path under ``template/``, as committed.
    :param path: The rendered path, with each block folder shown as
        ``<block>`` and other expressions as ``<name>``.
    :param conditions: The Jinja tests that must all hold (one per
        conditional path segment); empty for a file every render has.
    :param blocks: Blocks named by the conditions or folder placeholders;
        ``("core",)`` when none are.
    :param answers: Questions the conditions read.
    :param templated: Whether copier renders the content (``.jinja`` suffix).
    :param summary: The file's own one-line description, from its first
        comment or heading; empty when it has none.
    """

    source: str
    path: str
    conditions: tuple[str, ...]
    blocks: tuple[str, ...]
    answers: tuple[str, ...]
    templated: bool
    summary: str


@dataclass(frozen=True)
class DerivedFile:
    """
    A file ``mise run gen`` writes after the render, from the repo's config.

    :param path: Path in the rendered repo.
    :param task: The mise task that writes it.
    :param source: What it is built from.
    :param when: When it exists, in words; ``always`` for every render.
    :param purpose: What it is for.
    """

    path: str
    task: str
    source: str
    when: str
    purpose: str


DERIVED_FILES: Annotated[
    tuple[DerivedFile, ...],
    "Files the gen tasks write (``mise run gen`` runs them all; ``--check`` "
    "fails on drift). Checked against each task's source by the tests.",
] = (
    DerivedFile(
        "AGENTS.md",
        "agents:gen",
        ".config/agents.toml, blocks.toml, mise tasks",
        "always",
        (
            "Instructions every coding agent reads first: verbs, layout, package "
            "graph, rules"
        ),
    ),
    DerivedFile(
        "<block>/AGENTS.md",
        "agents:gen",
        ".config/blocks.toml",
        "each enabled lib, app or crate block outside the root",
        "Per-package agent instructions: the package's verbs, layout and rules",
    ),
    DerivedFile(
        "GEMINI.md",
        "agents:gen",
        "AGENTS.md",
        "gemini in providers",
        "Gemini CLI entry point; points at AGENTS.md",
    ),
    DerivedFile(
        ".agents/hooks.json",
        "agents:gen",
        ".config/agents.toml",
        "always",
        "Provider-neutral hook table the per-provider hook files are built from",
    ),
    DerivedFile(
        ".claude/settings.json",
        "agents:gen",
        ".config/agents.toml",
        "claude in providers",
        "Claude Code permissions and hooks",
    ),
    DerivedFile(
        ".claude/skills",
        "agents:gen",
        ".agents/skills/",
        "claude in providers",
        "Symlink to the shared skills folder",
    ),
    DerivedFile(
        ".codex/config.toml",
        "agents:gen",
        ".config/agents.toml",
        "codex in providers",
        "Codex CLI settings",
    ),
    DerivedFile(
        ".codex/hooks.json",
        "agents:gen",
        ".config/agents.toml",
        "codex in providers",
        "Codex CLI hooks",
    ),
    DerivedFile(
        ".cursor/cli.json",
        "agents:gen",
        ".config/agents.toml",
        "cursor in providers",
        "Cursor CLI permissions",
    ),
    DerivedFile(
        ".cursor/environment.json",
        "agents:gen",
        ".config/agents.toml",
        "cursor in providers",
        "Cursor background-agent environment (setup command)",
    ),
    DerivedFile(
        ".cursor/hooks.json",
        "agents:gen",
        ".config/agents.toml",
        "cursor in providers",
        "Cursor hooks",
    ),
    DerivedFile(
        ".gemini/settings.json",
        "agents:gen",
        ".config/agents.toml",
        "gemini or antigravity in providers",
        "Gemini CLI and Antigravity settings and hooks",
    ),
    DerivedFile(
        ".github/hooks/agents.json",
        "agents:gen",
        ".config/agents.toml",
        "copilot in providers",
        "Copilot coding agent hooks",
    ),
    DerivedFile(
        "docs/community/agents/index.md",
        "agents:gen",
        ".config/agents.toml",
        "docs block",
        "Docs page: how agents work in this repo",
    ),
    DerivedFile(
        "docs/community/agents/cloud.md",
        "agents:gen",
        "blocks.toml hosts and system packages",
        "docs block",
        "Docs page: cloud agent sandbox setup (hosts, packages)",
    ),
    DerivedFile(
        "docs/community/agents/scheduled.md",
        "agents:gen",
        "agent_intake",
        "docs block",
        "Docs page: the scheduled and event-driven CI agent jobs",
    ),
    DerivedFile(
        ".github/workflows/agent-*.lock.yml",
        "agents:compile",
        ".github/workflows/agent-*.md",
        "one per agent workflow source",
        "GitHub Agentic Workflows compiled from each agent-*.md (gh aw compile)",
    ),
    DerivedFile(
        ".github/CODEOWNERS",
        "repo:gen",
        ".config/community.toml, blocks.toml paths and owners",
        "always",
        "Review owners per block path",
    ),
    DerivedFile(
        ".github/filters.yml",
        "repo:gen",
        "blocks.toml paths and watch",
        "always",
        "Path filters that decide which CI jobs a change runs",
    ),
    DerivedFile(
        ".github/labeler.yml",
        "repo:gen",
        "blocks.toml paths",
        "always",
        "PR labels per block",
    ),
    DerivedFile(
        ".github/renovate.json5",
        "repo:gen",
        "blocks.toml ecosystems",
        "always",
        "Renovate config: managers, groups, schedules",
    ),
    DerivedFile(
        ".github/security-insights.yml",
        "repo:gen",
        "answers and community.toml",
        "always",
        "OpenSSF Security Insights manifest",
    ),
    DerivedFile(
        "crates/*/LICENSE",
        "repo:gen",
        "LICENSE",
        "each crate under crates/",
        "Copy of the root license, packaged with the crate",
    ),
    DerivedFile(
        "crates/*/NOTICE",
        "repo:gen",
        "NOTICE",
        "each crate under crates/",
        "Copy of the root notice, packaged with the crate",
    ),
    DerivedFile(
        "SECRETS.md",
        "repo:gen",
        "blocks.toml secrets",
        "always",
        "Every secret and variable the workflows read, and how to create it",
    ),
    DerivedFile(
        "codemeta.json",
        "repo:gen",
        "answers and package metadata",
        "always",
        "CodeMeta software metadata",
    ),
    DerivedFile(
        "publiccode.yml",
        "repo:gen",
        "answers and package metadata",
        "always",
        "publiccode.yml software catalog metadata",
    ),
    DerivedFile(
        "examples/README.md",
        "examples:gen",
        "examples/manifest.toml",
        "always",
        "Index table of the examples",
    ),
    DerivedFile(
        "uv.lock",
        "post-render task (uv lock)",
        "pyproject.toml",
        "python block",
        "Locked Python dependencies; owned by the repo after the first render",
    ),
    DerivedFile(
        "Cargo.lock",
        "post-render task (cargo generate-lockfile)",
        "Cargo.toml",
        "rust block (cargo installed)",
        "Locked Rust dependencies",
    ),
    DerivedFile(
        "apps/desktop/src-tauri/Cargo.lock",
        "post-render task (cargo generate-lockfile)",
        "apps/desktop/src-tauri/Cargo.toml",
        "desktop block (cargo installed)",
        "Locked dependencies of the desktop shell's own workspace",
    ),
    DerivedFile(
        "pnpm-lock.yaml",
        "post-render task (pnpm install --lockfile-only)",
        "package.json files",
        "node block (wasm, web or contract)",
        "Locked JavaScript dependencies",
    ),
)
FILE_PURPOSES: Annotated[
    dict[str, str],
    "Purpose of each root file, and of the few files whose own first line does "
    "not describe them.",
] = {
    ".copier-answers.yml": (
        "The answers this repo was rendered with; `copier update` reads it (schema: "
        "copier-answers.schema.json)"
    ),
    ".dockerignore": "Keeps the image build context small and free of secrets",
    ".editorconfig": "Editor basics: charset, line endings, indentation",
    ".env.example": (
        "Every environment variable the repo reads, with safe defaults; copy to .env"
    ),
    ".git-blame-ignore-revs": "Formatting commits git blame skips",
    ".git_archival.txt": (
        "Version data for source archives (git archive), read by the version tooling"
    ),
    ".gitattributes": "Line endings, diff drivers, generated-file and linguist markers",
    ".gitignore": "Ignored files, sectioned; repo:gen appends each block's ignore list",
    ".npmrc": "pnpm settings for the JavaScript workspace",
    ".pre-commit-config.yaml": (
        "Git hooks (run by prek): format and fast checks on commit"
    ),
    ".python-version": "The Python version uv and mise use for development",
    "ACCESSIBILITY.md": "Accessibility commitments and how to report a barrier",
    "ADOPTERS.md": "Who uses the project (roadmap answer)",
    "AI_POLICY.md": "Rules for AI-assisted contributions",
    "CHANGELOG.md": "Release notes, written by the release tooling",
    "CITATION.cff": "How to cite the project",
    "CODE_OF_CONDUCT.md": "Contributor Covenant and how to report",
    "CONTRIBUTING.md": "How to contribute: DCO, PR flow, review",
    "Cargo.toml": "The Cargo workspace (members, shared dependencies, lints, profiles)",
    "DEVELOPING.md": "Developer guide: setup, verbs, layout, testing, releasing",
    "Dockerfile": "The root image on Docker Hardened Images",
    "GOVERNANCE.md": "How decisions are made (governance_model)",
    "LICENSE": "Apache-2.0 license text",
    "MAINTAINERS.md": "Maintainers, their areas and access",
    "NOTICE": "Attribution notice, including the lockfiles' components",
    "README.md": "Project front page",
    "REUSE.toml": "Licensing for files that cannot carry an SPDX header",
    "ROADMAP.md": "Planned work (roadmap answer)",
    "SECURITY.md": "Supported versions and how to report a vulnerability",
    "SUPPORT.md": "Where to get help",
    "compose.deploy.yaml": (
        "Compose overrides for a deployment (published images, no source mounts)"
    ),
    "compose.override.yaml": "Compose overrides for local development",
    "compose.yaml": "Compose services: the app image and, with db, Postgres",
    "conftest.py": (
        "Root pytest configuration shared by the tests and the doc samples (Sybil)"
    ),
    "deny.toml": "cargo-deny policy: licenses, advisories, bans, sources",
    "mise.toml": "Tool settings, env and the verb registry (mise run <verb>)",
    "package.json": "Root of the pnpm workspace: scripts and shared dev tools",
    "pnpm-workspace.yaml": "pnpm workspace members and dependency catalogs",
    "pyproject.toml": (
        "The root Python package: metadata, dependencies, groups and every Python "
        "tool's settings"
    ),
    "rust-toolchain.toml": "The pinned Rust toolchain and components",
    "zensical.toml": "The docs site: navigation, theme, plugins",
    ".github/PULL_REQUEST_TEMPLATE.md": (
        "Pull request template: summary, checks, DCO and AI disclosure"
    ),
    "<web>/src/app/page.tsx": "Next.js home page (web_framework next)",
    "<web>/src/app/not-found.tsx": "Next.js 404 page (web_framework next)",
    "dist-workspace.toml": (
        "cargo-dist settings: the CLI's standalone binaries and installers (cli block)"
    ),
    "docs/overrides/partials/integrations/analytics/custom.html": (
        "Custom analytics snippet for the docs site (docs_analytics_provider custom)"
    ),
    "docs/index.md": "Docs site home page",
    "docs/community/index.md": "Docs page: the community section's overview",
}
FILE_PATTERNS: Annotated[
    tuple[tuple[str, str], ...],
    "Purpose of rendered files that carry no description of their own, as "
    "(glob, purpose); {stem} is the file name without its extension.",
] = (
    (
        ".config/mise/conf.d/*.toml",
        "Tool pins and tasks of the {stem} block, bumped by Renovate",
    ),
    (".config/about.hbs", "cargo-about template for the Rust third-party license list"),
    (
        ".config/oxfmtrc.json",
        "oxfmt formatter settings for the JavaScript and TypeScript files",
    ),
    (
        ".config/oxlintrc.json",
        "oxlint linter rules for the JavaScript and TypeScript files",
    ),
    (
        ".config/vale/**/accept.txt",
        "The project's own words Vale accepts; written once, then owned by the repo",
    ),
    (
        ".devcontainer/devcontainer.json",
        "Dev container: image, features, extensions and the setup command",
    ),
    (".github/ISSUE_TEMPLATE/*.yml", "Issue form: {stem}"),
    (
        ".vscode/extensions.json",
        "Recommended VS Code extensions, merged from the enabled blocks",
    ),
    (".vscode/settings.json", "VS Code settings, merged from the enabled blocks"),
    (".agents/skills/*/SKILL.md", "Agent skill: when to use it and the steps"),
    ("LICENSES/*.txt", "License text in REUSE layout ({stem})"),
    (
        ".github/PULL_REQUEST_TEMPLATE.md",
        "Pull request template: summary, checks, DCO and AI disclosure",
    ),
    ("docs/project/changelog.md", "Docs page that includes CHANGELOG.md"),
    ("docs/project/roadmap.md", "Docs page that includes ROADMAP.md (roadmap answer)"),
    ("docs/reference/errors.md", "Error reference page (docs_errors_page answer)"),
    ("docs/reference/ts.md", "TypeScript API reference page (TypeDoc output)"),
    ("examples/**/*.md", "Example page: {title}"),
    ("docs/community/*.md", "Docs page that includes the matching root community file"),
    ("docs/**/*.md", "Docs page: {title}"),
    (".agents/skills/README.md", "How to write a skill for this repo"),
    ("**/README.md", "Package README, published with the package: {title}"),
    ("*/**/*.md", "{title}"),
    ("**/components/*.tsx", "React component"),
    ("**/*.test.tsx", "Vitest test"),
    ("**/vitest.config.ts", "Vitest settings"),
    ("**/package.json", "npm package manifest: scripts and dependencies"),
    ("**/tsconfig*.json", "TypeScript compiler settings"),
    ("**/py.typed", "PEP 561 marker: the package ships type hints"),
    ("**/icons/*", "Desktop app icon"),
    ("**/capabilities/default.json", "Tauri capabilities: what the window may call"),
    (
        "**/tauri.conf.json",
        "Tauri app settings: window, bundle targets and the web build it loads",
    ),
    ("**/globals.css", "Global styles of the web app"),
    ("**/layout.tsx", "Next.js root layout"),
    ("**/lighthouserc.json", "Lighthouse CI budgets and assertions"),
    ("**/typedoc.json", "TypeDoc settings for the TypeScript API reference"),
    ("**/site.json", "Site metadata shared by the web app's pages"),
    ("**/*.spec.ts", "Playwright end-to-end test"),
    ("**/*.test.ts", "Vitest test"),
    ("**/script.py.mako", "Alembic template for new migrations"),
    ("**/test_*.py", "pytest tests"),
    ("apps/api/src/*/db.py", "SQLModel tables and the database session (db block)"),
    ("apps/api/src/*/migrate.py", "Runs the Alembic migrations at startup (db block)"),
    ("docs/.scripts/*.py", "Docs build helper (managed by the template)"),
    ("docs/assets/*", "Logo for the docs site ({stem})"),
    ("examples/**/*.txt", "Example input text"),
    ("examples/**/main.*", "Example entry point for one surface"),
    ("examples/**/Cargo.toml", "Example crate manifest"),
)
FOLDER_PURPOSES: Annotated[
    tuple[tuple[str, str], ...],
    "Purpose of each rendered folder, as (glob, purpose); the first match "
    "wins. <block> stands for that block's folder (see the composition rules).",
] = (
    (
        ".agents",
        "Provider-neutral agent assets: hooks and skills every provider shares",
    ),
    (
        ".agents/hooks",
        "Agent hook scripts (guard risky commands, format edits, check before stop)",
    ),
    (
        ".agents/skills",
        "Agent skills, one folder per skill with its SKILL.md; providers link here",
    ),
    (
        ".agents/skills/*",
        "One agent skill: SKILL.md with its trigger description and steps",
    ),
    (
        ".config",
        (
            "Every tool's config file, out of the root (linters, scanners, agents, "
            "community, blocks)"
        ),
    ),
    (".config/mise", "mise configuration fragments"),
    (
        ".config/mise/conf.d",
        (
            "Tool pins and tasks per block, one file each; written once, then owned by"
            " Renovate's mise bumps"
        ),
    ),
    (".config/vale*", "Vale prose-lint styles and the project vocabulary (docs block)"),
    (".cargo", "Cargo settings for the workspace (rust block)"),
    (".devcontainer", "Dev container: image, features and setup command"),
    (".github", "GitHub settings, templates, actions and workflows"),
    (
        ".github/ISSUE_TEMPLATE",
        "Issue forms: bug, feature, question and the agent task form",
    ),
    (".github/DISCUSSION_TEMPLATE", "GitHub Discussions forms"),
    (".github/actions", "Composite actions the workflows share"),
    (
        ".github/actions/*",
        "One composite action (setup with mise, PR info, CI failure report)",
    ),
    (
        ".github/workflows",
        (
            "CI/CD pipelines (pr, main, nightly, weekly, release, security) and agent "
            "workflows"
        ),
    ),
    (
        ".config/mise/tasks",
        "File tasks: one folder per block (block:verb), plus shared tasks",
    ),
    (
        ".config/mise/tasks/*",
        "One block's or one area's file tasks, run as <folder>:<task>",
    ),
    (".vscode", "Recommended extensions and settings, merged from the enabled blocks"),
    ("LICENSES", "License texts in REUSE layout"),
    ("<rust>", "The core Rust crate (crates/core, or the root in a Rust-first repo)"),
    ("<rust>/benches", "criterion benchmarks (benchmarks answer)"),
    ("<rust>/fuzz", "cargo-fuzz targets (fuzzing answer)"),
    ("<rust>/fuzz/*", "Fuzz targets"),
    ("<rust>/src", "Core crate source"),
    ("<rust>/tests", "Core crate integration tests"),
    (
        "<web>",
        "The web app (apps/web, or the root in a web-first repo): Next.js or Astro",
    ),
    ("<web>/e2e", "Playwright end-to-end tests with axe accessibility checks"),
    ("<web>/src", "Web app source"),
    ("<web>/src/app", "Next.js app router pages (web_framework next)"),
    ("<web>/src/pages", "Astro pages (web_framework astro)"),
    ("<web>/src/styles", "Astro global styles (web_framework astro)"),
    ("<web>/src/*", "Web app components and helpers"),
    ("<web>/tests", "Vitest unit tests with Testing Library"),
    ("apps", "Deployable applications (web, api, desktop)"),
    ("apps/api", "FastAPI service over the root package, shipped as its own image"),
    (
        "apps/api/migrations*",
        "Alembic migrations, checked against the models (db block)",
    ),
    ("apps/api/src*", "The API package"),
    ("apps/api/tests", "API tests"),
    ("apps/desktop", "Tauri desktop app around the web app's static build"),
    (
        "apps/desktop/src-tauri*",
        "The desktop shell crate (its own Cargo workspace), icons and capabilities",
    ),
    ("crates", "Rust crates other than the root one"),
    ("crates/cli*", "Rust command line over the core crate (clap), released with dist"),
    (
        "crates/python-ext*",
        "Python binding of the core crate (PyO3 and maturin), with committed stubs",
    ),
    (
        "crates/wasm*",
        "WebAssembly binding of the core crate (wasm-bindgen), published to npm",
    ),
    (
        "docs",
        (
            "The Zensical docs site: getting started, guides, concepts, reference, "
            "project, community"
        ),
    ),
    ("docs/.scripts", "Docs build macros (managed by the template)"),
    (
        "docs/overrides*",
        "Theme overrides: the analytics partial (docs_analytics answer)",
    ),
    ("docs/assets", "Logos and images"),
    ("docs/blog*", "The blog (docs_blog answer)"),
    ("docs/community", "Community pages; most include the root files"),
    ("docs/concepts", "Explanations of the ideas behind the project"),
    ("docs/deploy", "Deployment guide for the API (api block)"),
    ("docs/getting-started", "Installation and quickstart"),
    ("docs/guides", "Task-oriented how-to guides"),
    ("docs/project", "Changelog, roadmap, versioning, upgrade and security baseline"),
    ("docs/reference", "Reference pages; most are generated at build time"),
    (
        "examples",
        (
            "Runnable examples, indexed by examples/manifest.toml and tested by mise "
            "run test-examples"
        ),
    ),
    ("examples/*/data", "Example input data"),
    ("examples/*/*", "One surface (language) of a multi-surface example"),
    ("examples/*", "One example topic: README.md plus one entry point per surface"),
    (
        "notebooks",
        "marimo notebooks, plain Python files run headless as integration tests",
    ),
    ("packages", "Libraries other than the root package"),
    (
        "packages/client*",
        "Typed TypeScript API client generated from apps/api/openapi.json",
    ),
    (
        "<python>",
        "The Python package (the root, or packages/python beside another primary)",
    ),
    ("<python>/src", "The Python package's sources (src layout)"),
    ("<python>/src/*", "The import package"),
    ("<python>/tests", "Python tests, by tier"),
    ("<python>/tests/unit", "Unit tests: fast, isolated"),
    ("<python>/tests/integration", "Integration tests"),
    ("<python>/tests/e2e", "End-to-end tests against the built wheel"),
)


def template_entries(template_dir: Path = TEMPLATE_DIR) -> list[TemplateEntry]:
    """
    Read every file under ``template/`` with its rendered path and conditions.

    :param template_dir: The template folder.
    :returns: Entries sorted by rendered path.
    """
    questions = set(load_questions())
    env = _environment()
    entries: list[TemplateEntry] = []
    for file in sorted(template_dir.rglob("*")):
        if not file.is_file():
            continue
        source = file.relative_to(template_dir).as_posix()
        segments = source.split("/")
        if any(_excluded(segment) for segment in segments):
            continue
        conditions = tuple(
            test for segment in segments for test, _ in _IF.findall(segment)
        )
        text = " ".join(conditions) + " " + source
        blocks = set(_BLOCK_TEST.findall(text)) | set(_FOLDER.findall(source))
        for listed in _BLOCK_LIST.findall(text):
            blocks |= set(re.findall(r"'([a-z-]+)'", listed))
        names = set()
        for test in conditions:
            names |= meta.find_undeclared_variables(env.parse("{{ " + test + " }}"))
        templated = source.endswith(".jinja")
        entries.append(
            TemplateEntry(
                source=source,
                path=_display(source),
                conditions=conditions,
                blocks=tuple(sorted(blocks & set(load_blocks()))) or ("core",),
                answers=tuple(sorted(names & questions)),
                templated=templated,
                summary=_summary(file),
            )
        )
    return sorted(entries, key=lambda entry: entry.path)


def answer_usage() -> dict[str, list[str]]:
    """
    Find where each answer is read: rendered paths and block or include fragments.

    A file reads an answer when the name appears inside one of its Jinja tags
    (in the path or the content). Fragments under ``blocks/`` and ``includes/``
    are listed by their source path, since several files include them.

    :returns: Question name to the paths that read it, sorted; every question
        has an entry.
    """
    questions = list(load_questions())
    usage: dict[str, set[str]] = {name: set() for name in questions}
    sources: list[tuple[str, str]] = [
        (entry.path, entry.source + "\n" + _read(TEMPLATE_DIR / entry.source))
        for entry in template_entries()
    ]
    for folder in ("blocks", "includes"):
        for file in sorted((ROOT_DIR / folder).rglob("*.jinja")):
            sources.append((file.relative_to(ROOT_DIR).as_posix(), _read(file)))
    words = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
    for path, text in sources:
        found: set[str] = set()
        for tag in re.findall(r"\{\{.*?\}\}|\{%.*?%\}", text, re.S):
            found |= set(words.findall(tag))
        for name in found & usage.keys():
            usage[name].add(path)
    return {name: sorted(paths) for name, paths in usage.items()}


def describe_condition(test: str) -> str:
    """
    Word a path condition for the docs.

    :param test: A Jinja test from a template path.
    :returns: Markdown: block tests as "the `x` block", example surface
        tests in words, other answers as code; the raw test as code when it
        does not reduce to words.
    """
    text = re.sub(r"\s*\|\s*default\([^)]*\)", "", test)
    folder = r"block_folders(?:\.get\('([a-z-]+)'\)|\['([a-z-]+)'\])"
    surfaces = r"example_surfaces\['([a-z-]+)'\]"
    rules: list[tuple[str, Any]] = [
        # A constant: this release always ships the CI agent workflows.
        (r"^agent_workflows$", "always (agent workflows ship)"),
        (r"\bagent_workflows and ", ""),
        (
            r"enabled_blocks\s*\|\s*select\('in',\s*\[([^\]]*)\]\)\s*\|\s*list",
            lambda m: (
                "any of the "
                + ", ".join(
                    f"`{name}`" for name in re.findall(r"'([a-z-]+)'", m.group(1))
                )
                + " blocks"
            ),
        ),
        (r"'([a-z][a-z-]*)'\s+in\s+enabled_blocks", r"the `\1` block"),
        (
            folder + r"\s*!=\s*'\.'",
            lambda m: f"`{m.group(1) or m.group(2)}` is not at the root",
        ),
        (
            folder + r"\s*==\s*'\.'",
            lambda m: f"`{m.group(1) or m.group(2)}` is at the root",
        ),
        (surfaces + r"\s*==\s*\['([a-z]+)'\]", r"`\1` has only the `\2` surface"),
        (
            r"'([a-z]+)'\s+in\s+"
            + surfaces
            + r"\s+and\s+"
            + surfaces
            + r"\s*\|\s*length\s*>\s*1",
            r"`\2` has the `\1` surface and others",
        ),
        (r"'([a-z]+)'\s+in\s+" + surfaces, r"`\2` has the `\1` surface"),
        (surfaces + r"\s*\|\s*length\s*>\s*1", r"`\1` has more than one surface"),
        (surfaces, r"the `\1` example has a surface"),
        (r"'([a-z_]+)'\s+in\s+([a-z_]+)", r"`\2` has `\1`"),
        (r"\b([a-z_]+)\s*==\s*'([^']*)'", r"`\1` is `\2`"),
        (r"\b([a-z_]+)\s*!=\s*'([^']*)'", r"`\1` is not `\2`"),
    ]
    for pattern, replacement in rules:
        text = re.sub(pattern, replacement, text)
    plain = re.sub(r"`[^`]*`", "", text)
    if re.search(r"[\[\]|'=<>]", plain):
        return f"`{test}`"
    keep = {
        "the",
        "block",
        "blocks",
        "any",
        "of",
        "and",
        "or",
        "not",
        "is",
        "at",
        "root",
        "has",
        "only",
        "surface",
        "surfaces",
        "others",
        "more",
        "than",
        "one",
        "example",
        "a",
    }
    parts = re.split(r"(`[^`]*`)", text)
    return (
        "".join(
            part
            if part.startswith("`")
            else re.sub(
                r"\b([a-z][a-z_]+)\b",
                lambda m: m.group(1) if m.group(1) in keep else f"`{m.group(1)}`",
                part,
            )
            for part in parts
        )
        .replace("(", "")
        .replace(")", "")
    )


def render_context(data: Mapping[str, Any]) -> dict[str, Any]:
    """
    Build the context copier renders files with, for some given answers.

    :param data: The given answers, as in a ``--data-file``.
    :returns: Every answer (given or default) plus the BlocksContext additions
        (``enabled_blocks``, ``block_folders``, ``example_surfaces`` and the
        crate names) and the extension globals.
    """
    context, _ = resolve_answers(data)
    BlocksContext(Environment()).hook(context)  # noqa: S701 - no rendering
    # copier's own settings, as far as rendered paths read them.
    context.setdefault("_copier_conf", {"answers_file": ".copier-answers.yml"})
    return context


def rendered_files(data: Mapping[str, Any]) -> list[str]:
    """
    List the files copier renders for some answers, without rendering them.

    Derived files (:data:`DERIVED_FILES`) are not included: tasks write them.

    :param data: The given answers, as in a ``--data-file``.
    :returns: Rendered paths, sorted.
    """
    env = _environment()
    context = render_context(data)
    files: list[str] = []
    for entry in template_entries():
        # copier drops the suffix before rendering, so a name that renders
        # empty drops the file even though the source name ends in .jinja.
        source = (
            entry.source.removesuffix(".jinja") if entry.templated else entry.source
        )
        parts = [env.from_string(part).render(context) for part in source.split("/")]
        if any(not part for part in parts):
            continue
        # A block folder of "." (the package at the root) drops out of the path.
        files.append("/".join(part for part in parts if part != "."))
    return sorted(files)


def file_purpose(entry: TemplateEntry) -> str:
    """
    Describe one rendered file.

    :param entry: The template entry.
    :returns: Its :data:`FILE_PURPOSES` entry, else its own summary, else the
        first matching :data:`FILE_PATTERNS` purpose; empty when none applies.
    """
    if entry.path in FILE_PURPOSES:
        return FILE_PURPOSES[entry.path]
    name = entry.path.rsplit("/", 1)[-1]
    markdown = name.endswith(".md")
    if entry.summary and not (markdown and "{title}" in _pattern_for(entry.path)):
        return entry.summary
    pattern = _pattern_for(entry.path)
    stem = name.split(".", 1)[0].replace("_", " ")
    return pattern.format(stem=stem, title=entry.summary or stem).strip()


def _pattern_for(path: str) -> str:
    """
    Find the first :data:`FILE_PATTERNS` purpose for a path.

    :param path: A rendered path.
    :returns: The purpose template, or ``""``.
    """
    for pattern, purpose in FILE_PATTERNS:
        if _glob(path, pattern):
            return purpose
    return ""


def folder_purpose(path: str) -> str:
    """
    Look up a rendered folder's purpose.

    :param path: A folder from a rendered path, with ``<block>`` placeholders.
    :returns: The first matching purpose in :data:`FOLDER_PURPOSES`, or ``""``.
    """
    for pattern, purpose in FOLDER_PURPOSES:
        if fnmatch.fnmatchcase(path, pattern):
            return purpose
    return ""


def structure_manifest() -> dict[str, Any]:
    """
    Build the structure manifest: every template file, derived file and folder.

    :returns: The manifest document, valid against ``structure.schema.json``.
    """
    entries = template_entries()
    folders = sorted(
        {
            "/".join(entry.path.split("/")[:depth])
            for entry in entries
            for depth in range(1, entry.path.count("/") + 1)
        }
    )
    return {
        "$schema": SCHEMA_URL + "structure.schema.json",
        "$comment": (
            "Generated from template/ by `mise run schema`; do not edit. "
            "Apache-2.0, as REUSE.toml records for every JSON file."
        ),
        "folders": [
            {"path": folder, "purpose": folder_purpose(folder)} for folder in folders
        ],
        "files": [
            {
                "source": entry.source,
                "path": entry.path,
                "conditions": list(entry.conditions),
                "blocks": list(entry.blocks),
                "answers": list(entry.answers),
                "templated": entry.templated,
                "purpose": file_purpose(entry),
            }
            for entry in entries
        ],
        "derived": [asdict(item) for item in DERIVED_FILES],
    }


def structure_text() -> str:
    """
    Render the structure manifest as committed (oxfmt's layout, final newline).

    :returns: The JSON text.
    """
    return json_doc(structure_manifest()) + "\n"


def write_structure(*, check: bool = False) -> list[Path]:
    """
    Write the structure manifest, or report that it drifted.

    :param check: Only compare; write nothing.
    :returns: ``[STRUCTURE_FILE]`` when it differs (``check``) or was
        rewritten, else empty.
    """
    text = structure_text()
    current = (
        STRUCTURE_FILE.read_text(encoding="utf-8") if STRUCTURE_FILE.exists() else None
    )
    if current == text:
        return []
    if not check:
        STRUCTURE_FILE.write_text(text, encoding="utf-8")
    return [STRUCTURE_FILE]


def _read(file: Path) -> str:
    try:
        return file.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return ""


def _glob(path: str, pattern: str) -> bool:
    """
    Match a path against a glob where ``**/`` may match no folders at all.

    :param path: A rendered path.
    :param pattern: The glob.
    :returns: Whether it matches.
    """
    if fnmatch.fnmatchcase(path, pattern):
        return True
    return pattern.startswith("**/") and fnmatch.fnmatchcase(path, pattern[3:])


def _excluded(segment: str) -> bool:
    return any(fnmatch.fnmatchcase(segment, pattern) for pattern in EXCLUDED)


def _display(source: str) -> str:
    """
    Show a template path as the path it renders to, with placeholders.

    :param source: Path under ``template/``.
    :returns: Each Jinja ``if`` tag replaced by its body, block
        folders as ``<block>``, other expressions as ``<name>``, and the
        ``.jinja`` suffix dropped.
    """
    text = _IF.sub(lambda match: match.group(2), source)
    text = _FOLDER.sub(lambda match: f"<{match.group(1)}>", text)
    text = _EXPR.sub(lambda match: f"<{match.group(1)}>", text)
    return text.removesuffix(".jinja")


@cache
def _summary(file: Path) -> str:  # noqa: C901, PLR0912
    """
    Read a template file's own one-line description.

    :param file: The template file.
    :returns: The ``#MISE description``, the first line of a Python module
        docstring, the first comment line after the license header or the
        first Markdown heading, with Jinja tags removed; empty when there is
        none.
    """
    try:
        text = file.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return ""
    text = re.sub(r"\{#.*?#\}", "", text, flags=re.S)
    text = re.sub(r"\{\{-?\s*([A-Za-z_]\w*)\s*(?:\|[^}(]*)?-?\}\}", r"<\1>", text)
    text = re.sub(r"\{\{.*?\}\}|\{%.*?%\}", "", text, flags=re.S)
    described = re.search(r'^#MISE description="((?:[^"\\]|\\.)*)"', text, re.M)
    if described:
        return _sentence(described.group(1).replace('\\"', '"'))
    name = file.name.removesuffix(".jinja")
    front = re.search(r"^---\n(.*?)\n---", text, re.S | re.M)
    if name.endswith(".md") and front:
        description = re.search(r"^description:\s*(.+)$", front.group(1), re.M)
        if description:
            return _sentence(description.group(1).strip().strip("'\""))
    if name.endswith(".py"):
        doc = re.search(r'^\s*(?:#.*\n|\s*\n)*\s*"""\s*(.+?)\s*$', text, re.M)
        if doc and doc.group(1) != '"""':
            return doc.group(1).removesuffix('"""').strip()
    markdown = name.endswith(".md")
    found: list[str] = []
    for raw in text.splitlines()[:30]:
        line = raw.strip()
        if not line or "SPDX-" in line or line in {"<!--", "-->", "---", "/**", "*/"}:
            continue
        if re.match(
            r"^(#!|# syntax=|# yaml-language-server|# shellcheck|#\s*template:)", line
        ):
            continue
        if markdown:
            heading = re.match(r"^#{1,6}\s+(.*\w.*)$", line)
            if heading:
                return heading.group(1).strip()
            continue
        comment = _COMMENT.match(line)
        if comment and comment.group(1).startswith(("hello-agentic:", ">>>", "<<<")):
            continue
        if comment and re.search(r"[A-Za-z]{3}", comment.group(1)):
            found.append(comment.group(1).strip())
            if found[-1].endswith((".", ":")) or len(found) == SUMMARY_LINES:
                break
            continue
        if found or not line.startswith(("#", "//", "/*", "*")):
            break
    return _sentence(" ".join(found).rstrip(":"))


def _sentence(text: str) -> str:
    """
    Keep the first sentence of a long description.

    :param text: The description.
    :returns: Text up to the first sentence end past 40 characters (at most
        about 200 characters), or all of it when shorter than 160 characters.
    """
    if len(text) < SHORT_TEXT:
        return text
    end = re.search(r"(?<=.{40})[.;] ", text)
    text = text[: end.start() + 1] if end else text
    if len(text) <= LONGEST_TEXT:
        return text
    return text[:LONGEST_TEXT].rsplit(" ", 1)[0] + " ..."
