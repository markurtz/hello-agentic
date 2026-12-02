# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
Adopt an existing repo into the template, so ``copier update`` can manage it.

copier cannot update a repo it did not create, so each existing repo takes one
adoption. ``plan_adoption`` reads the repo and changes nothing:

1. It infers copier answers from the repo's files: names and authors from
   ``pyproject.toml``, the owner from the git remote, blocks from the files
   present, registries and Pages from the workflows.
2. It renders the template with those answers into a scratch folder, strips
   the demo feature from it (the repo has its own code) and sorts every
   rendered file into new, identical or conflicting.
3. It lists the scripted moves for the repo's layout, any ``loguru`` imports
   and calls to migrate to stdlib logging, custom workflows and the PyPI
   environments trusted publishing must be re-pointed to.

``apply_adoption`` then does it on a new branch: the moves, every new file, and
a ``.rej`` diff next to each file the repo already has (leaving Python source
modules untouched for review). The answers file lands last, so the repo can
take ``copier update`` from then on. ``AdoptionPlan.checklist`` is the PR body.

Example:
    .. code-block:: python

        from pathlib import Path

        from hello_agentic.adopt import plan_adoption

        plan = plan_adoption(Path("../disdantic"))
        print(plan.checklist())
"""

from __future__ import annotations

import ast
import difflib
import importlib.machinery
import json
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import types
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Any

import yaml
from copier import run_copy

from extensions.blocks import SIZE_CHOICES
from extensions.versions import PYTHON_VERSIONS
from hello_agentic.migrations import steps
from hello_agentic.render import ROOT_DIR

__all__ = [
    "CANONICAL_SOURCE",
    "CONTAINER_FILES",
    "LEGACY_PATHS",
    "POLYGLOT_BLOCKS",
    "TARGET_BLOCKS",
    "AdoptionPlan",
    "Move",
    "apply_adoption",
    "infer_answers",
    "plan_adoption",
    "plan_moves",
]

CANONICAL_SOURCE: Annotated[
    str,
    "The copier source recorded in an adopted repo's answers file, whatever "
    "source rendered it, so copier update and Renovate's copier manager work.",
] = "https://github.com/markurtz/hello-agentic"
POLYGLOT_BLOCKS: Annotated[
    tuple[str, ...],
    "The polyglot blocks adoption can find, in copier's block order.",
] = ("rust", "cli", "python-ext", "wasm", "web", "api", "db", "contract", "desktop")
LEGACY_PATHS: Annotated[
    dict[str, tuple[str, str | None, str]],
    "Paths older repos use, as (action, target, reason). Actions: move (to "
    "target), remove, replace (removed; the template ships target instead) or "
    "review (left in place and listed for a person).",
] = {
    "scripts": (
        "review",
        None,
        (
            "lychee, Sybil and the oci tasks replace the usual scripts;"
            " port or delete the rest"
        ),
    ),
    "docs/scripts": (
        "move",
        "docs/.scripts",
        "docs build helpers live in docs/.scripts/",
    ),
    "docs/.gen": ("move", "docs/.scripts", "docs build helpers live in docs/.scripts/"),
    ".yamllint": ("replace", ".config/yamllint.yaml", "tool configs live in .config/"),
    ".yamllint.yaml": (
        "replace",
        ".config/yamllint.yaml",
        "tool configs live in .config/",
    ),
    "taplo.toml": (
        "replace",
        ".config/tombi.toml",
        "tombi replaces taplo; tool configs live in .config/",
    ),
    ".taplo.toml": (
        "replace",
        ".config/tombi.toml",
        "tombi replaces taplo; tool configs live in .config/",
    ),
    ".config/taplo.toml": (
        "replace",
        ".config/tombi.toml",
        "tombi replaces taplo",
    ),
    ".config/.pre-commit-config.yaml": (
        "move",
        ".pre-commit-config.yaml",
        "the hook config lives at the repo root",
    ),
    ".config/actionlint.yaml": (
        "replace",
        ".config/jactionlint.yaml",
        "jactionlint replaces actionlint",
    ),
    "docs/DEVELOPING.md": (
        "move",
        "DEVELOPING.md",
        "the contributor manual lives at the repo root",
    ),
    ".github/workflows/renovate.yml": (
        "replace",
        ".github/workflows/dependencies.yml",
        "dependencies.yml replaces renovate.yml",
    ),
    "llms-full.txt": (
        "remove",
        None,
        "index-first llms.txt replaces full-text llms-full.txt dumps",
    ),
    ".detect-secrets.scan.json": ("remove", None, "gitleaks replaces detect-secrets"),
    "cst.yaml": ("replace", ".config/cst.yaml", "port any custom structure tests"),
    ".devcontainer/Dockerfile": (
        "remove",
        None,
        "the dev container uses mise on a stock image",
    ),
    "docker-compose.yml": ("replace", "compose.yaml", "port services to compose.yaml"),
    "docker-compose.yaml": ("replace", "compose.yaml", "port services to compose.yaml"),
    "diff.txt": ("remove", None, "a stray working file"),
    "mkdocs.yml": (
        "replace",
        "zensical.toml",
        "port the nav and extra pages to zensical.toml",
    ),
    "docs/stylesheets": ("remove", None, "the Zensical theme needs no custom CSS"),
}
TARGET_BLOCKS: Annotated[
    dict[str, str],
    "Template files that only a block renders: a legacy path replaced by one "
    "is reviewed instead of removed when that block is off.",
] = {
    "compose.yaml": "oci",
    ".config/cst.yaml": "oci",
    "zensical.toml": "docs",
    "docs/.scripts": "docs",
}
CONTAINER_FILES: Annotated[
    tuple[str, ...],
    "Files that mean a repo builds or runs containers, so the oci block is on.",
] = (
    "Dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
    "compose.yaml",
    "compose.yml",
)
SKIP_PARTS: Annotated[
    frozenset[str],
    "Folders never scanned or overlaid: VCS data, environments and build output.",
] = frozenset(
    {
        ".git",
        ".venv",
        "venv",
        "node_modules",
        "__pycache__",
        "site",
        "dist",
        "build",
        "target",
        ".next",
        ".astro",
    }
)
ALWAYS_WRITE: Annotated[
    frozenset[str],
    "Rendered files that replace the repo's copy, because copier owns them.",
] = frozenset({".copier-answers.yml"})


@dataclass(frozen=True)
class Move:
    """
    One scripted change to the repo's layout.

    :param action: ``move``, ``remove``, ``replace`` or ``review``.
    :param path: The path in the repo, relative to its root.
    :param target: Where it moves, or the template file that replaces it.
    :param reason: Why, for the plan and the PR checklist.
    """

    action: str
    path: str
    target: str | None
    reason: str


@dataclass
class AdoptionPlan:
    """
    Everything an adoption would do, worked out without changing the repo.

    :param repo: The repo being adopted.
    :param answers: The inferred copier answers.
    :param sources: Where each answer came from, by answer name.
    :param moves: Scripted layout changes.
    :param new: Rendered files the repo does not have yet.
    :param same: Rendered files the repo already has, byte for byte.
    :param conflicts: Rendered files that differ from the repo's copy.
    :param manual: Per module, ``loguru`` calls to port to stdlib ``logging``.
    :param workflows: The repo's workflows the template does not ship.
    :param publishers: PyPI publishing jobs as ``file: environment``.
    :param render: The scratch render the plan compared against.
    """

    repo: Path
    answers: dict[str, Any]
    sources: dict[str, str]
    moves: list[Move] = field(default_factory=list)
    new: list[str] = field(default_factory=list)
    same: list[str] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)
    manual: dict[str, list[str]] = field(default_factory=dict)
    workflows: list[str] = field(default_factory=list)
    publishers: list[str] = field(default_factory=list)
    render: Path | None = None
    _scratch_root: Path | None = field(default=None, repr=False, compare=False)

    def cleanup(self) -> None:
        """Remove the temporary scratch directory if owned by this plan."""
        if self._scratch_root is not None:
            shutil.rmtree(self._scratch_root, ignore_errors=True)
            self._scratch_root = None

    def __enter__(self) -> AdoptionPlan:
        return self

    def __exit__(self, *_: object) -> None:
        self.cleanup()

    def answers_yaml(self) -> str:
        """Return the inferred answers as YAML, each commented with its source."""
        lines = [
            "# Draft answers inferred by hello-agentic:adopt. Check each one,",
            "# then pass this file back with --answers.",
        ]
        for key, value in self.answers.items():
            source = self.sources.get(key, "template default")
            lines.append(f"{key}: {_inline(value)}  # {source}")
        return "\n".join(lines) + "\n"

    def checklist(self) -> str:
        """Return the draft PR body: what changed and what is left to do."""
        out = [
            f"# Adopt markurtz/hello-agentic in {self.repo.name}",
            "",
            "This branch adopts the template, so `copier update` works from now on.",
            "",
            "## Answers",
            "",
            "| Answer | Value | From |",
            "| :-- | :-- | :-- |",
        ]
        for key, value in self.answers.items():
            source = self.sources.get(key, "template default")
            out.append(f"| `{key}` | `{_inline(value)}` | {source} |")
        out += ["", "## Moves", ""]
        out += [_move_line(move) for move in self.moves] or ["No legacy paths found."]
        out += [
            "",
            "## Template files",
            "",
            f"- {len(self.new)} new, {len(self.same)} already identical.",
            (
                f"- {len(self.conflicts)} differ from the repo's copy. The repo's"
                " version is kept and the template's change is in `<file>.rej`:"
            ),
            "",
        ]
        out += [f"  - [ ] `{path}`" for path in self.conflicts]
        out += ["", "## loguru to stdlib logging", ""]
        if not self.manual:
            out.append("No loguru uses found.")
        else:
            out.append(
                "Port the following `loguru` imports and calls to stdlib `logging`"
                " (source files were left untouched):"
            )
            out.append("")
            for module in sorted(self.manual):
                out += [
                    f"- [ ] `{module}` {item}"
                    for item in sorted(self.manual[module], key=_line)
                ]
        out += ["", "## Workflows to port", ""]
        out += [
            f"- [ ] `{path}`: not in the template; port its logic, then delete it"
            for path in self.workflows
        ] or ["None: every workflow is the template's."]
        out += ["", "## PyPI trusted publishing", ""]
        out += [
            f"- [ ] {entry}: re-point the PyPI trusted publisher to `release.yml`,"
            " environment `pypi`"
            for entry in self.publishers
        ] or ["No PyPI publishing found."]
        out += [
            "",
            "## Before merging",
            "",
            "- [ ] `mise trust && mise run setup`",
            "- [ ] Resolve each `.rej` file, then delete it",
            "- [ ] `mise run gen` and commit the derived files",
            "- [ ] `mise run check` and `mise run security` pass",
            "- [ ] Port the remaining workflows and loguru uses above",
            "",
        ]
        return "\n".join(out)


def infer_answers(repo: Path) -> tuple[dict[str, Any], dict[str, str]]:
    """
    Infer copier answers from an existing repo's files.

    Only answers the repo gives evidence for are set; copier's defaults fill in
    the rest when the template renders.

    :param repo: The repo root.
    :returns: The answers, and a note on where each one came from.
    """
    found = _Answers()
    _infer_identity(repo, found)
    _infer_shape(repo, found)
    _infer_releases(repo, found)
    return found.answers, found.sources


@dataclass
class _Answers:
    """Inferred answers and the evidence for each, filled in by the helpers."""

    answers: dict[str, Any] = field(default_factory=dict)
    sources: dict[str, str] = field(default_factory=dict)

    def put(self, key: str, value: Any, source: str) -> None:
        """Record one answer and where it came from."""
        self.answers[key] = value
        self.sources[key] = source


def _infer_identity(repo: Path, found: _Answers) -> None:
    """Names, authors, owner and year, from pyproject, the remote and LICENSE."""
    candidates = [
        (_pyproject(repo).get("project", {}), "pyproject.toml"),
        (_cargo_package(repo), "Cargo.toml"),
        (_package_json(repo), "package.json"),
    ]
    project, origin = next(
        ((data, label) for data, label in candidates if data.get("name")),
        next(((data, label) for data, label in candidates if data), ({}, "")),
    )
    if project.get("name"):
        found.put("project_name", project["name"], f"{origin} name")
    else:
        found.put("project_name", repo.name, "folder name")
    if project.get("description"):
        found.put("description", project["description"], f"{origin} description")
    raw_authors = project.get("authors")
    author = raw_authors[0] if isinstance(raw_authors, list) and raw_authors else {}
    if isinstance(author, str):
        # Cargo and npm write person strings as "Name <email> (url)".
        match = re.fullmatch(r"\s*(.*?)\s*(?:<([^>]+)>)?\s*(?:\(([^)]+)\))?\s*", author)
        author = {"name": match[1], "email": match[2]} if match else {}
    elif not isinstance(author, dict):
        author = {}
    if isinstance(author.get("name"), str) and author["name"]:
        found.put("author_name", author["name"], f"{origin} authors")
        found.put("license_holder", author["name"], f"{origin} authors")
    if isinstance(author.get("email"), str) and author["email"]:
        found.put("author_email", author["email"], f"{origin} authors")
    if remote := _github_remote(repo):
        found.put("owner", remote[0], "git remote origin")
        found.put("repo_name", remote[1], "git remote origin")
    if year := _copyright_year(repo):
        found.put("year", year, "LICENSE or NOTICE copyright line")


def _package_json(repo: Path) -> dict[str, Any]:
    """
    Read the root package.json as pyproject-style identity fields.

    :param repo: The repo root.
    :returns: ``name``, ``description`` and ``authors`` when present; a scope
        (``@owner/``) is dropped from the name.
    """
    try:
        package = json.loads((repo / "package.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(package, dict):
        return {}
    found: dict[str, Any] = {}
    if isinstance(package.get("name"), str):
        found["name"] = package["name"].rpartition("/")[2]
    if isinstance(package.get("description"), str):
        found["description"] = package["description"]
    author = package.get("author")
    if isinstance(author, dict):
        author = {
            key: author[key]
            for key in ("name", "email")
            if isinstance(author.get(key), str)
        }
    elif not isinstance(author, str):
        author = None
    if author:
        found["authors"] = [author]
    return found


def _primary(repo: Path, stack: dict[str, str], *, python: bool) -> str:
    """
    Pick the block at the repo root from its root manifest.

    A web app at the root with crates beside it is web-first; a root Cargo.toml
    with a ``[package]`` is Rust-first.

    :param repo: The repo to adopt.
    :param stack: The polyglot blocks found.
    :param python: Whether there is a root pyproject.toml.
    :returns: python, rust or web.
    """
    if python:
        return "python"
    cargo = repo / "Cargo.toml"
    if cargo.is_file() and "[package]" in cargo.read_text(encoding="utf-8"):
        return "rust"
    if (repo / "package.json").is_file() and "web" in stack:
        return "web"
    return "rust" if "rust" in stack else "web"


def _pick_size(repo: Path, stack: dict[str, str], *, python: bool) -> tuple[str, str]:
    """Choose the template size and explanation from files detected in the repo."""
    extra = set(stack)
    if not python and extra == {"rust"} and not (repo / "crates").is_dir():
        return "rust", "root Cargo.toml present with no workspace crates"
    if not python and extra == {"web"} and not (repo / "apps").is_dir():
        return "web", "root web package.json present"
    if stack:
        return "polyglot", "Cargo.toml, a web or desktop app, or an API present"
    if python:
        return "python", "pyproject.toml present"
    return "general", "no pyproject.toml, Cargo.toml or web app"


def _infer_shape(repo: Path, found: _Answers) -> None:
    """Size, package, blocks and Python options, from the files present."""
    root_python = (repo / "pyproject.toml").is_file()
    pkg_python = (repo / "packages/python/pyproject.toml").is_file()
    python = root_python or pkg_python
    stack = _polyglot_blocks(repo)
    size, why = _pick_size(repo, stack, python=python)
    found.put("size", size, why)
    primary = _primary(repo, stack, python=root_python)
    if size == "polyglot":
        found.put("primary", primary, "the primary language")
    if python and (package := _package(repo, root_python=root_python)):
        base = "src/" if root_python else "packages/python/"
        if root_python:
            prefix = (
                "src/" if (repo / "src" / package / "__init__.py").is_file() else ""
            )
        else:
            prefix = (
                "packages/python/src/"
                if (repo / "packages/python/src" / package / "__init__.py").is_file()
                else base
            )
        found.put("package_name", package, f"{prefix}{package}/__init__.py")
    containers = CONTAINER_FILES
    blocks = [
        name
        for name, present in (
            ("docs", _has_docs(repo)),
            ("python", python),
            ("oci", any((repo / name).is_file() for name in containers)),
            ("notebooks", python and _has_notebooks(repo)),
        )
        if present
    ]
    blocks += [name for name in POLYGLOT_BLOCKS if name in stack]
    # copier's block order, so the answers read like a fresh render's.
    order = SIZE_CHOICES["polyglot"]
    blocks.sort(key=lambda name: order.index(name) if name in order else len(order))
    why = (
        "files present (docs site, pyproject, Dockerfile, Cargo.toml, package.json, "
        "FastAPI, Alembic, Tauri, marimo)"
    )
    if size == "polyglot" and not python and "python-ext" in blocks:
        blocks = [name for name in blocks if name != "python-ext"]
        why += "; python-ext left off (requires the python block)"
    found.put("blocks", blocks, why)
    if "web" in stack:
        found.put(
            "web_framework",
            stack["web"],
            f"{stack['web']} in the web app's package.json",
        )
    cargo = _cargo_text(repo)
    if "rust" in stack and "criterion" in cargo:
        found.put("benchmarks", True, "criterion in a Cargo.toml")
    if "rust" in stack and ("proptest" in cargo or "cargo-fuzz" in cargo):
        found.put("fuzzing", True, "proptest or cargo-fuzz in a Cargo.toml")
    if not python:
        return
    pyproject_path = repo / (
        "pyproject.toml" if root_python else "packages/python/pyproject.toml"
    )
    project = _read_toml(pyproject_path).get("project", {})
    floor = _python_floor(project.get("requires-python", ""))
    versions = [v for v in PYTHON_VERSIONS if floor is None or _vtuple(v) >= floor]
    found.put(
        "python_versions",
        versions or list(PYTHON_VERSIONS),
        "requires-python, raised to supported versions",
    )
    if "hypothesis" in pyproject_path.read_text(encoding="utf-8", errors="replace"):
        found.put(
            "fuzzing",
            True,
            f"hypothesis in {pyproject_path.relative_to(repo).as_posix()}",
        )


def _polyglot_blocks(repo: Path) -> dict[str, str]:
    """
    Find the Rust and web blocks a repo already has.

    :param repo: The repo root.
    :returns: Block name to evidence; for ``web``, the framework (next or astro).
    """
    found: dict[str, str] = {}
    cargo = _cargo_text(repo)
    if cargo:
        found["rust"] = "Cargo.toml"
        if "clap" in cargo or any(_cargo_files(repo, "src/main.rs")):
            found["cli"] = "a binary crate"
        if "pyo3" in cargo:
            found["python-ext"] = "pyo3"
        if "wasm-bindgen" in cargo:
            found["wasm"] = "wasm-bindgen"
    for manifest in [repo / "package.json", *sorted(repo.glob("apps/*/package.json"))]:
        if not manifest.is_file():
            continue
        try:
            package = json.loads(manifest.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        dependencies = {
            **package.get("dependencies", {}),
            **package.get("devDependencies", {}),
        }
        for framework in ("next", "astro"):
            if framework in dependencies:
                found["web"] = framework
                break
        if "web" in found:
            break
    found.update(_app_blocks(repo))
    return found


def _app_blocks(repo: Path) -> dict[str, str]:
    """
    Find the api, db, desktop and contract blocks a repo already has.

    Only apps beside the root package map to blocks: a root FastAPI or Alembic
    setup is the package itself, for a person to place.

    :param repo: The repo root.
    :returns: Block name to evidence.
    """
    found: dict[str, str] = {}
    apps = "\n".join(
        path.read_text(encoding="utf-8", errors="replace")
        for path in sorted(repo.glob("apps/*/pyproject.toml"))
    )
    if "fastapi" in apps:
        found["api"] = "FastAPI in apps/*/pyproject.toml"
    if any(repo.glob("apps/*/alembic.ini")):
        found["db"] = "apps/*/alembic.ini"
    if (
        any(repo.glob("apps/*/src-tauri/tauri.conf.json"))
        or (repo / "src-tauri/tauri.conf.json").is_file()
    ):
        found["desktop"] = "tauri.conf.json"
    if any(
        "openapi-typescript" in text
        or "openapi-fetch" in text
        or "@hey-api/openapi-ts" in text
        for text in _package_texts(repo)
    ):
        found["contract"] = "an OpenAPI client package"
    return found


def _pyproject_text(repo: Path) -> str:
    """Join root, packages/python and apps/*/ pyproject.toml files."""
    paths = [
        repo / "pyproject.toml",
        repo / "packages/python/pyproject.toml",
        *sorted(repo.glob("apps/*/pyproject.toml")),
    ]
    return "\n".join(
        path.read_text(encoding="utf-8", errors="replace")
        for path in paths
        if path.is_file()
    )


