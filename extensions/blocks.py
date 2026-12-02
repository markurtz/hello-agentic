# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
Block metadata for templates: enabled blocks, folders and verb owners.

Every block declares itself once in ``blocks/<block>/block.toml``. This module
reads those files, validates them, orders blocks by their ``requires`` edges and
resolves each block's folder for the repo's size and layout. Templates reach it through
two extensions:

- :class:`BlocksExtension` adds globals and filters (``block()``,
  ``enabled_blocks``, ``verb_blocks``, ``block_errors()`` and more), usable in
  ``copier.yml`` questions, validators, file names and file contents.
- :class:`BlocksContext` adds ``enabled_blocks`` and ``block_folders`` to every
  file's render context.

Example:
    .. code-block:: jinja

        {% raw %}{% for name in enabled_blocks %}
        {% include 'blocks/' ~ name ~ '/mise.toml.jinja' ignore missing %}
        {% endfor %}{% endraw %}
"""

from __future__ import annotations

import posixpath
import tomllib
from collections.abc import Mapping
from functools import cache
from pathlib import Path
from typing import Annotated, Any

from copier_template_extensions import ContextHook
from jinja2.ext import Extension

__all__ = [
    "AGENT_WORKFLOWS",
    "ALLOWED_KEYS",
    "ALWAYS_ON",
    "BLOCKS_DIR",
    "CI_AGENT_CHANNELS",
    "CI_AGENT_PROVIDERS",
    "DEFAULT_AGENT_INTAKE",
    "IMPLEMENTED_PRIMARIES",
    "IMPLEMENTED_SIZES",
    "KINDS",
    "LIST_STR_FIELDS",
    "ROOT_KEYS",
    "ROOT_VERBS",
    "SIZE_CHOICES",
    "SIZE_DEFAULTS",
    "SIZE_REQUIRED",
    "SWAP_KEYS",
    "BlockError",
    "BlocksContext",
    "BlocksExtension",
    "block_errors",
    "block_folder",
    "block_info",
    "editor_config",
    "example_surfaces",
    "has_agent_workflows",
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
] = ("general", "python", "rust", "web", "polyglot")
IMPLEMENTED_PRIMARIES: Annotated[
    tuple[str, ...],
    "Single-package primary languages, and primary choices for polyglot.",
] = ("python", "rust", "web")
SIZE_CHOICES: Annotated[
    dict[str, tuple[str, ...]],
    "Blocks each size offers in the blocks question, implemented ones only.",
] = {
    "general": ("docs", "oci"),
    "python": ("docs", "python", "oci", "notebooks"),
    "rust": ("docs", "rust", "oci"),
    "web": ("docs", "web", "oci"),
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
    (
        "Blocks a single-package size cannot drop"
        " (polyglot enforces primary in block_errors)."
    ),
] = {
    "python": ("python",),
    "rust": ("rust",),
    "web": ("web",),
    "polyglot": (),
}
SIZE_DEFAULTS: Annotated[
    dict[str, tuple[str, ...]],
    "Blocks each size turns on by default.",
] = {
    "general": ("docs",),
    "python": ("docs", "python", "oci"),
    "rust": ("docs", "rust", "oci"),
    "web": ("docs", "web", "oci"),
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
    "Default fallback for CI agent workflow enablement before context answers resolve.",
] = True
CI_AGENT_PROVIDERS: Annotated[
    tuple[str, ...],
    "Providers able to execute CI agent workflows.",
] = ("claude", "codex", "copilot")
CI_AGENT_CHANNELS: Annotated[
    tuple[str, ...],
    "Intake channels that render a CI agent workflow.",
] = (
    "mention",
    "label",
    "ci_failure",
    "changelog",
    "bot_prs",
    "docs_sync",
    "triage",
    "health_report",
)
DEFAULT_AGENT_INTAKE: Annotated[
    tuple[str, ...],
    "Work intake channels enabled by default in copier.yml.",
] = ("local", "form", "label", "ci_failure", "changelog", "docs_sync")
ROOT_VERBS: Annotated[
    dict[str, str],
    "Standard verbs that fan out from the root to every enabled block.",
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
LIST_STR_FIELDS: Annotated[
    tuple[str, ...],
    "Block manifest fields that must be lists of strings.",
] = (
    "requires",
    "uses",
    "ecosystems",
    "verbs",
    "paths",
    "ignore",
    "system",
    "hosts",
    "watch",
)
SWAP_KEYS: Annotated[
    frozenset[str],
    "Required keys of each [[swap]] table in block.toml.",
] = frozenset({"default", "fallback", "env", "task"})
ROOT_KEYS: Annotated[
    frozenset[str],
    "Allowed keys inside [root] in block.toml.",
] = frozenset({"paths", "ignore"})
ALLOWED_KEYS: Annotated[
    frozenset[str],
    "Every recognized top-level key in block.toml.",
] = frozenset(
    {
        "name",
        "description",
        "kind",
        "folder",
        "owners",
        "internal",
        "swap",
        "secrets",
        "editor",
        "root",
        *LIST_STR_FIELDS,
    }
)


class BlockError(ValueError):
    """A block.toml file or a block selection is invalid."""


class BlocksExtension(Extension):
    """
    Add the block helpers as Jinja globals and filters.

    Globals: ``block(name)``, ``all_blocks()``,
    ``block_errors(selected, size, primary)``, ``size_error(size)``,
    ``primary_error(primary)``, ``editor_config(selected)``,
    ``size_choices(size, primary)``, ``size_defaults(size, primary)``,
    ``root_verbs``, ``CI_AGENT_CHANNELS``, ``CI_AGENT_PROVIDERS``,
    ``DEFAULT_AGENT_INTAKE``, ``has_agent_workflows`` and
    ``agent_workflows`` (whether CI agent workflows ship).
    Filters: ``enabled_blocks``, ``relpath(start)`` (a path relative to a block
    folder, such as the docs folder from ``apps/web``) and ``verb_blocks(verb)``.
    """

    def __init__(self, environment: Any) -> None:
        super().__init__(environment)
        environment.globals.update(
            CI_AGENT_CHANNELS=list(CI_AGENT_CHANNELS),
            CI_AGENT_PROVIDERS=list(CI_AGENT_PROVIDERS),
            DEFAULT_AGENT_INTAKE=list(DEFAULT_AGENT_INTAKE),
            agent_workflows=AGENT_WORKFLOWS,
            all_blocks=lambda: sorted(load_blocks()),
            block=block_info,
            block_errors=block_errors,
            editor_config=editor_config,
            has_agent_workflows=has_agent_workflows,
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
        Resolve the enabled blocks, folders and CI agent state from the answers.

        Runs only during rendering (or when ``_copier_phase`` is omitted in
        direct unit calls), skipping ``prompt``, ``tasks``, and ``migrate``.

        :param context: The copier render context, updated in place.
        """
        if context.get("_copier_phase") not in (None, "render"):
            return
        enabled = order_blocks(context.get("blocks") or [])
        size = str(context.get("size", "general"))
        primary = (
            str(context.get("primary") or ("python" if size == "polyglot" else ""))
            or None
        )
        context["enabled_blocks"] = enabled
        context["block_folders"] = {
            name: block_folder(name, size, primary) for name in enabled
        }
        context["agent_workflows"] = has_agent_workflows(
            context.get("providers"),
            context.get("agent_intake"),
            context.get("agent_review"),
        )
        # The core crate sits at the root whenever rust is primary (size == rust
        # or polyglot with primary == rust), taking the plain slug; elsewhere
        # it is <slug>-core in crates/core.
        rooted = context["block_folders"].get("rust") == "."
        slug = str(context.get("slug", ""))
        package = str(context.get("package_name") or slug.replace("-", "_"))
        context["core_crate"] = slug if rooted else f"{slug}-core"
        context["core_lib"] = package if rooted else f"{package}_core"
        context["cli_crate"] = f"{slug}-cli" if rooted else slug
        context["wasm_lib"] = f"{slug.replace('-', '_')}_wasm"
        context["example_surfaces"] = example_surfaces(enabled)


