# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
# Managed by markurtz/hello-agentic (version in .copier-answers.yml) — local edits are kept by copier update but may conflict

"""
Macros for the docs site, loaded by Zensical's macros extension.

Pages pull their content from the repository instead of copying it, so the
site never drifts from the files it documents:

- ``include_root(path)`` includes a repository file such as ``.github/CONTRIBUTING.md``,
  rewriting its relative links for the site.
- ``install_tabs()`` renders the README's install channels as portable sections,
  one per published package manager, read the same way ``repo:gen`` reads them.
 ``docs:gen`` imports ``rewrite_links`` and ``SITE_PAGES`` from here for
the pages it writes, so both follow one link rule.

Standard library only; nothing here writes files.
"""

from __future__ import annotations

import importlib
import posixpath
import re
import sys
from pathlib import Path
from typing import Annotated, Any

__all__ = [
    "FENCE_PATTERN",
    "INLINE_CODE_PATTERN",
    "REPO_BLOB",
    "ROOT_DIR",
    "SITE_PAGES",
    "define_env",
    "include_root",
    "install_tabs",
    "rewrite_links",
]

ROOT_DIR: Annotated[Path, "The repository root."] = Path(__file__).resolve().parents[2]
REPO_BLOB: Annotated[str, "Base URL for files on the default branch."] = (
    "https://github.com/markurtz/hello-agentic-polyglot-service/blob/main"
)
SITE_PAGES: Annotated[
    dict[str, str],
    "Repository files that have a page on the site, mapped to that page (relative to docs/).",
] = {
    ".github/ACCESSIBILITY.md": "project/accessibility.md",
    ".github/AI_POLICY.md": "project/ai-policy.md",
    "CHANGELOG.md": "project/changelog.md",
    ".github/CODE_OF_CONDUCT.md": "project/code-of-conduct.md",
    ".github/CONTRIBUTING.md": "project/contributing.md",
    "DEVELOPING.md": "project/developing.md",
    "GOVERNANCE.md": "project/governance.md",
    "MAINTAINERS.md": "project/maintainers.md",
    ".github/SECURITY.md": "project/security.md",
    ".github/SUPPORT.md": "project/support.md",
}
LINK_PATTERN: Annotated[
    re.Pattern[str],
    "A Markdown link or image target that is a relative path.",
] = re.compile(r"(\]\()(?!https?://|mailto:|#|/)([^)\s#]+)(#[^)\s]*)?(\))")
COMMENT_PATTERN: Annotated[
    re.Pattern[str],
    "The SPDX header comment at the top of a Markdown file.",
] = re.compile(r"\A\s*<!--.*?-->\s*", re.DOTALL)
TAB_NAMES: Annotated[dict[str, str], "Install channel to its tab title."] = {
    "pypi": "PyPI",
    "crates": "crates.io",
    "npm": "npm",
    "ghcr": "Container",
    "desktop": "Desktop app",
}
FENCE_PATTERN: Annotated[
    re.Pattern[str],
    "A fenced code block, whose text include_root leaves alone.",
] = re.compile(r"^(`{3,}|~{3,}).*?^\1[ \t]*$", re.DOTALL | re.MULTILINE)
INLINE_CODE_PATTERN: Annotated[
    re.Pattern[str],
    "An inline code span, whose text rewrite_links leaves alone.",
] = re.compile(r"(`+)[^\n]*?\1")


def define_env(env: Any) -> None:
    """
    Register the macros with Zensical.

    :param env: The macros environment; each function becomes a Jinja global.
    """
    env.macro(include_root)
    env.macro(install_tabs)


def include_root(file_path: str, page: str = "project/index.md") -> str:
    """
    Include a root file in a page, with its links rewritten for the site.

    The file's SPDX header comment is dropped, since the page carries its own.

    :param file_path: Path relative to the repository root.
    :param page: The including page, relative to docs/, used to build links.
    :returns: The file's Markdown, ready to embed.
    """
    text = COMMENT_PATTERN.sub("", (ROOT_DIR / file_path).read_text(encoding="utf-8"))
    return rewrite_links(text, posixpath.dirname(file_path), page)