def _package_texts(repo: Path) -> list[str]:
    """Every package.json at the root, in apps/ and in packages/."""
    paths = [
        repo / "package.json",
        *sorted(repo.glob("apps/*/package.json")),
        *sorted(repo.glob("packages/*/package.json")),
    ]
    return [
        path.read_text(encoding="utf-8", errors="replace")
        for path in paths
        if path.is_file()
    ]


def _has_notebooks(repo: Path) -> bool:
    """Report whether pyproject.toml names marimo and notebooks/ holds notebooks."""
    return "marimo" in _pyproject_text(repo) and any((repo / "notebooks").rglob("*.py"))


def _cargo_files(repo: Path, name: str) -> list[Path]:
    """Find the files called ``name`` in the root crate and the crates/ folder."""
    return [
        path
        for path in [repo / name, *sorted(repo.glob(f"crates/*/{name}"))]
        if path.is_file()
    ]


def _cargo_text(repo: Path) -> str:
    """Every Cargo.toml of the workspace (root, crates/*, fuzz/), joined."""
    paths = _cargo_files(repo, "Cargo.toml")
    paths += sorted(repo.glob("fuzz/Cargo.toml")) + sorted(
        repo.glob("crates/*/fuzz/Cargo.toml")
    )
    return "\n".join(
        path.read_text(encoding="utf-8", errors="replace") for path in paths
    )


