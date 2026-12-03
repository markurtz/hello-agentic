# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
The generator's own docs macros, on top of the macros every render gets.

Zensical loads this module (``zensical.toml``); it registers the render's
macros from ``macros.py`` (managed by ``mise run self``) and adds the reference
pages only a generator has, built from the sources at build time: the block
catalog reads ``blocks/*/block.toml`` and the verb reference reads the root verb
registry. The question, schema and structure pages come from
``schema_macros.py``. Nothing here writes files.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Annotated, Any

__all__ = [
    "ROOT_DIR",
    "block_catalog",
    "define_env",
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
    env.macro(block_catalog)
    env.macro(verb_reference)
    # The schema and structure pages (schema_macros.py, beside this file).
    schema_macros = _sibling("schema_macros")
    for name in schema_macros.__all__:
        macro = getattr(schema_macros, name)
        if callable(macro):
            env.macro(macro)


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


def _sibling(name: str) -> ModuleType:
    """Load another module from this folder by path, as Zensical loads this one."""
    path = Path(__file__).with_name(f"{name}.py")
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _blocks() -> Any:
    """Import the generator's block extension, which lives at the repo root."""
    if str(ROOT_DIR) not in sys.path:
        sys.path.insert(0, str(ROOT_DIR))
    from extensions import blocks  # noqa: PLC0415 - needs the root on sys.path

    return blocks