def install_tabs() -> str:
    """
    Render the install channels as portable sections, ending with a "From source" section.

    The channels come from ``.config/mise/tasks/repo/_readme.py``, so the site and the
    README's Installation section always list the same commands.

    :returns: Portable Markdown sections.
    """
    sys.path.insert(0, str(ROOT_DIR / ".config/mise/tasks/repo"))
    try:
        readme = importlib.import_module("_readme")
        channels = readme._channels(readme.load(ROOT_DIR), ROOT_DIR)  # noqa: SLF001
    finally:
        sys.path.pop(0)
    repo_dir = REPO_BLOB.rsplit("/blob/", 1)[0].rsplit("/", 1)[-1]
    source = [
        "Clone the repository and let mise install the pinned tools:",
        "",
        "```bash",
        f"git clone {REPO_BLOB.rsplit('/blob/', 1)[0]}.git",
        f"cd {repo_dir}",
        "mise trust && mise run setup",
        "```",
    ]
    sections: list[str] = []
    seen_titles: set[str] = set()
    for registry, label, commands in [*channels, ("source", "", [])]:
        title = TAB_NAMES.get(registry, "From source")
        if title in seen_titles and registry == "crates":
            title = "crates.io (CLI)"
        seen_titles.add(title)
        body = (
            source
            if registry == "source"
            else [label, *(["", "```bash", *commands, "```"] if commands else [])]
        )
        sections += [
            f"### {title}",
            "",
            *body,
            "",
        ]
    return "\n".join(sections).rstrip("\n")


def rewrite_links(text: str, folder: str, page: str) -> str:
    """
    Point the relative links of a repository file at the right place on the site.

    A link to a file that has a site page (``SITE_PAGES``, an existing file
    under ``docs/``, or an example README) points at that page; any other
    relative link points at the file on GitHub. Fenced code blocks and inline
    code spans are left alone.

    :param text: The file's Markdown.
    :param folder: The file's folder, relative to the repository root.
    :param page: The page the text lands on, relative to docs/.
    :returns: The Markdown with its links rewritten.
    """
    up = "../" * page.count("/")

    def rewrite(match: re.Match[str]) -> str:
        opening, target, anchor, closing = match.groups()
        anchor = anchor or ""
        path = posixpath.normpath(posixpath.join(folder, target))
        if path in SITE_PAGES:
            return f"{opening}{up}{SITE_PAGES[path]}{anchor}{closing}"
        if path.startswith("docs/") and (
            path.endswith(".md") or (ROOT_DIR / path).is_file()
        ):
            return f"{opening}{up}{path.removeprefix('docs/')}{anchor}{closing}"
        if (
            path in {"examples", "examples/README.md"}
            and (ROOT_DIR / "examples/README.md").is_file()
        ):
            return f"{opening}{up}examples/index.md{anchor}{closing}"
        if path.startswith("examples/"):
            sub = path.removeprefix("examples/")
            topic = (
                sub.removesuffix("/README.md") if sub.endswith("/README.md") else sub
            )
            if (
                "/" not in topic
                and (ROOT_DIR / "examples" / topic / "README.md").is_file()
            ):
                return f"{opening}{up}examples/{topic}.md{anchor}{closing}"
        return f"{opening}{REPO_BLOB}/{path}{anchor}{closing}"

    def _rewrite_inline(chunk: str) -> str:
        pieces: list[str] = []
        pos = 0
        for code in INLINE_CODE_PATTERN.finditer(chunk):
            pieces += [
                LINK_PATTERN.sub(rewrite, chunk[pos : code.start()]),
                code.group(),
            ]
            pos = code.end()
        pieces.append(LINK_PATTERN.sub(rewrite, chunk[pos:]))
        return "".join(pieces)

    parts: list[str] = []
    end = 0
    for fence in FENCE_PATTERN.finditer(text):
        parts += [_rewrite_inline(text[end : fence.start()]), fence.group()]
        end = fence.end()
    parts.append(_rewrite_inline(text[end:]))
    return "".join(parts)
