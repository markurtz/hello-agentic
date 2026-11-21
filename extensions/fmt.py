"""Formatting helpers that keep included fragments valid TOML and YAML (A4.5)."""

from __future__ import annotations

import json
from typing import Any

from jinja2.ext import Extension


def indent_block(text: str, width: int = 2, *, first: bool = True) -> str:
    """Indent every non-empty line by ``width`` spaces; blank lines stay empty."""
    pad = " " * width
    lines = str(text).strip("\n").split("\n")
    out = [
        (pad + line if line.strip() and (first or i) else line.rstrip())
        for i, line in enumerate(lines)
    ]
    return "\n".join(out)


def toml_value(value: Any) -> str:
    """Render a Python value as a TOML inline value."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int | float):
        return str(value)
    if isinstance(value, str):
        return json.dumps(value)
    if isinstance(value, list | tuple):
        return "[" + ", ".join(toml_value(v) for v in value) + "]"
    if isinstance(value, dict):
        return "{ " + ", ".join(f"{k} = {toml_value(v)}" for k, v in value.items()) + " }"
    msg = f"cannot render {type(value).__name__} as TOML"
    raise TypeError(msg)


def yaml_list(values: list[Any] | tuple[Any, ...], width: int = 0) -> str:
    """Render a block-style YAML list of JSON scalars, indented by ``width``."""
    pad = " " * width
    if not values:
        return pad + "[]"
    return "\n".join(f"{pad}- {json.dumps(v)}" for v in values)


def job_ids(text: str, width: int = 2) -> list[str]:
    """Job ids in a rendered ``jobs:`` fragment: keys indented by exactly ``width`` spaces."""
    pad = " " * width
    ids = []
    for line in str(text).splitlines():
        if line.startswith(pad) and not line.startswith(pad + " ") and line.rstrip().endswith(":"):
            key = line.strip()[:-1]
            if key and not key.startswith("#"):
                ids.append(key)
    return ids


class FmtExtension(Extension):
    def __init__(self, environment: Any) -> None:
        super().__init__(environment)
        environment.filters.update(
            indent_block=indent_block, toml_value=toml_value, yaml_list=yaml_list, job_ids=job_ids
        )