def _infer_releases(repo: Path, found: _Answers) -> None:
    """Registries, the PyPI index and Pages, from the workflows."""
    workflows = _workflow_text(repo)
    blocks = found.answers["blocks"]
    publish = r"pypa/gh-action-pypi-publish|twine upload|uv publish|hatch publish"
    registries = [
        name
        for name, present in (
            ("pypi", "python" in blocks and re.search(publish, workflows)),
            (
                "crates",
                "rust" in blocks and re.search(r"cargo (?:\+\S+ )?publish", workflows),
            ),
            (
                "npm",
                "wasm" in blocks and re.search(r"(?:npm|pnpm|yarn) publish", workflows),
            ),
            # ghcr.io/pypa/ is the PyPI publish action's own image, not a push.
            ("ghcr", "oci" in blocks and re.search(r"ghcr\.io/(?!pypa/)", workflows)),
        )
        if present
    ]
    found.put(
        "registries", registries, "publish steps in .github/workflows/ and actions/"
    )
    test_only = "test.pypi.org" in workflows and "upload.pypi.org" not in workflows
    if "pypi" in registries and test_only:
        found.put("pypi_repository", "testpypi", "workflows publish to TestPyPI only")
    if "docs" in blocks:
        deploy = r"gh-pages|deploy-pages|gh-deploy|peaceiris|mike deploy"
        pages = bool(re.search(deploy, workflows))
        found.put(
            "pages",
            pages,
            "a gh-pages deploy in .github/workflows/" if pages else "no Pages deploy",
        )


