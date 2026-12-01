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

import json
import re
import shlex
import shutil
from pathlib import Path
from typing import Annotated

__all__ = [
    "PIN_FLOORS",
    "migrate_pypi_pins",
    "migrate_taplo_to_tombi",
    "migrate_v07_tools",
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
    # uv 0.13.10+ supports current lock/workspace behavior cleanly.
    "core": {"uv": "0.13.10", "github:github/gh-aw": "1.3.1"},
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


_PIPX_KEY_RE = re.compile(r'^(\s*)"pipx:([^"]+)"(\s*=)', re.MULTILINE)
_UVX_ARGS_RE = re.compile(r'uvx_args\s*=\s*"([^"\\]*(?:\\.[^"\\]*)*)"')


def _parse_with_only(raw_args: str) -> list[str] | None:
    """Extract packages when *raw_args* consists solely of ``--with`` flags."""
    try:
        parts = shlex.split(raw_args)
    except ValueError:
        return None
    packages: list[str] = []
    index = 0
    while index < len(parts):
        part = parts[index]
        if part == "--with" and index + 1 < len(parts):
            packages.append(parts[index + 1])
            index += 2
        elif part.startswith("--with=") and part.removeprefix("--with="):
            packages.append(part.removeprefix("--with="))
            index += 1
        else:
            return None
    return packages or None


def migrate_pypi_pins(root: Path) -> list[str]:
    """
    Upgrade legacy ``pipx:`` keys and ``uvx_args`` options in ``conf.d/*.toml``.

    Rewrites line-leading ``"pipx:<tool>"`` keys to ``"pypi:<tool>"`` and
    converts ``uvx_args = "--with ..."`` inside inline tables to lockable
    ``with = [...]`` arrays. Any ``uvx_args`` containing flags other than
    ``--with`` is left untouched and reported.

    :param root: The repo root.
    :returns: One line per updated or kept item.
    """
    conf_d = root / ".config" / "mise" / "conf.d"
    if not conf_d.is_dir():
        return []
    changes: list[str] = []
    for path in sorted(conf_d.glob("*.toml")):
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        pipx_count = 0

        def _replace_pipx(match: re.Match[str]) -> str:
            nonlocal pipx_count
            pipx_count += 1
            return f'{match.group(1)}"pypi:{match.group(2)}"{match.group(3)}'

        updated = _PIPX_KEY_RE.sub(_replace_pipx, text)
        with_count = 0
        kept_count = 0

        def _replace_uvx(match: re.Match[str]) -> str:
            nonlocal with_count, kept_count
            packages = _parse_with_only(match.group(1))
            if packages is None:
                kept_count += 1
                return match.group(0)
            with_count += 1
            formatted = ", ".join(json.dumps(pkg) for pkg in packages)
            return f"with = [{formatted}]"

        updated = _UVX_ARGS_RE.sub(_replace_uvx, updated)
        if updated != text:
            path.write_text(updated, encoding="utf-8")
        if pipx_count:
            changes.append(f"renamed {pipx_count} pipx: pin(s) to pypi: in {relative}")
        if with_count:
            changes.append(
                f"converted {with_count} uvx_args option(s)"
                f" to with = [...] in {relative}"
            )
        if kept_count:
            changes.append(f"kept uvx_args in {relative}: unrecognized flags")
    return changes


_TAPLO_PIN_RE = re.compile(r'^(\s*)taplo\s*=\s*"[^"]*"([ \t]*(?:#.*)?)$', re.MULTILINE)


def migrate_taplo_to_tombi(root: Path) -> list[str]:
    """
    Replace legacy ``taplo`` pin and config with ``tombi`` when updating.

    Rewrites line-leading ``taplo = "..."`` in ``.config/mise/conf.d/core.toml``
    to ``tombi = "1.11.3"`` and removes an obsolete ``.config/taplo.toml`` if
    present.

    :param root: The repo root.
    :returns: One line per change made.
    """
    changes: list[str] = []
    core = root / ".config" / "mise" / "conf.d" / "core.toml"
    if core.is_file():
        text = core.read_text(encoding="utf-8")
        updated, count = _TAPLO_PIN_RE.subn(r'\1tombi = "1.11.3"\2', text)
        if count:
            core.write_text(updated, encoding="utf-8")
            changes.append(
                "replaced taplo pin with tombi in .config/mise/conf.d/core.toml"
            )
    legacy = root / ".config" / "taplo.toml"
    if legacy.is_file():
        legacy.unlink()
        changes.append("removed obsolete .config/taplo.toml")
    return changes


_ACTIONLINT_PIN_RE = re.compile(
    r'^(\s*)actionlint\s*=\s*"[^"]*"([ \t]*(?:#.*)?)$', re.MULTILINE
)
_TOMBI_PIN_RE = re.compile(r'^(\s*tombi\s*=\s*"[^"]*"[ \t]*(?:#.*)?\n?)', re.MULTILINE)


def migrate_v07_tools(root: Path) -> list[str]:
    """
    Bring ``.config/mise/conf.d/core.toml`` tool pins up to v0.7.0.

    Replaces legacy ``actionlint`` pins with ``jactionlint = "2.6.0"``, removes
    obsolete ``.config/actionlint.yaml``, adds ``"aqua:oxc-project/oxc/oxfmt"``
    when missing, and lifts ``PIN_FLOORS`` (``uv``, ``gh-aw``) when older.

    :param root: The repo root.
    :returns: One line per change made.
    """
    changes: list[str] = []
    core = root / ".config" / "mise" / "conf.d" / "core.toml"
    if core.is_file():
        text = core.read_text(encoding="utf-8")
        updated, count = _ACTIONLINT_PIN_RE.subn(r'\1jactionlint = "2.6.0"\2', text)
        if count:
            changes.append(
                "replaced actionlint pin with jactionlint in "
                ".config/mise/conf.d/core.toml"
            )
        if '"aqua:oxc-project/oxc/oxfmt"' not in updated and "[tools]" in updated:
            oxfmt_line = '"aqua:oxc-project/oxc/oxfmt" = "0.80.0"\n'
            if _TOMBI_PIN_RE.search(updated):
                updated = _TOMBI_PIN_RE.sub(
                    lambda m: (
                        m.group(1)
                        + ("\n" if not m.group(1).endswith("\n") else "")
                        + oxfmt_line
                    ),
                    updated,
                    count=1,
                )
            else:
                updated = updated.replace("[tools]\n", f"[tools]\n{oxfmt_line}", 1)
            changes.append(
                'added "aqua:oxc-project/oxc/oxfmt" = "0.80.0" to '
                ".config/mise/conf.d/core.toml"
            )
        if updated != text:
            core.write_text(updated, encoding="utf-8")
    old_actionlint = root / ".config" / "actionlint.yaml"
    if old_actionlint.is_file():
        old_actionlint.unlink()
        changes.append("removed obsolete .config/actionlint.yaml")
    changes += raise_pins(root)
    return changes


def _same(first: Path, second: Path) -> bool:
    return first.read_bytes() == second.read_bytes()
