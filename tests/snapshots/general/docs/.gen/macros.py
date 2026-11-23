# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-apache2.0 project
# Managed by markurtz/template (version in .copier-answers.yml) — local edits are kept by copier update but may conflict

"""
Macros for the docs site, loaded by Zensical's macros extension.

Pages pull their content from the repository instead of copying it, so the
site never drifts from the files it documents:

- ``include_root(path)`` includes a root file such as ``CONTRIBUTING.md``,
  rewriting its relative links for the site.
- ``env_reference()`` renders ``.env.example`` as a table of settings.

Standard library only; nothing here writes files.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Annotated, Any

__all__ = [
    "FENCE_PATTERN",
    "REPO_BLOB",
    "ROOT_DIR",
    "SITE_PAGES",
    "define_env",
    "env_reference",
    "include_root",
]

# Built at runtime so template:strip never reads this line as a marker.
DEMO_MARKER: Annotated[
    str, "template:strip's marker; marker lines describe no setting."
] = ":".join(("template", "demo"))
ROOT_DIR: Annotated[Path, "The repository root."] = Path(__file__).resolve().parents[2]
REPO_BLOB: Annotated[str, "Base URL for files on the default branch."] = (
    "https://github.com/markurtz/template-apache2.0/blob/main"
)
SITE_PAGES: Annotated[
    dict[str, str],
    "Root files that have a page on the site, mapped to that page (relative to docs/).",
] = {
    "ACCESSIBILITY.md": "community/accessibility.md",
    "AI_POLICY.md": "community/ai-policy.md",
    "CHANGELOG.md": "community/changelog.md",
    "CODE_OF_CONDUCT.md": "community/code-of-conduct.md",
    "CONTRIBUTING.md": "community/contributing.md",
    "DEVELOPING.md": "community/developing.md",
    "GOVERNANCE.md": "community/governance.md",
    "MAINTAINERS.md": "community/maintainers.md",
    "SECURITY.md": "community/security.md",
    "SUPPORT.md": "community/support.md",
    "docs/guides/verifying-releases.md": "guides/verifying-releases.md",
}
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
    Register the macros with Zensical.

    :param env: The macros environment; each function becomes a Jinja global.
    """
    env.macro(include_root)
    env.macro(env_reference)


def include_root(file_path: str, page: str = "community/index.md") -> str:
    """
    Include a root file in a page, with its links rewritten for the site.

    Links to root files that have a site page point at that page; other
    relative links point at the file on GitHub. The file's SPDX header comment
    is dropped, since the page carries its own.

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


def env_reference(file_path: str = ".env.example") -> str:
    """
    Render the settings in ``.env.example`` as a Markdown table.

    Each setting is a ``KEY=value`` line, commented out or not; the comment
    lines right above it describe it. ``# ---`` lines start a new group.

    :param file_path: Path relative to the repository root.
    :returns: A Markdown table with the key, its default and its description.
    """
    rows = ["| Key | Default | Description |", "| :-- | :-- | :-- |"]
    notes: list[str] = []
    for raw in (ROOT_DIR / file_path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        setting = re.match(r"^#?\s*([A-Z][A-Z0-9_]*)=(.*)$", line)
        if setting:
            key, value = setting.groups()
            default = f"`{value}`" if value else "*(unset)*"
            rows.append(f"| `{key}` | {default} | {' '.join(notes)} |")
            notes = []
        elif line.startswith("# ---") or not line or DEMO_MARKER in line:
            notes = []
        elif line.startswith("#") and not line.startswith("# SPDX"):
            notes.append(line.lstrip("# ").strip())
    return "\n".join(rows)