def plan_moves(repo: Path, blocks: list[str] | None = None) -> list[Move]:
    """
    List the scripted layout changes for a repo, from what it holds.

    :param repo: The repo root.
    :param blocks: The blocks the adoption turns on; None means every block.
        A legacy path whose replacement only an off block renders is listed
        for review and left in place.
    :returns: One move per legacy path present: a Rust root's ``src/main.rs``
        first, then ``tests/python/``.
    """
    moves = []
    rust_root = (repo / "Cargo.toml").is_file() and not (
        repo / "pyproject.toml"
    ).is_file()
    if rust_root and (repo / "src/main.rs").is_file():
        # A Rust-first repo's root crate is the library; the binary is crates/cli.
        moves.append(
            Move(
                "review",
                "src/main.rs",
                "crates/cli/src/main.rs",
                "the root crate is the library; the command line lives in crates/cli",
            )
        )
    if (repo / "tests/python").is_dir():
        moves.append(
            Move("move", "tests/python", "tests", "tests live under tests/<tier>/")
        )
    for path, (action, target, reason) in LEGACY_PATHS.items():
        if not (repo / path).exists():
            continue
        needs = TARGET_BLOCKS.get(target or "")
        if needs and blocks is not None and needs not in blocks:
            note = (
                f"the {needs} block is off, so nothing replaces it;"
                " keep or port it by hand"
            )
            moves.append(Move("review", path, target, note))
        else:
            moves.append(Move(action, path, target, reason))
    return moves


