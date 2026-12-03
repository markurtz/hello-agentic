# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
Formatting helpers that keep included fragments valid TOML and YAML.

Shared files are thin shells that include one fragment per enabled block, so
indentation and value quoting must be exact. These filters do that work in one
place instead of in every template.

Example:
    .. code-block:: jinja

        {% raw %}needs: {{ jobs | job_ids | tojson }}
        {{ {"name": slug, "private": true} | json_doc }}
        requires = {{ block.requires | toml_value }}{% endraw %}
"""

from __future__ import annotations

import json
import re
import shlex
from typing import Annotated, Any

from jinja2.ext import Extension

__all__ = [
    "BARE_KEY",
    "FmtExtension",
    "indent_block",
    "job_ids",
    "json_doc",
    "py_str",
    "rust_str",
    "toml_key",
    "toml_value",
    "yaml_list",
]

BARE_KEY: Annotated[
    re.Pattern[str],
    "A TOML key that needs no quotes; anything else (dots, spaces) is quoted.",
] = re.compile(r"[A-Za-z0-9_-]+")


class FmtExtension(Extension):
    """Add the TOML, YAML, Python, Rust, shell and job-id formatting filters."""

    def __init__(self, environment: Any) -> None:
        super().__init__(environment)
        environment.filters.update(
            indent_block=indent_block,
            job_ids=job_ids,
            json_doc=json_doc,
            py_str=py_str,
            rust_str=rust_str,
            shell_quote=shlex.quote,
            toml_value=toml_value,
            yaml_list=yaml_list,
        )


def indent_block(text: str, width: int = 2, *, first: bool = True) -> str:
    """
    Indent every non-empty line; blank lines stay empty.

    Unlike Jinja's ``indent``, blank lines never gain trailing spaces, which
    keeps yamllint and editorconfig checks clean.

    :param text: The fragment to indent.
    :param width: Spaces to add.
    :param first: Indent the first line too.
    :returns: The indented fragment without leading or trailing blank lines.
    """
    pad = " " * width
    lines = str(text).strip("\n").split("\n")
    return "\n".join(
        pad + line if line.strip() and (first or index) else line.rstrip()
        for index, line in enumerate(lines)
    )


def py_str(value: str, indent: int = 0, lead: int = 0, width: int = 88) -> str:
    """
    Render a string as a Python literal that fits ruff's line length.

    A literal that fits after ``indent`` columns (plus a trailing comma) stays on
    one line. A longer one becomes a parenthesized implicit concatenation of
    word-wrapped pieces, which ruff format leaves as it is.

    :param value: The string.
    :param indent: Indentation of the line the literal is on.
    :param lead: Characters before the literal on that line, after the indentation.
    :param width: Maximum line length.
    :returns: The Python source for the value.
    """
    text = str(value)
    literal = json.dumps(text, ensure_ascii=False)
    if indent + lead + len(literal) + 1 <= width:
        return literal
    room = max(width - indent - 4 - 3, 20)
    pieces: list[str] = []
    for token in re.findall(r"\S+\s*|\s+", text):
        if len(json.dumps(token, ensure_ascii=False)) > room and not token.strip():
            for ch in token:
                if (
                    pieces
                    and len(json.dumps(pieces[-1] + ch, ensure_ascii=False)) <= room
                ):
                    pieces[-1] += ch
                else:
                    pieces.append(ch)
        elif pieces and len(json.dumps(pieces[-1] + token, ensure_ascii=False)) <= room:
            pieces[-1] += token
        else:
            pieces.append(token)
    if not pieces:
        return literal
    pad = " " * (indent + 4)
    body = "\n".join(pad + json.dumps(piece, ensure_ascii=False) for piece in pieces)
    return "(\n" + body + "\n" + " " * indent + ")"


_ASCII_SPACE: Annotated[int, "First printable ASCII code point."] = 0x20
_ASCII_DEL: Annotated[int, "ASCII DEL control character code point."] = 0x7F


def rust_str(value: str) -> str:
    """
    Render a string as a double-quoted Rust string literal.

    Escapes backslashes, double quotes, and ASCII control characters
    (``< 0x20`` and ``0x7F``) while keeping valid UTF-8 characters intact.

    :param value: The string.
    :returns: A double-quoted Rust string literal.
    """
    out: list[str] = ['"']
    for ch in str(value):
        code = ord(ch)
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\r":
            out.append("\\r")
        elif ch == "\t":
            out.append("\\t")
        elif code < _ASCII_SPACE or code == _ASCII_DEL:
            out.append(f"\\u{{{code:04x}}}")
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def json_doc(value: Any, width: int = 100, *, expand: bool = False) -> str:
    """
    Render a value as a JSON document laid out the way oxfmt and Prettier write it.

    Unlike Jinja's ``tojson``, keys keep their order and nothing is HTML-escaped.
    Objects always break onto one line per key; an array of plain values stays on
    one line when it fits in ``width``, so node:format leaves the file unchanged.
    ``package.json`` is the exception: oxfmt lays it out like ``JSON.stringify``,
    one item per line, so pass ``expand=True`` for it.

    :param value: Any JSON-serializable value.
    :param width: The line width (oxfmt's printWidth).
    :param expand: Break every non-empty array, one item per line.
    :returns: Two-space indented JSON, without a trailing newline.
    """
    return _json_layout(value, 0, 0, width, expand=expand)


def _json_layout(
    value: Any, indent: int, lead: int, width: int, *, expand: bool = False
) -> str:
    """
    Lay out one JSON value for :func:`json_doc`.

    :param value: The value.
    :param indent: The indentation of the value's line.
    :param lead: Characters before the value on its line (indent, key, colon).
    :param width: The line width.
    :param expand: Break every non-empty array, one item per line.
    :returns: The value's JSON text, its first line unindented.
    """
    pad = " " * (indent + 2)
    if isinstance(value, dict):
        if not value:
            return "{}"
        items = []
        for key, item in value.items():
            head = f"{pad}{json.dumps(str(key), ensure_ascii=False)}: "
            items.append(
                head + _json_layout(item, indent + 2, len(head), width, expand=expand)
            )
        return "{\n" + ",\n".join(items) + "\n" + " " * indent + "}"
    if isinstance(value, list | tuple):
        if not value:
            return "[]"
        if not expand and not any(
            isinstance(item, dict | list | tuple) for item in value
        ):
            flat = (
                "["
                + ", ".join(json.dumps(item, ensure_ascii=False) for item in value)
                + "]"
            )
            # The trailing comma after the value counts toward the width.
            if lead + len(flat) + 1 <= width:
                return flat
        items = [
            pad + _json_layout(item, indent + 2, len(pad), width, expand=expand)
            for item in value
        ]
        return "[\n" + ",\n".join(items) + "\n" + " " * indent + "]"
    return json.dumps(value, ensure_ascii=False)


def toml_value(value: Any) -> str:
    """
    Render a Python value as a TOML inline value.

    :param value: A bool, number, string, list, tuple or dict of those.
    :returns: The TOML text for the value.
    :raises TypeError: For any other type.
    """
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int | float):
        return str(value)
    if isinstance(value, str):
        # TOML strings take raw UTF-8 but no surrogate-pair escapes, which
        # json.dumps writes for characters beyond the BMP by default.
        return json.dumps(value, ensure_ascii=False).replace("\x7f", "\\u007f")
    if isinstance(value, list | tuple):
        return "[" + ", ".join(toml_value(item) for item in value) + "]"
    if isinstance(value, dict):
        if not value:
            return "{}"
        pairs = ", ".join(
            f"{toml_key(str(key))} = {toml_value(item)}" for key, item in value.items()
        )
        return "{ " + pairs + " }"
    raise TypeError(f"cannot render {type(value).__name__} as TOML")


def toml_key(key: str) -> str:
    """
    Render a TOML key: bare if only letters, digits, ``_`` and ``-``, else quoted.

    :param key: The key.
    :returns: ``key`` or its quoted form, so ``editor.formatOnSave`` stays one key.
    """
    return key if BARE_KEY.fullmatch(key) else toml_value(key)


def yaml_list(values: list[Any] | tuple[Any, ...], width: int = 0) -> str:
    """
    Render a block-style YAML list of scalars.

    :param values: Scalars to list; each is JSON-quoted, which YAML accepts.
    :param width: Spaces before each dash.
    :returns: The YAML list, or ``[]`` when empty.
    """
    pad = " " * width
    if not values:
        return pad + "[]"
    return "\n".join(f"{pad}- {json.dumps(item)}" for item in values)


_JOB_KEY_RE: Annotated[
    re.Pattern[str],
    "YAML job key at the expected indent, with optional trailing inline comment.",
] = re.compile(r"([^#\s][^:]*?):(?:\s+(?:#.*)?)?\Z")


def job_ids(text: str, width: int = 2) -> list[str]:
    """
    List the job ids in a rendered ``jobs:`` fragment.

    Workflow shells use this to build ``ci-ok``'s ``needs`` list from whatever
    jobs the enabled blocks contributed, so no list is maintained by hand.

    :param text: The rendered fragment.
    :param width: Indentation of job keys.
    :returns: Keys indented by exactly ``width`` spaces, in order.
    """
    pad = " " * width
    found: list[str] = []
    for line in str(text).splitlines():
        if line.startswith(pad) and not line.startswith(pad + " "):
            match = _JOB_KEY_RE.match(line[width:])
            if match:
                key = match.group(1).strip()
                if key:
                    found.append(key)
    return found
