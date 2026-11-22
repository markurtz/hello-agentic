# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""
Migration steps: idempotent changes to a rendered or adopted repo.

copier runs these during ``copier update`` through ``run.py`` (see the
``_migrations`` list in ``copier.yml``), and ``template:adopt`` calls them while
it adopts an existing repo. Every step is safe to run twice, works from the
repo root and returns one line per change it made, so callers can log them.

This module uses only the standard library: copier runs it with its own Python,
which has none of the generator's dependencies.

Example:
    .. code-block:: python

        from pathlib import Path

        from template_tools.migrations import steps

        for line in steps.raise_pin(Path("."), "core", "uv", "0.13.9"):
            print(line)
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Annotated

__all__ = [
    "PIN_FLOORS",
    "move_tests_python",
    "parse_version",
    "raise_pin",
    "raise_pins",
]

PIN_FLOORS: Annotated[
    dict[str, dict[str, str]],
    "Minimum tool versions the current template needs, per conf.d file. "
    "raise_pins lifts older pins to these and leaves newer ones alone.",
] = {
    # uv 0.11 only knew Python 3.15 betas.
    "core": {"uv": "0.13.9"},
}


def parse_version(text: str) -> tuple[int, ...] | None:
    """
    Parse a plain dotted version such as ``0.13.9``.

    :param text: The version text from a pin.
    :returns: The numeric parts, or None for anything else (``latest``,
        ``lts``, a prefix with letters), which callers must leave alone.
    """
    if not re.fullmatch(r"\d+(\.\d+)*", text):
        return None
    return tuple(int(part) for part in text.split("."))


def raise_pin(root: Path, block: str, tool: str, minimum: str) -> list[str]:
    """
    Raise one tool pin in ``.config/mise/conf.d/<block>.toml`` to a minimum.

    The pin is changed only when it is a plain version older than ``minimum``,
    so a repo's own newer pin, or a pin it set to ``latest``, is kept. Both
    ``tool = "1.2"`` and ``tool = { version = "1.2", ... }`` forms are read.

    :param root: The repo root.
    :param block: The block whose pin file holds the tool.
    :param tool: The tool name as it appears in the file, such as ``uv``.
    :param minimum: The lowest version the template supports.
    :returns: One line describing the change, or nothing when no change was
        needed (no file, no pin, or a pin already new enough).
    """
    path = root / ".config" / "mise" / "conf.d" / f"{block}.toml"
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8")
    key = re.escape(tool) if re.fullmatch(r"[A-Za-z0-9_-]+", tool) else None
    names = [f'"{re.escape(tool)}"', *([key] if key else [])]
    pattern = re.compile(
        rf'^(?P<lead>(?:{"|".join(names)})\s*=\s*(?:\{{[^}}\n]*?version\s*=\s*)?")'
        rf'(?P<version>[^"]+)"',
        re.MULTILINE,
    )
    match = pattern.search(text)
    if match is None:
        return []
    current = parse_version(match["version"])
    floor = parse_version(minimum)
    if current is None or floor is None or current >= floor:
        return []
    updated = f"{text[: match.start('version')]}{minimum}{text[match.end('version') :]}"
    path.write_text(updated, encoding="utf-8")
    change = f"raised {tool} in {path.relative_to(root)}"
    return [f"{change} from {match['version']} to {minimum}"]


def raise_pins(
    root: Path, floors: dict[str, dict[str, str]] | None = None
) -> list[str]:
    """
    Raise every pin in ``floors`` (default ``PIN_FLOORS``) that is too old.

    :param root: The repo root.
    :param floors: Minimum versions by block, then tool.
    :returns: One line per raised pin.
    """
    changes: list[str] = []
    for block, tools in (PIN_FLOORS if floors is None else floors).items():
        for tool, minimum in tools.items():
            changes += raise_pin(root, block, tool, minimum)
    return changes


def move_tests_python(root: Path) -> list[str]:
    """
    Move ``tests/python/<tier>`` to ``tests/<tier>``, the standard's layout.

    Older repos kept Python tests under ``tests/python/``. Each entry moves
    unless ``tests/`` already holds one with the same name; folders that exist
    on both sides are merged file by file. Anything that would overwrite a file
    stays where it is and is reported, and ``tests/python/`` is removed once it
    is empty.

    :param root: The repo root.
    :returns: One line per moved entry, kept file and removed folder.
    """
    source = root / "tests" / "python"
    if not source.is_dir():
        return []
    changes = _merge(source, root / "tests", root)
    if not any(source.iterdir()):
        source.rmdir()
        changes.append("removed the empty tests/python/")
    return changes


def _merge(source: Path, target: Path, root: Path) -> list[str]:
    changes: list[str] = []
    for entry in sorted(source.iterdir()):
        destination = target / entry.name
        if not destination.exists():
            shutil.move(str(entry), str(destination))
            changes.append(
                f"moved {entry.relative_to(root)} to {destination.relative_to(root)}"
            )
        elif entry.is_dir() and destination.is_dir():
            changes += _merge(entry, destination, root)
            if not any(entry.iterdir()):
                entry.rmdir()
        elif entry.is_file() and destination.is_file() and _same(entry, destination):
            entry.unlink()
            changes.append(
                f"removed {entry.relative_to(root)},"
                f" identical to {destination.relative_to(root)}"
            )
        else:
            changes.append(
                f"kept {entry.relative_to(root)}:"
                f" {destination.relative_to(root)} already exists"
            )
    return changes


def _same(first: Path, second: Path) -> bool:
    return first.read_bytes() == second.read_bytes()
