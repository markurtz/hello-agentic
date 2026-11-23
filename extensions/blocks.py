# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""
Block metadata for templates: enabled blocks, folders and verb owners (A4.3).

Every block declares itself once in ``blocks/<block>/block.toml``. This module
reads those files, validates them, orders blocks by their ``requires`` edges and
resolves each block's folder for the repo's primary. Templates reach it through
two extensions:

- :class:`BlocksExtension` adds globals and filters (``block()``, ``paths()``,
  ``enabled_blocks``, ``verb_blocks``, ``block_errors()`` and more), usable in
  ``copier.yml`` questions, validators, file names and file contents.
- :class:`BlocksContext` adds ``enabled_blocks`` and ``block_folders`` to every
  file's render context.

Example:
    .. code-block:: jinja

        {% for name in enabled_blocks %}
        {% include 'blocks/' ~ name ~ '/mise.toml.jinja' ignore missing %}
        {% endfor %}
"""

from __future__ import annotations

import posixpath
import tomllib
from functools import cache
from pathlib import Path
from typing import Annotated, Any

from copier_template_extensions import ContextHook
from jinja2 import pass_context
from jinja2.ext import Extension
from jinja2.runtime import Context

__all__ = [
    "AGENT_WORKFLOWS",
    "ALWAYS_ON",
    "BLOCKS_DIR",
    "IMPLEMENTED_PRIMARIES",
    "IMPLEMENTED_SIZES",
    "KINDS",
    "PRIMARY_BLOCKS",
    "ROOT_VERBS",
    "SIZE_CHOICES",
    "SIZE_DEFAULTS",
    "SIZE_REQUIRED",
    "BlockError",
    "BlocksContext",
    "BlocksExtension",
    "block_errors",
    "block_folder",
    "block_info",
    "editor_config",
    "example_surfaces",
    "load_blocks",
    "order_blocks",
    "primary_error",
    "size_choices",
    "size_defaults",
    "size_error",
    "verb_blocks",
]

BLOCKS_DIR: Annotated[
    Path,
    "Folder holding one subfolder per block, each with a block.toml file.",
] = Path(__file__).resolve().parent.parent / "blocks"
ALWAYS_ON: Annotated[
    tuple[str, ...],
    "Blocks every render turns on, whatever the answers say.",
] = ("core",)
KINDS: Annotated[
    frozenset[str],
    "Allowed values of a block's kind field.",
] = frozenset({"app", "core", "crate", "lib", "root", "site"})
IMPLEMENTED_SIZES: Annotated[
    tuple[str, ...],
    "Sizes this release can render.",
] = ("general", "python", "polyglot")
IMPLEMENTED_PRIMARIES: Annotated[
    tuple[str, ...],
    "Blocks a polyglot repo can put at its root (A3.3, A3.4).",
] = ("python", "rust", "web")
PRIMARY_BLOCKS: Annotated[
    dict[str, tuple[str, ...]],
    "Blocks each non-Python primary offers. The Python package, and the blocks "
    "built on it, need the Python root in this release.",
] = {
    "rust": ("docs", "rust", "cli", "wasm", "web", "desktop"),
    "web": ("docs", "web", "rust", "cli", "wasm", "desktop"),
}
SIZE_CHOICES: Annotated[
    dict[str, tuple[str, ...]],
    "Blocks each size offers in the blocks question (A3.10), implemented ones only.",
] = {
    "general": ("docs", "oci"),
    "python": ("docs", "python", "oci", "notebooks"),
    "polyglot": (
        "docs",
        "python",
        "oci",
        "rust",
        "cli",
        "python-ext",
        "wasm",
        "web",
        "api",
        "db",
        "contract",
        "notebooks",
        "desktop",
    ),
}
SIZE_REQUIRED: Annotated[
    dict[str, tuple[str, ...]],
    "Blocks a size cannot drop (A3.10): the python size is defined by its "
    "package, and a Python-first polyglot repo by its root package (a Rust-first "
    "or web-first one needs its primary block instead).",
] = {
    "python": ("python",),
    "polyglot": ("python",),
}
SIZE_DEFAULTS: Annotated[
    dict[str, tuple[str, ...]],
    "Blocks each size turns on by default (A3.10).",
] = {
    "general": ("docs",),
    "python": ("docs", "python", "oci"),
    "polyglot": (
        "docs",
        "python",
        "oci",
        "rust",
        "cli",
        "python-ext",
        "wasm",
        "web",
        "api",
        "db",
        "contract",
        "notebooks",
        "desktop",
    ),
}
AGENT_WORKFLOWS: Annotated[
    bool,
    "Whether renders ship the CI agent workflows (agent-<job>.md and their .lock.yml).",
] = True
ROOT_VERBS: Annotated[
    dict[str, str],
    "Standard verbs that fan out from the root to every enabled block (A1.2).",
] = {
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


class BlocksExtension(Extension):
    """
    Add the block helpers as Jinja globals and filters.

    Globals: ``block(name)``, ``paths(name)``, ``all_blocks()``,
    ``block_errors(selected, size, primary)``, ``size_error(size)``,
    ``primary_error(primary)``, ``editor_config(selected)``,
    ``size_choices(size, primary)``, ``size_defaults(size, primary)``,
    ``root_verbs`` and
    ``agent_workflows`` (whether CI agent workflows ship).
    Filters: ``enabled_blocks``, ``relpath(start)`` (a path relative to a block
    folder, such as the docs folder from ``apps/web``) and ``verb_blocks(verb)``.
    """

    def __init__(self, environment: Any) -> None:
        super().__init__(environment)

        @pass_context
        def paths(context: Context, name: str) -> str:
            return block_folder(name, context.get("primary"))

        environment.globals.update(
            agent_workflows=AGENT_WORKFLOWS,
            all_blocks=lambda: sorted(load_blocks()),
            block=block_info,
            block_errors=block_errors,
            editor_config=editor_config,
            paths=paths,
            root_verbs=ROOT_VERBS,
            size_choices=size_choices,
            size_error=size_error,
            primary_error=primary_error,
            size_defaults=size_defaults,
        )
        environment.filters.update(
            enabled_blocks=order_blocks,
            relpath=lambda target, start=".": posixpath.relpath(target, start),
            verb_blocks=verb_blocks,
        )


class BlocksContext(ContextHook):
    """Add ``enabled_blocks`` and ``block_folders`` to every file's render context."""

    def hook(self, context: dict[str, Any]) -> None:
        """
        Resolve the enabled blocks and their folders from the answers.

        :param context: The copier render context, updated in place.
        """
        enabled = order_blocks(context.get("blocks") or [])
        context["enabled_blocks"] = enabled
        context["block_folders"] = {
            name: block_folder(name, context.get("primary")) for name in enabled
        }
        # The core crate is the root package of a Rust-first repo and takes the
        # plain name there; elsewhere it is <slug>-core, wrapped by the other surfaces.
        rooted = context.get("primary") == "rust"
        slug = str(context.get("slug", ""))
        package = str(context.get("package_name", ""))
        context["core_crate"] = slug if rooted else f"{slug}-core"
        context["core_lib"] = package if rooted else f"{package}_core"
        context["cli_crate"] = f"{slug}-cli" if rooted else slug
        context["example_surfaces"] = example_surfaces(enabled)


