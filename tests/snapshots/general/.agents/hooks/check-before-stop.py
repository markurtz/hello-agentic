# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-apache2.0 project
# Managed by markurtz/template (version in .copier-answers.yml) — local edits are kept by copier update but may conflict

"""
Agent hook: run ``mise run check:fast`` when an agent stops, and report (check_before_stop).

Providers call this when the agent is about to finish, with a JSON event on
stdin. The hook is advisory: it never sends the agent back, because a check
the agent cannot fix would loop. When the checks fail it shows the output:

- Claude and Codex read ``{"systemMessage": ...}`` on stdout.
- Cursor (``--cursor``) and Gemini read the message on stderr.
- Antigravity (``--antigravity``) reads ``{"decision": "stop", "reason": ...}``
  on stdout.

The checks run only when the agent finished its turn normally: a cancelled or
failed run (Cursor ``status``, Antigravity ``terminationReason``) stops at once.
The exit code is always 0. The checks run at the repo root, whatever folder
the provider started the hook in. Standard library only.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Annotated, Any

__all__ = ["SKIP_REASONS", "TAIL", "main"]

TAIL: Annotated[int, "How many characters of check output the agent is shown."] = 4000
SKIP_REASONS: Annotated[
    frozenset[str],
    "Cursor statuses and Antigravity termination reasons that skip the checks.",
] = frozenset(
    {"aborted", "error", "max_steps_exceeded", "canceled", "cancelled", "user_canceled"}
)


def main(argv: list[str]) -> int:
    """
    Run the fast checks and report a failure without blocking the stop.

    :param argv: Command-line arguments after the program name; ``--cursor``
        or ``--antigravity`` selects that provider's reply format.
    :returns: Always 0.
    """
    event: Any = {}
    if not sys.stdin.isatty():
        try:
            event = json.loads(sys.stdin.read() or "{}")
        except json.JSONDecodeError:
            event = {}
    if not isinstance(event, dict):
        event = {}
    antigravity = "--antigravity" in argv
    reason = ""
    if not (event.get("stop_hook_active") or _interrupted(event)):
        result = subprocess.run(
            ["mise", "run", "--quiet", "check:fast"],
            cwd=_root(),
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode:
            reason = (
                "`mise run check:fast` failed; fix these before you commit:\n"
                + (result.stdout + result.stderr)[-TAIL:]
            )
    if antigravity:
        reply: dict[str, str] = {"decision": "stop"}
        if reason:
            reply["reason"] = reason
        sys.stdout.write(json.dumps(reply) + "\n")
    elif reason and "--cursor" in argv:
        sys.stderr.write(reason)
    elif reason:
        sys.stdout.write(json.dumps({"systemMessage": reason}) + "\n")
    return 0


def _interrupted(event: dict[str, Any]) -> bool:
    """Tell whether the run was cancelled or failed, so there is nothing to check."""
    for key in ("status", "terminationReason"):
        value = event.get(key)
        if isinstance(value, str) and value.lower() in SKIP_REASONS:
            return True
    return False


def _root() -> Path:
    """Return the repo's top folder, or the current folder outside git."""
    result = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=False,
    )
    top = result.stdout.strip()
    return Path(top) if result.returncode == 0 and top else Path.cwd()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