def _resolve_vcs_ref(source: str | Path, vcs_ref: str | None) -> str | None:
    if vcs_ref is not None:
        return vcs_ref
    if (Path(str(source)) / ".git").exists():
        return _latest_tag(source) or "HEAD"
    return None


def _prepare_render_dir(render: Path) -> None:
    if render.is_symlink() or (render.exists() and not render.is_dir()):
        render.unlink()
    elif render.exists():
        shutil.rmtree(render)


def plan_adoption(
    repo: Path,
    *,
    source: str | Path = ROOT_DIR,
    vcs_ref: str | None = None,
    answers: dict[str, Any] | None = None,
    scratch: Path | None = None,
) -> AdoptionPlan:
    """
    Work out an adoption without changing the repo.

    :param repo: The repo root.
    :param source: The copier source, the generator by default.
    :param vcs_ref: The template version to adopt; by default the source's
        latest release tag, so the answers file records a published version.
    :param answers: Answers to use instead of the inferred ones, such as a
        reviewed draft; inferred answers fill any gaps.
    :param scratch: Folder for the render; a temporary one by default. It is
        kept, so ``apply_adoption`` can reuse it.
    :returns: The plan.
    """
    repo = repo.resolve()
    inferred, sources = infer_answers(repo)
    for key in answers or {}:
        sources[key] = "--answers file"
    merged = {**inferred, **(answers or {})}
    if scratch is None:
        owned_scratch: Path | None = Path(tempfile.mkdtemp(prefix="adopt-"))
        scratch_base = owned_scratch
    else:
        owned_scratch = None
        scratch_base = scratch
    render = scratch_base / repo.name
    try:
        _prepare_render_dir(render)
        run_copy(
            str(source),
            render,
            data=merged,
            vcs_ref=_resolve_vcs_ref(source, vcs_ref),
            defaults=True,
            unsafe=True,
            quiet=True,
            skip_tasks=True,
        )
        _strip_demo(render)
        _canonical_source(render)
        plan = AdoptionPlan(
            repo=repo,
            answers=merged,
            sources=sources,
            render=render,
            _scratch_root=owned_scratch,
        )
        blocks = yaml.safe_load(
            (render / ".copier-answers.yml").read_text(encoding="utf-8")
        ).get("blocks")
        plan.moves = plan_moves(repo, blocks if isinstance(blocks, list) else None)
        _sort_rendered(plan)
        _scan_loguru(plan)
        rendered = {path.name for path in (render / ".github/workflows").glob("*.y*ml")}
        for workflow in sorted((repo / ".github/workflows").glob("*.y*ml")):
            if workflow.name not in rendered:
                plan.workflows.append(workflow.relative_to(repo).as_posix())
            plan.publishers += _publishers(workflow, repo)
    except BaseException:
        if owned_scratch is not None:
            shutil.rmtree(owned_scratch, ignore_errors=True)
        raise
    return plan


