# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-apache2.0 project
# Managed by markurtz/template (version in .copier-answers.yml) — local edits are kept by copier update but may conflict

"""
Agent hook: run ``mise run check:fast`` before an agent stops (check_before_stop).

Providers call this when the agent is about to finish, with a JSON event on
stdin. When the checks fail, the agent is sent back to fix them:

- Claude reads exit code 2 and the reason on stderr.
- Cursor (``--cursor``) reads a ``followup_message`` printed as JSON on stdout.
- Antigravity (``--antigravity``) reads ``{"decision": "continue", "reason": ...}``
  on stdout.

A check the agent cannot fix must never loop. A Claude event with
``stop_hook_active`` set lets the agent stop, and Cursor bounds its own
follow-ups. Antigravity sends no such signal, so the hook counts the failed
stops in a file in the git folder (:data:`COUNTER`) and lets the agent stop
after :data:`MAX_RETRIES`; passing checks reset the count.
Standard library only.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Annotated, Any

__all__ = ["BLOCK", "COUNTER", "MAX_RETRIES", "TAIL", "main"]

BLOCK: Annotated[int, "Exit code that tells Claude to keep working."] = 2
TAIL: Annotated[int, "How many characters of check output the agent is shown."] = 4000
MAX_RETRIES: Annotated[int, "Times in a row an Antigravity agent is sent back."] = 2
COUNTER: Annotated[Path, "Where the failed-stop count for Antigravity is kept."] = (
    Path(".git") / "check-before-stop.count"
)


def main(argv: list[str]) -> int:
    """
    Run the fast checks and send the agent back when they fail.

    :param argv: Command-line arguments after the program name; ``--cursor``
        or ``--antigravity`` selects that provider's reply format.
    :returns: 0 to let the agent stop, :data:`BLOCK` to send it back.
    """
    event: Any = {}
    if not sys.stdin.isatty():
        try:
            event = json.loads(sys.stdin.read() or "{}")
        except json.JSONDecodeError:
            event = {}
    if not isinstance(event, dict):
        event = {}
    if event.get("stop_hook_active"):
        return 0
    result = subprocess.run(
        ["mise", "run", "--quiet", "check:fast"],
        capture_output=True,
        text=True,
        check=False,
    )
    if not result.returncode:
        COUNTER.unlink(missing_ok=True)
        return 0
    reason = (
        "`mise run check:fast` failed. Fix these problems, then finish:\n"
        + (result.stdout + result.stderr)[-TAIL:]
    )
    if "--cursor" in argv:
        sys.stdout.write(json.dumps({"followup_message": reason}) + "\n")
        return 0
    if "--antigravity" in argv:
        if _failed_stops() > MAX_RETRIES:
            COUNTER.unlink(missing_ok=True)
            return 0
        sys.stdout.write(json.dumps({"decision": "continue", "reason": reason}) + "\n")
        return 0
    sys.stderr.write(reason)
    return BLOCK


def _failed_stops() -> int:
    """Count one more failed stop and return the count (1 without a git folder)."""
    if not COUNTER.parent.is_dir():
        return 1
    try:
        count = int(COUNTER.read_text(encoding="utf-8")) + 1
    except (OSError, ValueError):
        count = 1
    COUNTER.write_text(str(count), encoding="utf-8")
    return count


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
