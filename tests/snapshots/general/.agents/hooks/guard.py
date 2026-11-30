# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-apache2.0 project
# Managed by markurtz/template (version in .copier-answers.yml) — local edits are kept by copier update but may conflict

"""
Agent hook: block agent writes to protected paths before they happen (guard).

Providers call this before a tool runs, with a JSON event on stdin. The paths
the tool would write are read from the event: ``file_path``, ``path`` and the
like in the tool's input (Claude, Codex, Gemini, Cursor, Antigravity), the
``toolArgs`` JSON string (Copilot) and the file headers of an ``apply_patch``
patch (Codex). A path that matches ``[protected] paths`` in
``.config/agents.toml`` or a mise config file is refused:

- Claude, Codex and Gemini read exit code 2 and the reason on stderr.
- Antigravity (``--antigravity``) reads ``{"decision": "deny", "reason": ...}``
  on stdout (exit code 0).
- Copilot (``--copilot``) reads ``{"permissionDecision": "deny", ...}`` on stdout.
- Cursor (``--cursor``) reads ``{"permission": "deny", ...}`` on stdout, and
  exit code 2.

Only tools whose name says they write (edit, write, create, replace, patch,
delete, move) are checked, since Codex and Copilot call the hook for every tool.
Tools that write no file, and events this hook cannot read, are let through:
the deny rules in each provider's settings and CI's needs-human label remain.
Standard library only.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Annotated, Any

__all__ = [
    "BLOCK",
    "MAX_DEPTH",
    "MISE_CONFIG",
    "PATH_KEYS",
    "WRITERS",
    "blocked",
    "main",
    "matches",
    "writes",
    "written_paths",
]

BLOCK: Annotated[int, "Exit code that refuses the tool call."] = 2
MAX_DEPTH: Annotated[int, "How deep into the event the path search goes."] = 6
PATH_KEYS: Annotated[
    frozenset[str],
    "Keys of a tool's input that name a file it writes.",
] = frozenset(
    {
        "file_path",
        "path",
        "filePath",
        "notebook_path",
        "target_file",
        "TargetFile",
        "AbsolutePath",
        "Path",
        "filename",
        "destination",
        "new_path",
        "dest",
        "old_path",
        "source",
    }
)
MISE_CONFIG: Annotated[
    tuple[str, ...],
    "Every file mise reads config or tasks from, at any depth: agents may run "
    "tasks, so they never edit what a task runs.",
] = (
    "**/mise.toml",
    "**/mise.*.toml",
    "**/.mise.toml",
    "**/.mise.*.toml",
    "**/.config/mise.toml",
    "**/.config/mise.*.toml",
    "**/.config/mise/**",
    "**/.mise/**",
    "**/mise/**",
    "**/mise-tasks/**",
    "**/.mise-tasks/**",
    "**/.tool-versions",
)
WRITERS: Annotated[
    tuple[str, ...],
    "Words in a tool's name that mark it as one that writes files.",
] = ("edit", "write", "create", "replace", "patch", "delete", "move", "rename")
PATCH_FILE: Annotated[
    re.Pattern[str],
    "A file header of an apply_patch patch.",
] = re.compile(
    r"^\*\*\* (?:Add|Update|Delete) File: (.+)$|^\*\*\* Move to: (.+)$", re.MULTILINE
)


def main(argv: list[str]) -> int:
    """
    Refuse the tool call when it would write a protected path.

    :param argv: Command-line arguments after the program name.
    :returns: 0 to allow, :data:`BLOCK` to refuse.
    """
    event: Any = {}
    if not sys.stdin.isatty():
        try:
            event = json.loads(sys.stdin.read() or "{}")
        except json.JSONDecodeError:
            event = {}
    if not writes(event):
        return 0
    root = _root(event)
    try:
        globs = _protected(root)
    except RuntimeError as error:
        return _deny(
            argv, f"{error}; refusing write until .config/agents.toml is valid."
        )
    hits = blocked(written_paths(event), root, globs, base=_cwd(event))
    if not hits:
        return 0
    reason = (
        f"{', '.join(hits)} is protected (.config/agents.toml [protected]): a maintainer changes it. "
        "Stop and say what change is needed instead."
    )
    return _deny(argv, reason)


def _deny(argv: list[str], reason: str) -> int:
    """Emit the provider-appropriate deny response and return its exit code."""
    if "--antigravity" in argv:
        sys.stdout.write(json.dumps({"decision": "deny", "reason": reason}) + "\n")
        return 0
    if "--copilot" in argv:
        sys.stdout.write(
            json.dumps(
                {"permissionDecision": "deny", "permissionDecisionReason": reason}
            )
            + "\n"
        )
        return 0
    if "--cursor" in argv:
        sys.stdout.write(
            json.dumps(
                {"permission": "deny", "user_message": reason, "agent_message": reason}
            )
            + "\n"
        )
    sys.stderr.write(reason + "\n")
    return BLOCK


def writes(event: Any) -> bool:
    """
    Tell whether the event's tool may write files.

    :param event: The decoded hook event.
    :returns: True when the tool's name marks it as a writer, or the event names no tool.
    """
    if not isinstance(event, dict):
        return False
    names = [event.get(key) for key in ("tool_name", "toolName")]
    call = event.get("toolCall")
    if isinstance(call, dict):
        names.append(call.get("name"))
    names = [name.lower() for name in names if isinstance(name, str) and name]
    return not names or any(word in name for name in names for word in WRITERS)


def written_paths(event: Any) -> list[str]:
    """
    Collect every path a tool call names, from any provider's event shape.

    :param event: The decoded hook event.
    :returns: The paths as given, absolute or relative.
    """
    found: list[str] = []

    def walk(value: Any, depth: int = 0) -> None:
        if depth > MAX_DEPTH:
            return
        if isinstance(value, dict):
            for key, item in value.items():
                if key in PATH_KEYS and isinstance(item, str) and item:
                    found.append(item)
                elif key == "toolArgs" and isinstance(item, str):
                    with contextlib.suppress(json.JSONDecodeError):
                        walk(json.loads(item), depth + 1)
                elif isinstance(item, str) and "*** Begin Patch" in item:
                    found.extend(a or b for a, b in PATCH_FILE.findall(item))
                else:
                    walk(item, depth + 1)
        elif isinstance(value, list):
            for item in value:
                walk(item, depth + 1)

    walk(event)
    return list(dict.fromkeys(path.strip() for path in found if path.strip()))


def blocked(
    paths: list[str], root: Path, globs: list[str], base: Path | None = None
) -> list[str]:
    """
    List the paths inside the repo that match a protected glob.

    :param paths: Paths from the event.
    :param root: The repo root.
    :param globs: Protected globs, relative to the root.
    :param base: The folder relative paths start from (the agent's working
        folder); defaults to the root.
    :returns: The matching paths, relative to the root.
    """
    hits = []
    for raw in paths:
        path = Path(raw) if Path(raw).is_absolute() else (base or root) / raw
        try:
            relative = path.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            continue
        if any(matches(relative, glob) for glob in globs) and relative not in hits:
            hits.append(relative)
    return hits


def matches(path: str, glob: str) -> bool:
    """
    Match a root-relative path against a protected glob.

    ``**`` spans folders, ``*`` and ``?`` stay inside one; a glob without a
    folder part still matches only at the root. Matching ignores case: macOS and
    Windows file systems do, so ``MISE.TOML`` is the same file as ``mise.toml``.

    :param path: A forward-slash path relative to the root.
    :param glob: The glob, as written in ``[protected]``.
    :returns: Whether the path is protected by it.
    """
    pattern = ""
    index = 0
    while index < len(glob):
        if glob.startswith("**/", index):
            pattern += "(?:.*/)?"
            index += 3
        elif glob.startswith("**", index):
            pattern += ".*"
            index += 2
        elif glob[index] == "*":
            pattern += "[^/]*"
            index += 1
        elif glob[index] == "?":
            pattern += "[^/]"
            index += 1
        else:
            pattern += re.escape(glob[index])
            index += 1
    return re.fullmatch(pattern, path, re.IGNORECASE) is not None


def _protected(root: Path) -> list[str]:
    """Return the protected globs: ``[protected] paths`` plus the mise config files."""
    config_path = root / ".config/agents.toml"
    try:
        text = config_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        if config_path.is_symlink():
            raise RuntimeError(
                "cannot read .config/agents.toml: broken symlink"
            ) from None
        return list(MISE_CONFIG)
    except OSError as error:
        raise RuntimeError(f"cannot read .config/agents.toml: {error}") from error
    try:
        config = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise RuntimeError(f"cannot parse .config/agents.toml: {error}") from error
    return [*config.get("protected", {}).get("paths", []), *MISE_CONFIG]


def _cwd(event: Any) -> Path:
    """Return the folder the agent works in: the event's ``cwd`` or the current folder."""
    value = event.get("cwd") if isinstance(event, dict) else None
    if isinstance(value, str) and value and Path(value).is_dir():
        return Path(value)
    return Path.cwd()


def _root(event: Any) -> Path:
    """Return the repo the agent works in: the event's ``cwd`` or the current folder, at its git top level."""
    start = Path.cwd()
    for value in (
        os.environ.get("CLAUDE_PROJECT_DIR"),
        event.get("cwd") if isinstance(event, dict) else None,
    ):
        if isinstance(value, str) and value and Path(value).is_dir():
            start = Path(value)
            break
    result = subprocess.run(
        ["git", "-C", str(start), "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=False,
    )
    top = result.stdout.strip()
    return Path(top) if result.returncode == 0 and top else start


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
