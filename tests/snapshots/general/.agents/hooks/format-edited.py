# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-apache2.0 project
# Managed by markurtz/template (version in .copier-answers.yml) — local edits are kept by copier update but may conflict

"""
Agent hook: format the file an agent just edited (format_on_edit).

Providers call this after a file edit with a JSON event on stdin. The edited
path is read from the first key that holds one (Claude: ``tool_input.file_path``;
Antigravity: ``toolCall.args.TargetFile``; Cursor: ``file_path``), or from the command-line arguments, and passed to
``mise run format``, which runs only the formatter for that file's type.

The hook never blocks the agent: formatting problems are reported on stderr
and the exit code is always 0. Standard library only.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Annotated, Any

__all__ = ["PATH_KEYS", "edited_paths", "main"]

PATH_KEYS: Annotated[
    tuple[tuple[str, ...], ...],
    "Where each provider's hook event keeps the edited file's path.",
] = (
    ("tool_input", "file_path"),
    ("tool_input", "path"),
    ("toolCall", "args", "TargetFile"),
    ("file_path",),
    ("path",),
)


def main(argv: list[str]) -> int:
    """
    Format the edited files named by the hook event or the arguments.

    :param argv: Command-line arguments after the program name.
    :returns: Always 0, so the agent keeps going.
    """
    event: Any = {}
    if not sys.stdin.isatty():
        try:
            event = json.loads(sys.stdin.read() or "{}")
        except json.JSONDecodeError:
            event = {}
    paths = edited_paths(event, argv)
    if paths:
        result = subprocess.run(
            ["mise", "run", "--quiet", "format", *paths],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode:
            sys.stderr.write(result.stdout + result.stderr)
    return 0


def edited_paths(event: Any, argv: list[str]) -> list[str]:
    """
    Collect the existing files an edit touched, relative to the repo root.

    :param event: The decoded hook event.
    :param argv: Paths given on the command line.
    :returns: Paths that exist and lie inside the current folder.
    """
    candidates = list(argv)
    for keys in PATH_KEYS:
        value = event
        for key in keys:
            value = value.get(key) if isinstance(value, dict) else None
        if isinstance(value, str):
            candidates.append(value)
    root = Path.cwd().resolve()
    found: list[str] = []
    for candidate in candidates:
        path = (root / candidate).resolve()
        if path.is_file() and path.is_relative_to(root):
            relative = str(path.relative_to(root))
            if relative not in found:
                found.append(relative)
    return found


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
