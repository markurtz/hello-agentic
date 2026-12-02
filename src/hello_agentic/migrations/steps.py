# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
Migration steps: idempotent changes to a rendered or adopted repo.

copier runs these during ``copier update`` through ``run.py`` (see the
``_migrations`` list in ``copier.yml``), and ``hello-agentic:adopt`` calls them while
it adopts an existing repo. Every step is safe to run twice, works from the
repo root and returns one line per change it made, so callers can log them.

This module uses only the standard library: copier runs it with its own Python,
which has none of the generator's dependencies.

Example:
    .. code-block:: python

        from pathlib import Path

        from hello_agentic.migrations import steps

        for line in steps.raise_pin(Path("."), "core", "uv", "0.13.9"):
            print(line)
"""

from __future__ import annotations

import json
import re
import shlex
import shutil
import tomllib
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


_TOOLS_HEADER_RE = re.compile(
    r"^([ \t]*\[tools\][ \t]*(?:#[^\r\n]*)?)(\r?\n|\Z)", re.MULTILINE
)
_SECTION_HEADER_RE = re.compile(
    r"^[ \t]*\[[^\]\r\n]+\][ \t]*(?:#[^\r\n]*)?(?:\r?\n|\Z)", re.MULTILINE
)


def _tools_span(text: str, *, allow_headerless: bool = False) -> tuple[int, int] | None:
    """Return ``(start, end)`` slice bounds of the ``[tools]`` section."""
    header = _TOOLS_HEADER_RE.search(text)
    if header is not None:
        start = header.end()
        next_header = _SECTION_HEADER_RE.search(text, start)
        end = next_header.start() if next_header is not None else len(text)
        return start, end
    if allow_headerless and _SECTION_HEADER_RE.search(text) is None:
        return 0, len(text)
    return None


def _newline(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


def _has_tool_key(text: str, key: str) -> bool:
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        span = _tools_span(text)
        if span is None:
            return False
        escaped = re.escape(key)
        bare = f"|{escaped}" if re.fullmatch(r"[A-Za-z0-9_-]+", key) else ""
        pattern = re.compile(
            rf'^[ \t]*(?:"{escaped}"|\'{escaped}\'{bare})[ \t]*=', re.MULTILINE
        )
        return pattern.search(text, span[0], span[1]) is not None
    tools = data.get("tools")
    return isinstance(tools, dict) and key in tools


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
    text = path.read_bytes().decode("utf-8")
    span = _tools_span(text, allow_headerless=True)
    if span is None:
        return []
    key = re.escape(tool) if re.fullmatch(r"[A-Za-z0-9_-]+", tool) else None
    escaped = re.escape(tool)
    names = [f'"{escaped}"', f"'{escaped}'", *([key] if key else [])]
    pattern = re.compile(
        rf"^(?P<lead>[ \t]*(?:{'|'.join(names)})[ \t]*=[ \t]*"
        rf'(?:\{{[^}}\r\n]*?\bversion[ \t]*=[ \t]*)?")(?P<version>[^"\r\n]+)"',
        re.MULTILINE,
    )
    match = pattern.search(text, span[0], span[1])
    if match is None:
        return []
    current = parse_version(match["version"])
    floor = parse_version(minimum)
    if current is None or floor is None or current >= floor:
        return []
    updated = f"{text[: match.start('version')]}{minimum}{text[match.end('version') :]}"
    path.write_bytes(updated.encode("utf-8"))
    change = f"raised {tool} in {path.relative_to(root).as_posix()}"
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
        src_rel = entry.relative_to(root).as_posix()
        dst_rel = destination.relative_to(root).as_posix()
        if not destination.exists():
            shutil.move(str(entry), str(destination))
            changes.append(f"moved {src_rel} to {dst_rel}")
        elif entry.is_dir() and destination.is_dir():
            changes += _merge(entry, destination, root)
            if not any(entry.iterdir()):
                entry.rmdir()
        elif entry.is_file() and destination.is_file() and _same(entry, destination):
            entry.unlink()
            changes.append(f"removed {src_rel}, identical to {dst_rel}")
        else:
            changes.append(f"kept {src_rel}: {dst_rel} already exists")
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


_TAPLO_PIN_RE = re.compile(
    r'^([ \t]*)(?:"taplo"|\'taplo\'|taplo)[ \t]*=[ \t]*'
    r'(?:"[^"\r\n]*"|\'[^\'\r\n]*\')([ \t]*(?:#[^\r\n]*)?\r?)$',
    re.MULTILINE,
)
_TAPLO_TABLE_RE = re.compile(
    r'^([ \t]*)(?:"taplo"|\'taplo\'|taplo)([ \t]*=[ \t]*\{[^}\r\n]*?\bversion'
    r'[ \t]*=[ \t]*)(?:"[^"\r\n]*"|\'[^\'\r\n]*\')'
    r"([^}\r\n]*\}[ \t]*(?:#[^\r\n]*)?\r?)$",
    re.MULTILINE,
)


def _rename_pin(
    text: str,
    plain_re: re.Pattern[str],
    table_re: re.Pattern[str],
    new: str,
    version: str,
) -> tuple[str, int]:
    span = _tools_span(text, allow_headerless=True)
    if span is None:
        return text, 0
    prefix, body, suffix = text[: span[0]], text[span[0] : span[1]], text[span[1] :]
    updated, count = plain_re.subn(rf'\1{new} = "{version}"\2', body)
    if count == 0:
        updated, count = table_re.subn(rf'\1{new}\2"{version}"\3', body)
    return prefix + updated + suffix, count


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
        text = core.read_bytes().decode("utf-8")
        updated, count = _rename_pin(
            text, _TAPLO_PIN_RE, _TAPLO_TABLE_RE, "tombi", "1.11.3"
        )
        if count:
            core.write_bytes(updated.encode("utf-8"))
            changes.append(
                "replaced taplo pin with tombi in .config/mise/conf.d/core.toml"
            )
    legacy = root / ".config" / "taplo.toml"
    if legacy.is_file():
        legacy.unlink()
        changes.append("removed obsolete .config/taplo.toml")
    return changes


_ACTIONLINT_PIN_RE = re.compile(
    r'^([ \t]*)(?:"actionlint"|\'actionlint\'|actionlint)[ \t]*=[ \t]*'
    r'(?:"[^"\r\n]*"|\'[^\'\r\n]*\')([ \t]*(?:#[^\r\n]*)?\r?)$',
    re.MULTILINE,
)
_ACTIONLINT_TABLE_RE = re.compile(
    r'^([ \t]*)(?:"actionlint"|\'actionlint\'|actionlint)'
    r"([ \t]*=[ \t]*\{[^}\r\n]*?\bversion[ \t]*=[ \t]*)"
    r'(?:"[^"\r\n]*"|\'[^\'\r\n]*\')([^}\r\n]*\}[ \t]*(?:#[^\r\n]*)?\r?)$',
    re.MULTILINE,
)
_TOMBI_PIN_RE = re.compile(
    r'^([ \t]*(?:"tombi"|\'tombi\'|tombi)[ \t]*=[ \t]*'
    r'(?:"[^"\r\n]*"|\'[^\'\r\n]*\'|\{[^}\r\n]*\})[ \t]*(?:#[^\r\n]*)?(?:\r?\n|\Z))',
    re.MULTILINE,
)
_REUSE_PLAIN_RE = re.compile(
    r'^([ \t]*(?:"pypi:reuse"|\'pypi:reuse\')[ \t]*=[ \t]*)'
    r'(?:"([^"\r\n]*)"|\'([^\'\r\n]*)\')([ \t]*(?:#[^\r\n]*)?\r?)$',
    re.MULTILINE,
)
_REUSE_TABLE_RE = re.compile(
    r'^([ \t]*(?:"pypi:reuse"|\'pypi:reuse\')[ \t]*=[ \t]*\{)'
    r"([^}\r\n]*)(\}[ \t]*(?:#[^\r\n]*)?\r?)$",
    re.MULTILINE,
)
_WITH_ARRAY_RE = re.compile(
    r"(\bwith[ \t]*=[ \t]*\[)"
    r'((?:"[^"\\\r\n]*(?:\\.[^"\\\r\n]*)*"|\'[^\'\r\n]*\'|[^\]"\'\r\n])*)'
    r"(\])"
)
_CHARSET_NORMALIZER_REQ_RE = re.compile(
    r"^\s*charset[-_.]+normalizer(?:\s*(?:$|[\[<>=!~;@]))",
    re.IGNORECASE,
)


def _is_charset_normalizer_req(spec: object) -> bool:
    return isinstance(spec, str) and _CHARSET_NORMALIZER_REQ_RE.match(spec) is not None


def _insert_in_tools(
    text: str, line: str, *, after: re.Pattern[str] | None = None
) -> tuple[str, int]:
    nl = _newline(text)
    entry = f"{line}{nl}"
    if after is not None:
        span = _tools_span(text)
        if span is not None:
            body = text[span[0] : span[1]]
            updated_body, count = after.subn(
                lambda m: (
                    m.group(1)
                    + ("" if m.group(1).endswith(("\n", "\r")) else nl)
                    + entry
                ),
                body,
                count=1,
            )
            if count:
                return text[: span[0]] + updated_body + text[span[1] :], count
    return _TOOLS_HEADER_RE.subn(
        lambda m: f"{m.group(1)}{m.group(2) or nl}{entry}", text, count=1
    )


def _upgrade_reuse_pin(text: str) -> tuple[str, int]:
    span = _tools_span(text)
    if span is None:
        return text, 0
    try:
        reuse_val = (tomllib.loads(text).get("tools") or {}).get("pypi:reuse")
    except tomllib.TOMLDecodeError:
        reuse_val = None
    with_val = reuse_val.get("with") if isinstance(reuse_val, dict) else None
    if isinstance(with_val, list) and any(
        _is_charset_normalizer_req(item) for item in with_val
    ):
        return text, 0
    prefix, body, suffix = text[: span[0]], text[span[0] : span[1]], text[span[1] :]
    updated, count = _REUSE_PLAIN_RE.subn(
        lambda m: (
            f"{m.group(1)}{{ version = {json.dumps(m.group(2) or m.group(3) or '')}, "
            f'with = ["charset-normalizer"] }}{m.group(4)}'
        ),
        body,
        count=1,
    )
    if count == 0:
        updated, _ = _REUSE_TABLE_RE.subn(_upgrade_reuse_table, body, count=1)
    return prefix + updated + suffix, int(updated != body)


def _upgrade_reuse_table(match: re.Match[str]) -> str:
    inner = match.group(2)
    with_match = _WITH_ARRAY_RE.search(inner)
    if with_match is not None:
        raw_items = with_match.group(2)
        try:
            parsed = tomllib.loads(f"w = [{raw_items}]")["w"]
        except tomllib.TOMLDecodeError:
            parsed = [
                item.strip().strip("\"'")
                for item in raw_items.split(",")
                if item.strip()
            ]
        if isinstance(parsed, list) and any(
            _is_charset_normalizer_req(item) for item in parsed
        ):
            return match.group(0)
        existing = raw_items.strip().rstrip(",").strip()
        items = (
            f'{existing}, "charset-normalizer"' if existing else '"charset-normalizer"'
        )
        new_inner = inner[: with_match.start(2)] + items + inner[with_match.end(2) :]
        return f"{match.group(1)}{new_inner}{match.group(3)}"
    trimmed = inner.rstrip()
    trailing = inner[len(trimmed) :] or " "
    comma = "," if trimmed and not trimmed.endswith(",") else ""
    return (
        f'{match.group(1)}{trimmed}{comma} with = ["charset-normalizer"]{trailing}'
        f"{match.group(3)}"
    )


def _migrate_v07_core(conf_d: Path) -> list[str]:
    core = conf_d / "core.toml"
    if not core.is_file():
        return []
    changes: list[str] = []
    text = core.read_bytes().decode("utf-8")
    updated, count = _rename_pin(
        text, _ACTIONLINT_PIN_RE, _ACTIONLINT_TABLE_RE, "jactionlint", "2.6.0"
    )
    if count:
        changes.append(
            "replaced actionlint pin with jactionlint in .config/mise/conf.d/core.toml"
        )
    if not _has_tool_key(updated, "aqua:oxc-project/oxc/oxfmt"):
        updated, count = _insert_in_tools(
            updated, '"aqua:oxc-project/oxc/oxfmt" = "0.80.0"', after=_TOMBI_PIN_RE
        )
        if count:
            changes.append(
                'added "aqua:oxc-project/oxc/oxfmt" = "0.80.0" to '
                ".config/mise/conf.d/core.toml"
            )
    needs_diff_cover = any(
        (conf_d / f"{block}.toml").is_file() for block in ("rust", "web", "contract")
    )
    if needs_diff_cover and not _has_tool_key(updated, "pypi:diff-cover"):
        updated, count = _insert_in_tools(updated, '"pypi:diff-cover" = "11.0.4"')
        if count:
            changes.append(
                'added "pypi:diff-cover" = "11.0.4" to .config/mise/conf.d/core.toml'
            )
    if _has_tool_key(updated, "pypi:reuse"):
        prev = updated
        updated, count = _upgrade_reuse_pin(updated)
        if count and updated != prev:
            changes.append(
                'added "charset-normalizer" extra to "pypi:reuse" in '
                ".config/mise/conf.d/core.toml"
            )
    if updated != text:
        core.write_bytes(updated.encode("utf-8"))
    return changes


def _migrate_v07_node(conf_d: Path) -> list[str]:
    node = conf_d / "node.toml"
    if not node.is_file():
        return []
    text = node.read_bytes().decode("utf-8")
    if _has_tool_key(text, "aqua:oxc-project/oxc/oxlint"):
        return []
    updated, count = _insert_in_tools(text, '"aqua:oxc-project/oxc/oxlint" = "1.95.0"')
    if not count:
        return []
    node.write_bytes(updated.encode("utf-8"))
    return [
        (
            'added "aqua:oxc-project/oxc/oxlint" = "1.95.0" to '
            ".config/mise/conf.d/node.toml"
        )
    ]


def _migrate_v07_cli(conf_d: Path) -> list[str]:
    cli = conf_d / "cli.toml"
    if not cli.is_file():
        return []
    changes: list[str] = []
    text = cli.read_bytes().decode("utf-8")
    updated = text
    for key, line in (
        (
            "github:rust-cross/cargo-zigbuild",
            '"github:rust-cross/cargo-zigbuild" = "0.24.1"',
        ),
        ("zig", 'zig = "0.17.1"'),
    ):
        if _has_tool_key(updated, key):
            continue
        updated, count = _insert_in_tools(updated, line)
        if count:
            changes.append(f"added {line} to .config/mise/conf.d/cli.toml")
    if updated != text:
        cli.write_bytes(updated.encode("utf-8"))
    return changes


def migrate_v07_tools(root: Path) -> list[str]:
    """
    Bring ``.config/mise/conf.d/*.toml`` tool pins up to v0.7.0.

    Replaces legacy ``actionlint`` pins with ``jactionlint = "2.6.0"``, removes
    obsolete ``.config/actionlint.yaml``, adds ``oxfmt``, ``oxlint``, ``zig``,
    ``cargo-zigbuild`` and ``diff-cover`` when missing, upgrades ``pypi:reuse``
    to include ``charset-normalizer``, and lifts ``PIN_FLOORS`` when older.

    :param root: The repo root.
    :returns: One line per change made.
    """
    conf_d = root / ".config" / "mise" / "conf.d"
    changes = [
        *_migrate_v07_core(conf_d),
        *_migrate_v07_node(conf_d),
        *_migrate_v07_cli(conf_d),
    ]
    old_actionlint = root / ".config" / "actionlint.yaml"
    if old_actionlint.is_file():
        old_actionlint.unlink()
        changes.append("removed obsolete .config/actionlint.yaml")
    changes += raise_pins(root)
    return changes


def _same(first: Path, second: Path) -> bool:
    return first.read_bytes() == second.read_bytes()