def example_surfaces(enabled: list[str]) -> dict[str, list[str]]:
    """
    List the demo examples the enabled blocks bring, with the surfaces of each.

    A topic with no surfaces does not render. The manifest, the topic files,
    Cargo.toml and pnpm-workspace.yaml all read this one table.

    :param enabled: The enabled blocks.
    :returns: Topic to surfaces, in manifest order.
    """
    on = set(enabled)
    py, rs, ts = "python" in on, "rust" in on, "wasm" in on
    web = ts and "web" in on
    return {
        "text-stats": [
            s
            for s, use in (("python", py), ("rust", rs), ("ts", ts), ("web", web))
            if use
        ],
        "top-words": [s for s, use in (("python", py), ("rust", rs)) if use],
        "compare-texts": ["python"] if py else [],
        "cli-stats": ["cli"] if py or "cli" in on else [],
        "url-stats": ["python"] if py else [],
        "served-text": ["python"] if py and "oci" in on else [],
        "explore-stats": ["notebook"] if py and "notebooks" in on else [],
    }


def order_blocks(selected: list[str] | tuple[str, ...] | None) -> list[str]:
    """
    Return the selected blocks plus the always-on blocks, in dependency order.

    Required blocks come before the blocks that need them; ties keep a stable
    order (always-on first, then alphabetical) so renders are deterministic.

    :param selected: Block names from the ``blocks`` answer.
    :returns: Every enabled block name, dependencies first.
    :raises BlockError: If a name is unknown or the requires edges form a cycle.
    """
    metadata = load_blocks()
    wanted = set(ALWAYS_ON) | set(selected or ())
    unknown = sorted(wanted - metadata.keys())
    if unknown:
        raise BlockError(f"unknown blocks: {', '.join(unknown)}")

    ordered: list[str] = []
    visiting: set[str] = set()

    def visit(name: str) -> None:
        if name in ordered:
            return
        if name in visiting:
            raise BlockError(f"dependency cycle at block {name!r}")
        visiting.add(name)
        for requirement in sorted(metadata[name]["requires"]):
            visit(requirement)
        visiting.discard(name)
        ordered.append(name)

    for name in sorted(wanted, key=lambda item: (item not in ALWAYS_ON, item)):
        visit(name)
    return ordered