def has_agent_workflows(
    providers: list[str] | tuple[str, ...] | None,
    agent_intake: list[str] | tuple[str, ...] | None,
    agent_review: str | None = None,
) -> bool:
    """
    Determine whether CI agent workflows (gh-aw) should be rendered.

    Requires at least one CI-capable provider and either PR review or at least
    one CI intake channel.

    :param providers: Selected agent providers.
    :param agent_intake: Selected work intake channels.
    :param agent_review: Selected PR review mode.
    :returns: True when at least one CI agent workflow will be active.
    """
    chosen_providers = set(CI_AGENT_PROVIDERS if providers is None else providers)
    if not (chosen_providers & set(CI_AGENT_PROVIDERS)):
        return False
    chosen_intake = set(DEFAULT_AGENT_INTAKE if agent_intake is None else agent_intake)
    review = "never" if agent_review is None else str(agent_review)
    return review != "never" or bool(chosen_intake & set(CI_AGENT_CHANNELS))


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


def size_choices(size: str, primary: str | None = None) -> list[str]:  # noqa: ARG001
    """
    Return the blocks the blocks question offers for a size.

    :param size: The ``size`` answer.
    :param primary: Unused (kept for template question compatibility).
    :returns: Block names, in the question's order.
    """
    return list(SIZE_CHOICES.get(size, ()))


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
    problems = [
        f"{name} is not offered for the {size} size"
        for name in sorted(chosen - allowed)
    ]
    if size == "polyglot" and primary and primary not in chosen:
        problems.append(f"the {primary} primary needs the {primary} block")
    problems += [
        f"the {size} size needs the {name} block"
        for name in SIZE_REQUIRED.get(size, ())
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


def editor_config(
    selected: list[str] | None, block_folders: Mapping[str, str] | None = None
) -> dict[str, Any]:
    """
    Merge the ``[editor]`` tables of the enabled blocks.

    Extensions keep their first-seen order without duplicates. Settings merge
    one level deep, so two blocks can both add keys to ``"[python]"`` or
    ``"files.exclude"``; for any other key, a later block wins.

    :param selected: Block names from the ``blocks`` answer.
    :param block_folders: Resolved folder map; adjusts workspace test roots.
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
    py_dir = (block_folders or {}).get("python")
    if py_dir and py_dir != ".":
        settings["python.testing.pytestArgs"] = [f"{py_dir}/tests"]
    return {"extensions": extensions, "settings": settings}


def block_folder(name: str, size: str | None = None, primary: str | None = None) -> str:
    """
    Resolve a block's folder for the repo's size and primary.

    Single-package sizes (``python``, ``rust``, ``web``) and ``polyglot`` place
    their primary package at the root (``"."``). Non-primary packages live under
    each block's declared workspace subfolder.

    :param name: Block name.
    :param size: The ``size`` answer.
    :param primary: The ``primary`` answer; only the polyglot size asks it.
    :returns: A folder path relative to the repo root (``"."`` for the root).
    """
    effective_primary = (
        primary
        if size == "polyglot"
        else (size if size in IMPLEMENTED_PRIMARIES else None)
    )
    if effective_primary and name == effective_primary:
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


def _validate_str_list(path: Path, key: str, value: Any) -> None:
    """Validate that a manifest field is a list of strings."""
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise BlockError(f"{path}: {key} must be a list of strings")


def _validate_swap(path: Path, swap: Any) -> None:
    """Validate [[swap]] entries in block.toml."""
    if not isinstance(swap, list):
        raise BlockError(f"{path}: swap must be a list of [[swap]] tables")
    for entry in swap:
        if not isinstance(entry, dict) or set(entry) != SWAP_KEYS:
            raise BlockError(
                f"{path}: each [[swap]] entry must have keys {sorted(SWAP_KEYS)}"
            )
        if any(not isinstance(val, str) or not val for val in entry.values()):
            raise BlockError(f"{path}: [[swap]] values must be non-empty strings")


def _validate_root(path: Path, root: Any) -> None:
    """Validate the optional [root] overrides table in block.toml."""
    if not isinstance(root, dict):
        raise BlockError(f"{path}: root must be a table")
    unknown = set(root) - ROOT_KEYS
    if unknown:
        raise BlockError(f"{path}: unknown [root] keys {sorted(unknown)}")
    for key, value in root.items():
        _validate_str_list(path, f"root.{key}", value)


def _validate_block(path: Path, metadata: dict[str, Any]) -> str:
    """Validate and normalize one parsed block.toml manifest."""
    unknown = set(metadata) - ALLOWED_KEYS
    if unknown:
        raise BlockError(f"{path}: unknown keys {sorted(unknown)}")
    name = metadata.get("name")
    if not isinstance(name, str) or name != path.parent.name:
        raise BlockError(
            f"{path}: name {name!r} must match its folder {path.parent.name!r}"
        )
    if metadata.get("kind") not in KINDS:
        raise BlockError(
            f"{path}: kind {metadata.get('kind')!r} must be one of {sorted(KINDS)}"
        )
    for field in LIST_STR_FIELDS:
        metadata.setdefault(field, [])
        _validate_str_list(path, field, metadata[field])
    metadata.setdefault("swap", [])
    _validate_swap(path, metadata["swap"])
    metadata.setdefault("secrets", [])
    if not isinstance(metadata["secrets"], list) or not all(
        isinstance(item, dict) for item in metadata["secrets"]
    ):
        raise BlockError(f"{path}: secrets must be a list of tables")
    metadata.setdefault("editor", {})
    if not isinstance(metadata["editor"], dict):
        raise BlockError(f"{path}: editor must be a table")
    metadata.setdefault("description", "")
    metadata.setdefault("folder", ".")
    metadata.setdefault("owners", "@{owner}")
    for key in ("description", "folder", "owners"):
        if not isinstance(metadata[key], str):
            raise BlockError(f"{path}: {key} must be a string")
    metadata.setdefault("internal", False)
    if not isinstance(metadata["internal"], bool):
        raise BlockError(f"{path}: internal must be a boolean")
    # paths and ignore for when the block is the primary, at the root.
    metadata.setdefault("root", {})
    _validate_root(path, metadata["root"])
    return name


@cache
def load_blocks(blocks_dir: Path = BLOCKS_DIR) -> dict[str, dict[str, Any]]:
    """
    Read and validate every ``blocks/<name>/block.toml``.

    Results are cached per folder; the files never change during a render.

    :param blocks_dir: Folder holding the block folders.
    :returns: Metadata per block name, with list fields defaulted to empty.
    :raises BlockError: If a manifest has invalid fields, a name does not match
        its folder, a kind is unknown, or a dependency does not exist.
    """
    found: dict[str, dict[str, Any]] = {}
    for path in sorted(blocks_dir.glob("*/block.toml")):
        metadata = tomllib.loads(path.read_text(encoding="utf-8"))
        name = _validate_block(path, metadata)
        found[name] = metadata
    for name, metadata in found.items():
        unknown = [req for req in metadata["requires"] if req not in found]
        if unknown:
            raise BlockError(f"block {name!r} requires unknown blocks {unknown}")
        unknown = [used for used in metadata["uses"] if used not in found]
        if unknown:
            raise BlockError(f"block {name!r} uses unknown blocks {unknown}")
    return found
