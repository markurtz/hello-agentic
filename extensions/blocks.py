"""Block metadata for templates: ``enabled_blocks``, ``block(name)`` and ``paths(name)`` (A4.5).

Loaded by copier through copier-template-extensions as ``extensions/blocks.py:BlocksExtension``.
The file is self-contained because copier loads it by path, not as part of a package.
"""

from __future__ import annotations

import tomllib
from functools import cache
from pathlib import Path
from typing import Any

from copier_template_extensions import ContextHook
from jinja2 import pass_context
from jinja2.ext import Extension

BLOCKS_DIR = Path(__file__).resolve().parent.parent / "blocks"
ALWAYS_ON = ("core",)
KINDS = {"core", "site", "root", "crate", "app", "lib"}

# Blocks a size may turn on, and the ones it turns on by default (A3.10).
# Only implemented blocks are listed; later phases add the rest.
SIZE_CHOICES: dict[str, tuple[str, ...]] = {
    "general": ("docs",),
    "python": ("docs",),
    "polyglot": ("docs",),
}
SIZE_DEFAULTS: dict[str, tuple[str, ...]] = {
    "general": ("docs",),
    "python": ("docs",),
    "polyglot": ("docs",),
}
IMPLEMENTED_SIZES = ("general",)

# Standard verbs that fan out from the root to every enabled block (A1.2).
ROOT_VERBS: dict[str, str] = {
    "setup": "Install tools, dependencies and git hooks. Never prompts",
    "format": "Rewrite files (--check only reports)",
    "lint": "Static checks that do not need types",
    "types": "Type checking",
    "security": "Secret, dependency, config and license scans",
    "test-unit": "Unit tests",
    "test-int": "Integration tests",
    "test-e2e": "End-to-end tests against built artifacts",
    "test-docs": "Code samples in the docs",
    "cov": "Coverage reports (lcov and Markdown)",
    "build": "Build artifacts and run package checks",
    "docs": "Build API reference for each block",
    "compat": "API and minimum-version compatibility",
}


class BlockError(ValueError):
    """A block.toml file or a block selection is invalid."""


@cache
def load_blocks(blocks_dir: Path = BLOCKS_DIR) -> dict[str, dict[str, Any]]:
    """Read every ``blocks/<name>/block.toml`` and validate it."""
    found: dict[str, dict[str, Any]] = {}
    for path in sorted(blocks_dir.glob("*/block.toml")):
        meta = tomllib.loads(path.read_text(encoding="utf-8"))
        name = meta.get("name")
        if name != path.parent.name:
            msg = f"{path}: name {name!r} must match its folder {path.parent.name!r}"
            raise BlockError(msg)
        if meta.get("kind") not in KINDS:
            msg = f"{path}: kind {meta.get('kind')!r} must be one of {sorted(KINDS)}"
            raise BlockError(msg)
        meta.setdefault("requires", [])
        meta.setdefault("ecosystems", [])
        meta.setdefault("verbs", [])
        meta.setdefault("paths", [])
        meta.setdefault("swap", {})
        meta.setdefault("description", "")
        found[name] = meta
    for name, meta in found.items():
        unknown = [r for r in meta["requires"] if r not in found]
        if unknown:
            msg = f"block {name!r} requires unknown blocks {unknown}"
            raise BlockError(msg)
    return found


def order_blocks(selected: list[str] | tuple[str, ...] | None) -> list[str]:
    """Return the selected blocks plus always-on blocks, in dependency order.

    Ties keep a stable alphabetical order so renders are deterministic.
    """
    meta = load_blocks()
    wanted = set(ALWAYS_ON) | set(selected or ())
    unknown = sorted(wanted - meta.keys())
    if unknown:
        msg = f"unknown blocks: {', '.join(unknown)}"
        raise BlockError(msg)
    ordered: list[str] = []
    visiting: set[str] = set()

    def visit(name: str) -> None:
        if name in ordered:
            return
        if name in visiting:
            msg = f"dependency cycle at block {name!r}"
            raise BlockError(msg)
        visiting.add(name)
        for req in sorted(meta[name]["requires"]):
            visit(req)
        visiting.discard(name)
        ordered.append(name)

    for name in sorted(wanted, key=lambda n: (n not in ALWAYS_ON, n)):
        visit(name)
    return ordered


def block_errors(selected: list[str] | None, size: str = "general") -> str:
    """Return a validator message for an impossible selection, or an empty string."""
    if size not in IMPLEMENTED_SIZES:
        return f"size {size!r} is not available yet; this release supports: " + ", ".join(
            IMPLEMENTED_SIZES
        )
    meta = load_blocks()
    chosen = set(selected or ()) | set(ALWAYS_ON)
    allowed = set(SIZE_CHOICES.get(size, ())) | set(ALWAYS_ON)
    problems = [f"{b} is not offered for the {size} size" for b in sorted(chosen - allowed)]
    for name in sorted(chosen & meta.keys()):
        missing = [r for r in meta[name]["requires"] if r not in chosen]
        if missing:
            problems.append(f"{name} requires {', '.join(missing)}")
    return "; ".join(problems)


def block_folder(name: str, primary: str | None = None) -> str:
    """Resolve a block's folder for the given primary (A3.1)."""
    meta = load_blocks()[name]
    if primary and name == primary:
        return "."
    return str(meta.get("folder", ".")).format(name=name)


def block_info(name: str) -> dict[str, Any]:
    return load_blocks()[name]


def verb_blocks(selected: list[str] | None, verb: str) -> list[str]:
    """Enabled blocks that implement ``verb``, in dependency order."""
    meta = load_blocks()
    return [b for b in order_blocks(selected) if verb in meta[b]["verbs"]]


class BlocksExtension(Extension):
    """Adds block helpers as Jinja globals and filters."""

    def __init__(self, environment: Any) -> None:
        super().__init__(environment)

        @pass_context
        def paths(context: Any, name: str) -> str:
            return block_folder(name, context.get("primary"))

        environment.globals.update(
            block=block_info,
            paths=paths,
            all_blocks=lambda: sorted(load_blocks()),
            block_errors=block_errors,
            root_verbs=ROOT_VERBS,
            size_choices=lambda size: list(SIZE_CHOICES.get(size, ())),
            size_defaults=lambda size: list(SIZE_DEFAULTS.get(size, ())),
        )
        environment.filters.update(enabled_blocks=order_blocks, verb_blocks=verb_blocks)


class BlocksContext(ContextHook):
    """Adds ``enabled_blocks`` and ``block_folders`` to the render context."""

    def hook(self, context: dict[str, Any]) -> None:
        enabled = order_blocks(context.get("blocks") or [])
        context["enabled_blocks"] = enabled
        context["block_folders"] = {b: block_folder(b, context.get("primary")) for b in enabled}
