# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

r"""
Codemods for adopting the standard: loguru to stdlib logging.

``convert_loguru`` rewrites the parts of a module that have a direct stdlib
equivalent and reports the rest, so ``template:adopt`` can list them in the
PR checklist instead of guessing:

- ``from loguru import logger`` becomes ``import logging`` plus a
  ``logger = logging.getLogger(__name__)`` line after the last top-level import.
- ``logger.success`` becomes ``logger.info`` and ``logger.trace`` becomes
  ``logger.debug``.
- A message with only ``{}`` placeholders, one per positional argument,
  switches to ``%s``, so arguments stay lazily formatted.

Everything else loguru-specific (``add``, ``bind``, ``opt``, ``catch``,
``contextualize``, ``enable``, named placeholders, ...) is left as written and
reported with its line.

Example:
    .. code-block:: python

        from template_tools.codemods import convert_loguru

        result = convert_loguru(
            'from loguru import logger\\nlogger.success("hi {}", 1)\\n'
        )
        print(result.text)
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from typing import Annotated

__all__ = [
    "LOGURU_ONLY",
    "RENAMED",
    "LoguruResult",
    "convert_loguru",
]

RENAMED: Annotated[
    dict[str, str],
    "loguru logger methods with a stdlib equivalent under another name.",
] = {"success": "info", "trace": "debug"}
LOGURU_ONLY: Annotated[
    frozenset[str],
    "loguru logger methods with no stdlib equivalent; uses are reported.",
] = frozenset(
    {
        "add",
        "bind",
        "catch",
        "complete",
        "configure",
        "contextualize",
        "disable",
        "enable",
        "level",
        "opt",
        "parse",
        "patch",
        "remove",
    }
)
LEVELS: Annotated[
    frozenset[str],
    "Logger methods whose first argument is the message.",
] = frozenset(
    {"debug", "info", "warning", "error", "critical", "exception", "success", "trace"}
)


@dataclass
class LoguruResult:
    """
    The outcome of converting one module.

    :param text: The module source after conversion.
    :param converted: Lines describing each change, ``line N: ...``.
    :param manual: Lines describing each use left for a person, ``line N: ...``.
    """

    text: str
    converted: list[str] = field(default_factory=list)
    manual: list[str] = field(default_factory=list)

    @property
    def changed(self) -> bool:
        """True when the conversion rewrote anything."""
        return bool(self.converted)


def convert_loguru(source: str) -> LoguruResult:
    """
    Convert one module from loguru to stdlib logging where it is mechanical.

    Modules that do not import loguru, or do not parse, come back unchanged.

    :param source: The module's source text.
    :returns: The converted text and what was and was not converted.
    """
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return LoguruResult(source, manual=["does not parse; convert it by hand"])
    imports = [
        node
        for node in tree.body
        if isinstance(node, ast.ImportFrom)
        and node.module == "loguru"
        and [alias.name for alias in node.names] == ["logger"]
        and node.names[0].asname is None
    ]
    other = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Import | ast.ImportFrom)
        and node not in imports
        and (
            (isinstance(node, ast.ImportFrom) and node.module == "loguru")
            or (
                isinstance(node, ast.Import)
                and any(alias.name == "loguru" for alias in node.names)
            )
        )
    ]
    result = LoguruResult(source)
    result.manual += [
        f"line {node.lineno}: loguru import with no direct stdlib form"
        for node in other
    ]
    if not imports:
        return result

    lines = source.splitlines(keepends=True)
    edits: list[tuple[int, int, int, int, str]] = []
    for node in ast.walk(tree):
        if not (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "logger"
        ):
            continue
        method = node.func.attr
        if method in LOGURU_ONLY:
            result.manual.append(
                f"line {node.lineno}: logger.{method}() has no stdlib form"
            )
            continue
        if method in RENAMED:
            end = node.func.end_col_offset or 0
            edits.append(
                (
                    node.func.end_lineno or node.lineno,
                    end - len(method),
                    node.func.end_lineno or node.lineno,
                    end,
                    RENAMED[method],
                )
            )
            result.converted.append(
                f"line {node.lineno}: logger.{method} -> logger.{RENAMED[method]}"
            )
        if method in LEVELS:
            edits += _placeholder_edit(node, lines, result)

    last_import = max(
        node.end_lineno or node.lineno
        for node in tree.body
        if isinstance(node, ast.Import | ast.ImportFrom)
    )
    text = _apply(lines, edits)
    out = text.splitlines(keepends=True)
    first = imports[0]
    has_logging = any(
        isinstance(node, ast.Import)
        and any(alias.name == "logging" for alias in node.names)
        for node in tree.body
    )
    newline = "\n"
    out.insert(last_import, f"{newline}logger = logging.getLogger(__name__){newline}")
    out[first.lineno - 1] = "" if has_logging else f"import logging{newline}"
    result.text = "".join(out)
    result.converted.insert(
        0,
        f"line {first.lineno}: from loguru import logger -> logging.getLogger()",
    )
    return result


def _placeholder_edit(
    node: ast.Call, lines: list[str], result: LoguruResult
) -> list[tuple[int, int, int, int, str]]:
    """Switch ``{}`` placeholders to ``%s`` when the call allows it."""
    message = node.args[0] if node.args else None
    if not (isinstance(message, ast.Constant) and isinstance(message.value, str)):
        return []
    braces = re.findall(r"\{[^{}]*\}", message.value)
    positional = len(node.args) - 1
    if not braces:
        return []
    if (
        any(brace != "{}" for brace in braces)
        or len(braces) != positional
        or node.keywords
    ):
        result.manual.append(
            f"line {node.lineno}: message placeholders"
            f" {', '.join(sorted(set(braces)))} need %-style arguments"
        )
        return []
    if message.lineno != message.end_lineno:
        result.manual.append(
            f"line {node.lineno}: multi-line message; switch {{}} to %s by hand"
        )
        return []
    # ast offsets count UTF-8 bytes, not characters.
    row = lines[message.lineno - 1].encode("utf-8")
    literal = row[message.col_offset : message.end_col_offset].decode("utf-8")
    if "%" in message.value or literal[:1].lower() in {"f", "b"}:
        result.manual.append(
            f"line {node.lineno}: message has % or a prefix; convert it by hand"
        )
        return []
    result.converted.append(f"line {node.lineno}: {{}} placeholders -> %s")
    return [
        (
            message.lineno,
            message.col_offset or 0,
            message.lineno,
            message.end_col_offset or 0,
            literal.replace("{}", "%s"),
        )
    ]


def _apply(lines: list[str], edits: list[tuple[int, int, int, int, str]]) -> str:
    """Apply single-line edits at UTF-8 byte offsets, right to left."""
    rows = [line.encode("utf-8") for line in lines]
    for line, start, end_line, end, text in sorted(edits, reverse=True):
        if line != end_line:
            continue
        row = rows[line - 1]
        rows[line - 1] = row[:start] + text.encode("utf-8") + row[end:]
    return b"".join(rows).decode("utf-8")