def _same_entry(current: Path, rendered: Path) -> bool:
    """Compare a repo entry and a rendered entry without reading across symlinks."""
    if current.is_symlink() or rendered.is_symlink():
        return (
            current.is_symlink()
            and rendered.is_symlink()
            and current.readlink() == rendered.readlink()
        )
    if not (current.is_file() and rendered.is_file()):
        return False
    return current.read_bytes() == rendered.read_bytes()


def _sort_rendered(plan: AdoptionPlan) -> None:
    """File each rendered path as new, identical or conflicting, after the moves."""
    render = plan.render or plan.repo
    renamed = {
        move.path: move.target
        for move in plan.moves
        if move.action == "move" and move.target
    }
    removed = {move.path for move in plan.moves if move.action in {"remove", "replace"}}
    for path in _files(render):
        relative = path.relative_to(render).as_posix()
        current = _after_moves(plan.repo, relative, renamed, removed)
        if relative in ALWAYS_WRITE or current is None:
            plan.new.append(relative)
        elif _same_entry(current, path):
            plan.same.append(relative)
        else:
            plan.conflicts.append(relative)


def _scan_loguru(plan: AdoptionPlan) -> None:
    """Record ``loguru`` imports and logger calls in each Python module for review."""
    # Paths that go away or wait for a person's review are skipped.
    removed = [move.path for move in plan.moves if move.action in {"remove", "review"}]
    for module in _files(plan.repo):
        if module.is_symlink() or not module.is_file():
            continue
        relative = module.relative_to(plan.repo).as_posix()
        if module.suffix != ".py" or any(
            relative == path or relative.startswith(f"{path}/") for path in removed
        ):
            continue
        text = module.read_text(encoding="utf-8", errors="replace")
        if "loguru" not in text:
            continue
        findings = _find_loguru_uses(text)
        if findings:
            plan.manual[relative] = findings


def _collect_loguru_imports(
    nodes: list[ast.AST],
) -> tuple[set[str], set[str], list[str]]:
    logger_names: set[str] = set()
    module_names: set[str] = set()
    findings: list[str] = []
    for node in nodes:
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "loguru":
                    module_names.add(alias.asname or alias.name)
                    findings.append(
                        f"line {node.lineno}: import loguru (port to stdlib logging)"
                    )
        elif (
            isinstance(node, ast.ImportFrom)
            and node.module == "loguru"
            and node.level == 0
        ):
            imported = ", ".join(alias.name for alias in node.names)
            for alias in node.names:
                if alias.name == "logger":
                    logger_names.add(alias.asname or alias.name)
            findings.append(
                f"line {node.lineno}: from loguru import {imported}"
                " (port to stdlib logging)"
            )
    return logger_names, module_names, findings