def size_error(size: str) -> str:
    """
    Validate the ``size`` answer, as a copier validator message.

    :param size: The ``size`` answer.
    :returns: An empty string for an implemented size, otherwise why it is refused.
    """
    if size in IMPLEMENTED_SIZES:
        return ""
    return f"size {size!r} is not available yet; this release supports: " + ", ".join(
        IMPLEMENTED_SIZES
    )


def primary_error(primary: str) -> str:
    """
    Validate the ``primary`` answer, as a copier validator message.

    :param primary: The ``primary`` answer.
    :returns: An empty string for an implemented primary, otherwise why it is refused.
    """
    if primary in IMPLEMENTED_PRIMARIES:
        return ""
    return (
        f"a {primary}-first root is not available yet; this release supports: "
        + ", ".join(IMPLEMENTED_PRIMARIES)
    )


def size_choices(size: str, primary: str | None = None) -> list[str]:
    """
    Return the blocks the blocks question offers for a size and primary.

    :param size: The ``size`` answer.
    :param primary: The ``primary`` answer; only the polyglot size asks it.
    :returns: Block names, in the question's order.
    """
    choices = list(SIZE_CHOICES.get(size, ()))
    if size == "polyglot" and primary in PRIMARY_BLOCKS:
        return [name for name in choices if name in PRIMARY_BLOCKS[primary]]
    return choices


def size_defaults(size: str, primary: str | None = None) -> list[str]:
    """
    Return the blocks turned on by default for a size and primary.

    :param size: The ``size`` answer.
    :param primary: The ``primary`` answer; only the polyglot size asks it.
    :returns: Block names, a subset of :func:`size_choices`.
    """
    offered = size_choices(size, primary)
    return [name for name in SIZE_DEFAULTS.get(size, ()) if name in offered]


def block_errors(
    selected: list[str] | None, size: str = "general", primary: str | None = None
) -> str:
    """
    Validate a block selection for a size and primary, as a copier validator message.

    :param selected: Block names from the ``blocks`` answer.
    :param size: The ``size`` answer.
    :param primary: The ``primary`` answer; only the polyglot size asks it.
    :returns: An empty string when the selection is legal, otherwise every
        problem joined with ``"; "``.
    """
    if size_error(size):
        return size_error(size)
    metadata = load_blocks()
    chosen = set(selected or ()) | set(ALWAYS_ON)
    allowed = set(size_choices(size, primary)) | set(ALWAYS_ON)
    rooted = size == "polyglot" and primary in PRIMARY_BLOCKS
    problems = [
        f"{name} needs the python primary in this release"
        if rooted and name in SIZE_CHOICES.get(size, ())
        else f"{name} is not offered for the {size} size"
        for name in sorted(chosen - allowed)
    ]
    if size == "polyglot" and primary and primary not in chosen:
        problems.append(f"the {primary} primary needs the {primary} block")
    # A Rust-first or web-first repo needs its primary block instead (checked above).
    problems += [
        f"the {size} size needs the {name} block"
        for name in ([] if rooted else SIZE_REQUIRED.get(size, ()))
        if name not in chosen
    ]
    for name in sorted(chosen & metadata.keys()):
        # Internal blocks (such as node) come on with the blocks that need them.
        missing = [
            req
            for req in metadata[name]["requires"]
            if req not in chosen and not metadata[req]["internal"]
        ]
        if missing:
            problems.append(f"{name} requires {', '.join(missing)}")
    return "; ".join(problems)


