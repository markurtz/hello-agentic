# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
The generator's own docs macros, on top of the macros every render gets.

Zensical loads this module (``zensical.toml``); it registers the render's
macros from ``macros.py`` (managed by ``mise run self``) and adds the reference
pages only a generator has, built from the sources at build time: the question
reference reads ``copier.yml``, the block catalog reads ``blocks/*/block.toml``
and the verb reference reads the root verb registry. Nothing here writes files.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Annotated, Any

import yaml

__all__ = [
    "ROOT_DIR",
    "block_catalog",
    "define_env",
    "question_reference",
    "verb_reference",
]

ROOT_DIR: Annotated[Path, "The generator repository root."] = (
    Path(__file__).resolve().parents[2]
)


def define_env(env: Any) -> None:
    """
    Register the render's macros and the generator's reference macros.

    :param env: The macros environment; each function becomes a Jinja global.
    """
    _render_macros().define_env(env)
    env.macro(question_reference)
    env.macro(block_catalog)
    env.macro(verb_reference)


def question_reference() -> str:
    """
    Render every copier question as a Markdown table matching ``copier.yml``.

    :returns: Markdown with one row per question: name, type and choices,
        default, shown when, and help. Dynamic choices and Jinja expressions
        are expanded or formatted directly from the generator's extensions.
    """
    blocks = _blocks()
    versions = _versions()
    config = yaml.safe_load((ROOT_DIR / "copier.yml").read_text(encoding="utf-8"))
    rows = [
        "| Question | Type | Default | Shown when | Help |",
        "| :-- | :-- | :-- | :-- | :-- |",
    ]
    for name, spec in config.items():
        if name.startswith("_") or not isinstance(spec, dict):
            continue
        kind = spec.get("type", "str") + (" (multi)" if spec.get("multiselect") else "")
        choices = spec.get("choices")
        if isinstance(choices, dict):
            choices = list(choices.values())
        if isinstance(choices, list) and choices:
            kind += ": " + ", ".join(_code(_choice(item)) for item in choices)
        elif isinstance(choices, str):
            if name == "blocks":
                per_size = "; ".join(
                    f"`{size}`: " + ", ".join(_code(b) for b in items)
                    for size, items in blocks.SIZE_CHOICES.items()
                )
                kind += f"; by `size`: {per_size}"
            elif name == "python_versions":
                kind += ": " + ", ".join(_code(v) for v in versions.PYTHON_VERSIONS)
            elif name == "node_lts":
                kind += ": " + ", ".join(_code(v) for v in versions.NODE_LTS)
        when = spec.get("when", "always")
        when_text = "never (derived)" if when is False else _jinja(when, name=name)
        help_text = " ".join(str(spec.get("help", "")).split()).replace("|", "\\|")
        rows.append(
            f"| `{name}` | {kind} | {_jinja(spec.get('default', ''), name=name)} "
            f"| {when_text} | {help_text} |"
        )
    return "\n".join(rows)


def block_catalog() -> str:
    """
    Render the block catalog from every block.toml.

    :returns: Markdown with one section per block: description, folder,
        requirements, verbs, owning paths, and package ecosystems.
    """
    blocks = _blocks()
    sections: list[str] = []
    for name, info in sorted(blocks.load_blocks().items()):
        verbs = ", ".join(f"`{name}:{verb}`" for verb in info["verbs"]) or "none"
        requires = ", ".join(f"`{item}`" for item in info["requires"]) or "nothing"
        ecosystems = ", ".join(info["ecosystems"]) or "none"
        paths = ", ".join(f"`{p}`" for p in info["paths"]) or "none"
        root_paths = ", ".join(f"`{p}`" for p in info["root"].get("paths", ()))
        if root_paths:
            paths += f" (root: {root_paths})"
        folder = f"`{blocks.block_folder(name)}`"
        if info["root"]:
            folder += " (`.` when single-package)"
        rows = [
            f"## {name}",
            "",
            info["description"],
            "",
            "| Field | Value |",
            "| :-- | :-- |",
            f"| Kind | `{info['kind']}` |",
            f"| Folder | {folder} |",
            f"| Requires | {requires} |",
        ]
        if info["uses"]:
            rows.append(f"| Uses | {', '.join(f'`{u}`' for u in info['uses'])} |")
        if info["internal"]:
            rows.append("| Internal | yes (enabled automatically by dependents) |")
        rows += [
            f"| Verbs | {verbs} |",
            f"| Paths | {paths} |",
            f"| Package ecosystems | {ecosystems} |",
        ]
        sections.append("\n".join(rows))
    return "\n\n".join(sections)


def verb_reference() -> str:
    """
    Render the standard root verbs and the blocks that implement each.

    :returns: Markdown table of verbs, descriptions and owning blocks.
    """
    blocks = _blocks()
    metadata = blocks.load_blocks()
    rows = ["| Verb | Does | Implemented by |", "| :-- | :-- | :-- |"]
    for verb, description in blocks.ROOT_VERBS.items():
        owners = [
            name for name, info in sorted(metadata.items()) if verb in info["verbs"]
        ]
        owner_text = (
            ", ".join(f"`{name}`" for name in owners) or "no block yet (prints a skip)"
        )
        rows.append(f"| `mise run {verb}` | {description} | {owner_text} |")
    return "\n".join(rows)


def _render_macros() -> ModuleType:
    """Load ``macros.py`` beside this file; Zensical loads modules by path."""
    path = Path(__file__).with_name("macros.py")
    spec = importlib.util.spec_from_file_location("macros", path)
    if spec is None or spec.loader is None:
        raise ImportError(path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["macros"] = module
    spec.loader.exec_module(module)
    return module


def _blocks() -> Any:
    """Import the generator's block extension, which lives at the repo root."""
    if str(ROOT_DIR) not in sys.path:
        sys.path.insert(0, str(ROOT_DIR))
    from extensions import blocks  # noqa: PLC0415 - needs the root on sys.path

    return blocks


def _versions() -> Any:
    """Import the generator's versions extension, which lives at the repo root."""
    if str(ROOT_DIR) not in sys.path:
        sys.path.insert(0, str(ROOT_DIR))
    from extensions import versions  # noqa: PLC0415 - needs the root on sys.path

    return versions


def _choice(item: Any) -> Any:
    return item.get("value", item) if isinstance(item, dict) else item


def _jinja(value: Any, *, name: str | None = None) -> str:
    """
    Format a default or condition, resolving dynamic constants and unwrapping Jinja.

    :param value: An answer default or ``when`` condition from copier.yml.
    :param name: Optional question name for structured defaults such as ``maintainers``.
    :returns: A readable Markdown value without raw Jinja delimiters.
    """
    if not (isinstance(value, str) and ("{{" in value or "{%" in value)):
        return _code(value)
    if name == "maintainers":
        result = (
            '`[{"name": author_name, "github": maintainer, '
            '"areas": ["all"], "access": ["admin", "release", "secrets"]}]`'
        )
    elif "PYTHON_VERSIONS" in value:
        result = _code(json.dumps(list(_versions().PYTHON_VERSIONS)))
    elif "NODE_LTS" in value:
        result = _code(json.dumps(list(_versions().NODE_LTS)))
    elif "DEFAULT_AGENT_INTAKE" in value:
        result = _code(json.dumps(list(_blocks().DEFAULT_AGENT_INTAKE)))
    elif "size_defaults" in value:
        result = "`size_defaults(size, primary)` (per size)"
    else:
        stripped = " ".join(value.split())
        if (
            stripped.startswith("{{")
            and stripped.endswith("}}")
            and stripped.count("{{") == 1
        ):
            result = _code(stripped[2:-2].strip())
        else:
            # Mixed literal + Jinja expressions such as `@{{ owner | lower }}`
            result = _code(stripped.replace("{{", "<").replace("}}", ">"))
    return result


def _code(value: Any) -> str:
    """
    Format a value as inline code that is safe inside a Markdown table.

    :param value: Any answer default or condition.
    :returns: The value in backticks, with pipes escaped.
    """
    text = str(value).strip() or "(empty)"
    return "`" + text.replace("|", "\\|").replace("\n", " ") + "`"