def _find_loguru_uses(text: str) -> list[str]:
    """Return human-readable ``line N: ...`` entries for ``loguru`` uses in source."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        msg = "line 1: could not parse Python syntax (contains 'loguru'; inspect)"
        return [msg]

    nodes = list(ast.walk(tree))
    logger_names, module_names, findings = _collect_loguru_imports(nodes)
    if not logger_names and not module_names:
        return []

    for node in nodes:
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
            continue
        target = node.func.value
        if isinstance(target, ast.Name) and target.id in logger_names:
            findings.append(
                f"line {node.lineno}: {target.id}.{node.func.attr}() call"
                " (port to stdlib logging)"
            )
        elif (
            isinstance(target, ast.Attribute)
            and target.attr == "logger"
            and isinstance(target.value, ast.Name)
            and target.value.id in module_names
        ):
            findings.append(
                f"line {node.lineno}: {target.value.id}.logger.{node.func.attr}()"
                " call (port to stdlib logging)"
            )

    return sorted(findings, key=_line)


def _apply_move(repo: Path, move: Move) -> list[str]:
    path = repo / move.path
    if move.path == "tests/python" or not (path.exists() or path.is_symlink()):
        return []
    if move.action == "move" and move.target:
        dest = repo / move.target
        if dest.exists() or dest.is_symlink():
            return [f"kept {move.path}: {move.target} already exists"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(path), str(dest))
        return [f"moved {move.path} to {move.target}"]
    if move.action in {"remove", "replace"}:  # "review" stays for a person
        if path.is_symlink() or not path.is_dir():
            path.unlink()
        else:
            shutil.rmtree(path)
        return [f"removed {move.path} ({move.reason})"]
    return []


def _copy_rendered(rendered: Path, target: Path) -> None:
    if target.is_symlink():
        target.unlink()
    elif target.is_dir():
        shutil.rmtree(target)
    if rendered.is_symlink():
        target.symlink_to(rendered.readlink())
    else:
        shutil.copy2(rendered, target, follow_symlinks=False)


def apply_adoption(
    plan: AdoptionPlan, *, branch: str = "hello-agentic/adopt"
) -> list[str]:
    """
    Carry out a plan on a new branch of the repo, leaving the result unstaged.

    :param plan: A plan from ``plan_adoption``, with its render still on disk.
    :param branch: The branch to create from the current ``HEAD``.
    :returns: One line per change, for the log.
    :raises RuntimeError: If the repo has uncommitted changes or the render is gone.
    """
    repo = plan.repo
    if plan.render is None or not plan.render.is_dir():
        raise RuntimeError("the plan's render is gone; plan again")
    status = _git(repo, "status", "--porcelain")
    if status.strip():
        raise RuntimeError("commit or stash the repo's changes first")
    _git(repo, "switch", "--create", branch)
    log = [f"created branch {branch}"]
    log += steps.move_tests_python(repo)
    for move in plan.moves:
        log += _apply_move(repo, move)
    for relative in [*plan.new, *plan.conflicts]:
        rendered = plan.render / relative
        target = repo / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if (
            relative in plan.conflicts
            and (target.exists() or target.is_symlink())
            and relative not in ALWAYS_WRITE
        ):
            rejected = target.with_name(target.name + ".rej")
            rejected.write_text(_diff(target, rendered, relative), encoding="utf-8")
            log.append(f"kept {relative}; the template's version is in {relative}.rej")
        else:
            _copy_rendered(rendered, target)
            log.append(f"wrote {relative}")
    return log


def _latest_tag(source: str | Path) -> str | None:
    """Find the newest ``v*`` tag of a local git source (None: remote or no tags)."""
    path = Path(str(source))
    if not (path / ".git").exists():
        return None
    result = subprocess.run(
        ["git", "-C", str(path), "tag", "--list", "v*", "--sort=-v:refname"],
        capture_output=True,
        text=True,
        check=False,
    )
    tags = result.stdout.split()
    return tags[0] if result.returncode == 0 and tags else None


def _canonical_source(render: Path) -> None:
    """Record :data:`CANONICAL_SOURCE` in the answers file instead of a local path."""
    answers = render / ".copier-answers.yml"
    text = answers.read_text(encoding="utf-8")
    answers.write_text(
        re.sub(r"(?m)^_src_path: .*$", f"_src_path: {CANONICAL_SOURCE}", text),
        encoding="utf-8",
    )


def _strip_demo(render: Path) -> None:
    """
    Remove the demo feature from a render, as ``hello-agentic:strip`` would.

    An adopted repo has its own code, so the demo would only add files to
    delete. The render's own strip script does the work, so the rules match.
    """
    script = render / ".config/mise/tasks/hello-agentic/strip"
    if not script.is_file():
        return
    loader = importlib.machinery.SourceFileLoader("template_strip", str(script))
    module = types.ModuleType(loader.name)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    for path in _files(render):
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if module.demo_file(text):
            path.unlink()
            for parent in path.parents:
                if parent == render or any(parent.iterdir()):
                    break
                parent.rmdir()
        elif (stripped := module.strip_text(text, str(path))) != text:
            path.write_text(stripped, encoding="utf-8")


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout


def _files(root: Path) -> list[Path]:
    return sorted(
        path
        for path in root.rglob("*")
        if (path.is_file() or path.is_symlink())
        and not SKIP_PARTS & set(path.relative_to(root).parts)
    )


def _after_moves(
    repo: Path, relative: str, renamed: dict[str, str], removed: set[str]
) -> Path | None:
    """Return the repo file that sits at ``relative`` once the moves are done."""
    for old, new in renamed.items():
        if relative == new or relative.startswith(f"{new}/"):
            candidate = repo / old / relative[len(new) :].lstrip("/")
            if candidate.is_file():
                return candidate
    path = repo / relative
    if any(relative == gone or relative.startswith(f"{gone}/") for gone in removed):
        return None
    return path if path.is_file() else None


def _diff_lines(path: Path) -> list[str]:
    if path.is_symlink():
        return [f"symlink -> {path.readlink()}\n"]
    if path.is_file():
        return path.read_text(encoding="utf-8", errors="replace").splitlines(
            keepends=True
        )
    return []


def _diff(current: Path, rendered: Path, relative: str) -> str:
    return "".join(
        difflib.unified_diff(
            _diff_lines(current),
            _diff_lines(rendered),
            f"a/{relative} (repo)",
            f"b/{relative} (template)",
        )
    )


def _read_toml(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError:
        return {}


def _pyproject(repo: Path) -> dict[str, Any]:
    return _read_toml(repo / "pyproject.toml")


def _cargo_package(repo: Path) -> dict[str, Any]:
    """Read the root crate's [package], over the workspace's [workspace.package]."""
    cargo = _read_toml(repo / "Cargo.toml")
    if not cargo:
        return {}
    # `key.workspace = true` entries defer to [workspace.package].
    own = {
        key: value
        for key, value in cargo.get("package", {}).items()
        if not isinstance(value, dict)
    }
    return {**cargo.get("workspace", {}).get("package", {}), **own}


def _github_remote(repo: Path) -> tuple[str, str] | None:
    try:
        url = _git(repo, "remote", "get-url", "origin").strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    match = re.search(r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?/?$", url)
    return (match[1], match[2]) if match else None


def _copyright_year(repo: Path) -> int | None:
    years = []
    for name in ("NOTICE", "LICENSE", "LICENSE.md"):
        path = repo / name
        if path.is_file():
            text = path.read_text(encoding="utf-8", errors="replace")
            years += [
                int(y) for y in re.findall(r"[Cc]opyright\D{0,12}((?:19|20)\d\d)", text)
            ]
    return min(years) if years else None


def _package(repo: Path, *, root_python: bool = True) -> str | None:
    bases = (
        (repo / "src", repo)
        if root_python
        else (repo / "packages/python/src", repo / "packages/python")
    )
    for base in bases:
        packages = sorted(
            path.parent.name
            for path in base.glob("*/__init__.py")
            if path.parent.name not in {"tests", "docs", "scripts", "examples"}
        )
        if packages:
            return packages[0]
    return None


def _has_docs(repo: Path) -> bool:
    if (repo / "mkdocs.yml").is_file() or (repo / "zensical.toml").is_file():
        return True
    return any((repo / "docs").glob("*.md"))


def _line(item: str) -> int:
    match = re.match(r"line (\d+):", item)
    return int(match.group(1)) if match else 0


def _workflow_text(repo: Path) -> str:
    # Local composite actions count too: publish steps often live in one.
    paths = [
        *sorted((repo / ".github/workflows").glob("*.y*ml")),
        *sorted((repo / ".github/actions").glob("**/action.y*ml")),
    ]
    return "\n".join(
        path.read_text(encoding="utf-8", errors="replace")
        for path in paths
        if not path.is_symlink() and path.is_file()
    )


def _publishers(workflow: Path, repo: Path) -> list[str]:
    if workflow.is_symlink() or not workflow.is_file():
        return []
    try:
        data = yaml.safe_load(workflow.read_text(encoding="utf-8", errors="replace"))
    except (OSError, yaml.YAMLError):
        return []
    if not isinstance(data, dict):
        return []
    jobs = data.get("jobs")
    if not isinstance(jobs, dict):
        return []
    found = []
    for name, job in jobs.items():
        if not isinstance(job, dict):
            continue
        text = yaml.safe_dump(job)
        if "pypa/gh-action-pypi-publish" not in text:
            continue
        environment = job.get("environment")
        if isinstance(environment, dict):
            environment = environment.get("name")
        found.append(
            f"`{workflow.relative_to(repo).as_posix()}` job `{name}`"
            f" (environment `{environment or 'none'}`)"
        )
    return found


def _python_floor(spec: str) -> tuple[int, ...] | None:
    match = re.search(r">=\s*(\d+\.\d+)", spec)
    return _vtuple(match[1]) if match else None


def _vtuple(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def _inline(value: Any) -> str:
    """One-line YAML for a value: flow lists, quoted strings where needed."""
    dumped = yaml.safe_dump(value, default_flow_style=True, width=10_000)
    return dumped.strip().removesuffix("...").strip()


def _move_line(move: Move) -> str:
    if move.action == "review":
        return f"- [ ] `{move.path}` is kept for review: {move.reason}."
    if move.action == "move":
        return f"- `{move.path}` moves to `{move.target}`: {move.reason}."
    if move.action == "replace":
        return (
            f"- `{move.path}` is removed; the template ships `{move.target}`:"
            f" {move.reason}."
        )
    return f"- `{move.path}` is removed: {move.reason}."