def verb_blocks(selected: list[str] | None, verb: str) -> list[str]:
    """
    Return the enabled blocks that implement a verb, in dependency order.

    :param selected: Block names from the ``blocks`` answer.
    :param verb: A verb name such as ``lint``.
    :returns: Block names whose block.toml lists the verb.
    """
    metadata = load_blocks()
    return [name for name in order_blocks(selected) if verb in metadata[name]["verbs"]]


def editor_config(selected: list[str] | None) -> dict[str, Any]:
    """
    Merge the ``[editor]`` tables of the enabled blocks (A1.13).

    Extensions keep their first-seen order without duplicates. Settings merge
    one level deep, so two blocks can both add keys to ``"[python]"`` or
    ``"files.exclude"``; for any other key, a later block wins.

    :param selected: Block names from the ``blocks`` answer.
    :returns: ``{"extensions": [...], "settings": {...}}`` for
        ``.vscode/`` and the devcontainer.
    """
    extensions: list[str] = []
    settings: dict[str, Any] = {}
    for name in order_blocks(selected):
        editor = load_blocks()[name]["editor"]
        for extension in editor.get("extensions", []):
            if extension not in extensions:
                extensions.append(extension)
        for key, value in editor.get("settings", {}).items():
            if isinstance(value, dict) and isinstance(settings.get(key), dict):
                settings[key] = {**settings[key], **value}
            else:
                settings[key] = value
    return {"extensions": extensions, "settings": settings}


def block_folder(name: str, primary: str | None = None) -> str:
    """
    Resolve a block's folder for the repo's primary (A3.1).

    :param name: Block name.
    :param primary: The ``primary`` answer; the primary block sits at the root.
    :returns: A folder path relative to the repo root (``"."`` for the root).
    """
    if primary and name == primary:
        return "."
    return str(load_blocks()[name].get("folder", ".")).format(name=name)


def block_info(name: str) -> dict[str, Any]:
    """
    Return one block's metadata.

    :param name: Block name.
    :returns: The parsed block.toml with defaults filled in.
    :raises KeyError: If the block does not exist.
    """
    return load_blocks()[name]


@cache
def load_blocks(blocks_dir: Path = BLOCKS_DIR) -> dict[str, dict[str, Any]]:
    """
    Read and validate every ``blocks/<name>/block.toml``.

    Results are cached per folder; the files never change during a render.

    :param blocks_dir: Folder holding the block folders.
    :returns: Metadata per block name, with list fields defaulted to empty.
    :raises BlockError: If a name does not match its folder, a kind is unknown
        or a block requires a block that does not exist.
    """
    found: dict[str, dict[str, Any]] = {}
    for path in sorted(blocks_dir.glob("*/block.toml")):
        metadata = tomllib.loads(path.read_text(encoding="utf-8"))
        name = metadata.get("name")
        if name != path.parent.name:
            raise BlockError(
                f"{path}: name {name!r} must match its folder {path.parent.name!r}"
            )
        if metadata.get("kind") not in KINDS:
            raise BlockError(
                f"{path}: kind {metadata.get('kind')!r} must be one of {sorted(KINDS)}"
            )
        for field in (
            "requires",
            "uses",
            "ecosystems",
            "verbs",
            "paths",
            "ignore",
            "secrets",
            "system",
            "hosts",
            "watch",
        ):
            metadata.setdefault(field, [])
        metadata.setdefault("swap", {})
        metadata.setdefault("editor", {})
        metadata.setdefault("description", "")
        metadata.setdefault("internal", False)
        # paths and ignore for when the block is the primary, at the root.
        metadata.setdefault("root", {})
        found[name] = metadata
    for name, metadata in found.items():
        unknown = [req for req in metadata["requires"] if req not in found]
        if unknown:
            raise BlockError(f"block {name!r} requires unknown blocks {unknown}")
        unknown = [used for used in metadata["uses"] if used not in found]
        if unknown:
            raise BlockError(f"block {name!r} uses unknown blocks {unknown}")
    return found
