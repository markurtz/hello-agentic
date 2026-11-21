# Copyright 2026 markurtz
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""
Macros for the generator's docs site, loaded by Zensical's macros extension.

Reference pages are built from the sources at build time instead of being
committed: the question reference reads ``copier.yml``, the block catalog reads
``blocks/*/block.toml`` and the verb reference reads the root verb registry.
Nothing here writes files, so a docs build never leaves the tree dirty.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Annotated, Any

import yaml

ROOT_DIR: Annotated[Path, "The generator repository root."] = (
    Path(__file__).resolve().parents[2]
)
sys.path.insert(0, str(ROOT_DIR))

from extensions.blocks import ROOT_VERBS, load_blocks  # noqa: E402 - needs the root on sys.path

__all__ = [
    "ROOT_DIR",
    "block_catalog",
    "define_env",
    "question_reference",
    "verb_reference",
]


def define_env(env: Any) -> None:
    """
    Register the docs macros with Zensical.

    :param env: The macros environment; each function becomes a Jinja global.
    """
    env.macro(include_file_or_placeholder)
    env.macro(question_reference)
    env.macro(block_catalog)
    env.macro(verb_reference)


def include_file_or_placeholder(file_path: str, placeholder: str) -> str:
    """
    Include a repo file in a page, or a placeholder when it does not exist yet.

    :param file_path: Path relative to the repository root.
    :param placeholder: Markdown shown when the file is missing.
    :returns: The file's text or the placeholder.
    """
    target = ROOT_DIR / file_path
    return target.read_text(encoding="utf-8") if target.is_file() else placeholder


def question_reference() -> str:
    """
    Render every copier question as Markdown tables grouped like ``copier.yml``.

    :returns: Markdown with one row per question: name, type, default, shown when, help.
    """
    config = yaml.safe_load((ROOT_DIR / "copier.yml").read_text(encoding="utf-8"))
    rows = [
        "| Question | Type | Default | Shown when | Help |",
        "| :-- | :-- | :-- | :-- | :-- |",
    ]
    for name, spec in config.items():
        if name.startswith("_") or not isinstance(spec, dict):
            continue
        kind = spec.get("type", "str") + (" (multi)" if spec.get("multiselect") else "")
        when = spec.get("when", "always")
        when_text = "never (derived)" if when is False else _code(when)
        rows.append(
            f"| `{name}` | {kind} | {_code(spec.get('default', ''))} | {when_text} | "
            f"{spec.get('help', '')} |"
        )
    return "\n".join(rows)


def block_catalog() -> str:
    """
    Render the block catalog from every block.toml.

    :returns: Markdown with one section per block: description, folder,
        requirements and verbs.
    """
    sections: list[str] = []
    for name, info in sorted(load_blocks().items()):
        verbs = ", ".join(f"`{name}:{verb}`" for verb in info["verbs"]) or "none"
        requires = ", ".join(f"`{item}`" for item in info["requires"]) or "nothing"
        ecosystems = ", ".join(info["ecosystems"]) or "none"
        sections.append(
            "\n".join(
                [
                    f"## {name}",
                    "",
                    info["description"],
                    "",
                    "| Field | Value |",
                    "| :-- | :-- |",
                    f"| Kind | `{info['kind']}` |",
                    f"| Folder | `{info.get('folder', '.')}` |",
                    f"| Requires | {requires} |",
                    f"| Verbs | {verbs} |",
                    f"| Dependabot ecosystems | {ecosystems} |",
                ]
            )
        )
    return "\n\n".join(sections)


def verb_reference() -> str:
    """
    Render the standard root verbs and the blocks that implement each.

    :returns: Markdown table of verbs, descriptions and owning blocks.
    """
    metadata = load_blocks()
    rows = ["| Verb | Does | Implemented by |", "| :-- | :-- | :-- |"]
    for verb, description in ROOT_VERBS.items():
        owners = [
            name for name, info in sorted(metadata.items()) if verb in info["verbs"]
        ]
        owner_text = (
            ", ".join(f"`{name}`" for name in owners) or "no block yet (prints a skip)"
        )
        rows.append(f"| `mise run {verb}` | {description} | {owner_text} |")
    return "\n".join(rows)


def _code(value: Any) -> str:
    """
    Format a value as inline code that is safe inside a Markdown table.

    :param value: Any answer default or condition.
    :returns: The value in backticks, with pipes escaped.
    """
    text = str(value).strip() or "(empty)"
    return "`" + text.replace("|", "\\|").replace("\n", " ") + "`"
