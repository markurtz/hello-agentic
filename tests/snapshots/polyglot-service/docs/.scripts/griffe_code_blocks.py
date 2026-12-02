# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
# Managed by markurtz/hello-agentic (version in .copier-answers.yml) — local edits are kept by copier update but may conflict

"""
A griffe extension that renders reStructuredText code blocks in docstrings.

Docstrings in this repository show examples as Sphinx ``.. code-block::``
directives, which IDEs and Sphinx understand. mkdocstrings reads docstrings as
Markdown, so this extension rewrites each directive and its indented body as a
fenced code block before rendering. zensical.toml loads it with the Python
handler's ``extensions`` option.

Standard library and griffe only; nothing here writes files.
"""

from __future__ import annotations

import re
import textwrap
from typing import Annotated, Any

from griffe import Extension, Object

__all__ = ["CODE_BLOCK", "DIRECTIVE_OPTION", "CodeBlocks", "fence_code_blocks"]

CODE_BLOCK: Annotated[re.Pattern[str], "A code-block directive line."] = re.compile(
    r"^(?P<indent>\s*)\.\. code-block::\s*(?P<lang>[\w+-]*)\s*$"
)
DIRECTIVE_OPTION: Annotated[
    re.Pattern[str], "A Sphinx code-block directive option line."
] = re.compile(r"^\s*:[A-Za-z0-9_-]+:(?:\s|$)")


class CodeBlocks(Extension):
    """Rewrite ``.. code-block::`` directives as fenced code in every docstring."""

    def on_instance(self, *, obj: Object, **kwargs: Any) -> None:  # noqa: ARG002
        """
        Convert the docstring of each loaded object.

        :param obj: The module, class, function or attribute griffe loaded.
        :param kwargs: The hook's other arguments, unused.
        """
        if obj.docstring is not None:
            obj.docstring.value = fence_code_blocks(obj.docstring.value)


def fence_code_blocks(text: str) -> str:
    """
    Replace each ``.. code-block::`` directive and its body with a fenced block.

    The body is every following line indented deeper than the directive, blank
    lines included; it is dedented and fenced at the left margin so Markdown
    never reads it as a paragraph continuation.

    :param text: A docstring.
    :returns: The docstring with fenced code blocks.
    """
    lines = text.splitlines()
    out: list[str] = []
    index = 0
    while index < len(lines):
        match = CODE_BLOCK.match(lines[index])
        if not match:
            out.append(lines[index])
            index += 1
            continue
        depth = len(match["indent"])
        index += 1
        body: list[str] = []
        while index < len(lines) and _in_body(lines[index], depth):
            body.append(lines[index])
            index += 1
        while body and (not body[0].strip() or DIRECTIVE_OPTION.match(body[0])):
            body.pop(0)
        while body and not body[-1].strip():
            body.pop()
        code = textwrap.dedent("\n".join(body)).strip("\n")
        out += ["", f"```{match['lang']}", *code.splitlines(), "```", ""]
    return "\n".join(out)


def _in_body(line: str, depth: int) -> bool:
    """Tell whether a line belongs to a directive indented ``depth`` spaces."""
    return not line.strip() or len(line) - len(line.lstrip()) > depth
