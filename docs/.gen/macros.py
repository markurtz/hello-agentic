# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""
Macros for the generator's docs site, loaded by Zensical's macros extension.

Reference pages are built from the sources at build time instead of being
committed: the question reference reads ``copier.yml``, the block catalog reads
``blocks/*/block.toml`` and the verb reference reads the root verb registry.
Nothing here writes files, so a docs build never leaves the tree dirty.
"""

from __future__ import annotations

import re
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
    "REPO_BLOB",
    "ROOT_DIR",
    "SITE_PAGES",
    "block_catalog",
    "define_env",
    "include_root",
    "question_reference",
    "verb_reference",
]

REPO_BLOB: Annotated[str, "Base URL for files on the default branch."] = (
    "https://github.com/markurtz/template/blob/main"
)
SITE_PAGES: Annotated[
    dict[str, str],
    "Root files that have a page on the site, mapped to that page (relative to docs/).",
] = {
    "AGENTS.md": "community/agents.md",
    "CODE_OF_CONDUCT.md": "community/code-of-conduct.md",
    "CONTRIBUTING.md": "community/contributing.md",
    "DEVELOPING.md": "community/developing.md",
    "SECURITY.md": "community/security.md",
    "SUPPORT.md": "community/support.md",
}
# The same patterns as the rendered docs block's macros.py.
LINK_PATTERN: Annotated[
    re.Pattern[str],
    "A Markdown link or image target that is a relative path.",
] = re.compile(r"(\]\()(?!https?://|mailto:|#|/)([^)\s#]+)(#[^)\s]*)?(\))")
COMMENT_PATTERN: Annotated[
    re.Pattern[str],
    "The SPDX header comment at the top of a Markdown file.",
] = re.compile(r"\A\s*<!--.*?-->\s*", re.DOTALL)
FENCE_PATTERN: Annotated[
    re.Pattern[str],
    "A fenced code block, whose text include_root leaves alone.",
] = re.compile(r"^(`{3,}|~{3,}).*?^\1[ \t]*$", re.DOTALL | re.MULTILINE)


def define_env(env: Any) -> None:
    """
    Register the docs macros with Zensical.

    :param env: The macros environment; each function becomes a Jinja global.
    """
    env.macro(include_root)
    env.macro(question_reference)
    env.macro(block_catalog)
    env.macro(verb_reference)


def include_root(file_path: str, page: str = "community/index.md") -> str:
    """
    Include a root file in a page, with its links rewritten for the site.

    Links to root files that have a site page point at that page; other
    relative links point at the file on GitHub. Links inside fenced code stay
    as written, and the file's SPDX header comment is dropped.

    :param file_path: Path relative to the repository root.
    :param page: The including page, relative to docs/, used to build links.
    :returns: The file's Markdown, ready to embed.
    """
    text = COMMENT_PATTERN.sub("", (ROOT_DIR / file_path).read_text(encoding="utf-8"))
    depth = page.count("/")

    def rewrite(match: re.Match[str]) -> str:
        opening, target, anchor, closing = match.groups()
        anchor = anchor or ""
        if target in SITE_PAGES:
            return f"{opening}{'../' * depth}{SITE_PAGES[target]}{anchor}{closing}"
        return f"{opening}{REPO_BLOB}/{target}{anchor}{closing}"

    parts: list[str] = []
    end = 0
    for fence in FENCE_PATTERN.finditer(text):
        parts += [LINK_PATTERN.sub(rewrite, text[end : fence.start()]), fence.group()]
        end = fence.end()
    parts.append(LINK_PATTERN.sub(rewrite, text[end:]))
    return "".join(parts)


def question_reference() -> str:
    """
    Render every copier question as Markdown tables grouped like ``copier.yml``.

    :returns: Markdown with one row per question: name, type and choices,
        default, shown when, help. Defaults and conditions written in Jinja
        read as "computed", since they depend on other answers.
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
        choices = spec.get("choices")
        if isinstance(choices, dict):
            choices = list(choices.values())
        if isinstance(choices, list) and choices:
            kind += ": " + ", ".join(_code(_choice(item)) for item in choices)
        when = spec.get("when", "always")
        when_text = "never (derived)" if when is False else _jinja(when)
        help_text = " ".join(str(spec.get("help", "")).split()).replace("|", "\\|")
        rows.append(
            f"| `{name}` | {kind} | {_jinja(spec.get('default', ''))} | {when_text} | "
            f"{help_text} |"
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


def _choice(item: Any) -> Any:
    return item.get("value", item) if isinstance(item, dict) else item


def _jinja(value: Any) -> str:
    """
    Format a default or condition, naming Jinja expressions instead of showing them.

    :param value: An answer default or ``when`` condition from copier.yml.
    :returns: ``computed`` for Jinja, else the value as inline code.
    """
    if isinstance(value, str) and ("{{" in value or "{%" in value):
        return "computed"
    return _code(value)


def _code(value: Any) -> str:
    """
    Format a value as inline code that is safe inside a Markdown table.

    :param value: Any answer default or condition.
    :returns: The value in backticks, with pipes escaped.
    """
    text = str(value).strip() or "(empty)"
    return "`" + text.replace("|", "\\|").replace("\n", " ") + "`"
