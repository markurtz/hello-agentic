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

The checks run only when the agent finished its turn normally: a cancelled or
failed run (Cursor ``status``, Antigravity ``terminationReason``) stops at once.
A check the agent cannot fix must never loop. A Claude event with
``stop_hook_active`` set lets the agent stop, and Cursor bounds its own
follow-ups. Antigravity sends no such signal, so the hook counts the failed
stops in a file in the git folder (:data:`COUNTER`, inside the main ``.git``
folder, also from a worktree) and lets the agent stop after
:data:`MAX_RETRIES`; passing checks reset the count. The checks run at the
repo root, whatever folder the provider started the hook in.
Standard library only.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Annotated, Any

__all__ = ["BLOCK", "COUNTER", "MAX_RETRIES", "SKIP_REASONS", "TAIL", "main"]

BLOCK: Annotated[int, "Exit code that tells Claude to keep working."] = 2
TAIL: Annotated[int, "How many characters of check output the agent is shown."] = 4000
MAX_RETRIES: Annotated[int, "Times in a row an Antigravity agent is sent back."] = 2
COUNTER: Annotated[
    str, "File in the git folder that keeps Antigravity's failed-stop count."
] = "check-before-stop.count"
SKIP_REASONS: Annotated[
    frozenset[str],
    "Cursor statuses and Antigravity termination reasons that skip the checks.",
] = frozenset(
    {"aborted", "error", "max_steps_exceeded", "canceled", "cancelled", "user_canceled"}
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
    antigravity = "--antigravity" in argv
    if event.get("stop_hook_active") or _interrupted(event):
        return _allow(antigravity)
    root = _git(Path.cwd(), "--show-toplevel")
    counter = _git(root or Path.cwd(), "--git-common-dir")
    counter_file = (counter / COUNTER) if counter else None
    result = subprocess.run(
        ["mise", "run", "--quiet", "check:fast"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if not result.returncode:
        if counter_file:
            counter_file.unlink(missing_ok=True)
        return _allow(antigravity)
    reason = (
        "`mise run check:fast` failed. Fix these problems, then finish:\n"
        + (result.stdout + result.stderr)[-TAIL:]
    )
    if "--cursor" in argv:
        sys.stdout.write(json.dumps({"followup_message": reason}) + "\n")
        return 0
    if antigravity:
        if _failed_stops(counter_file) > MAX_RETRIES:
            if counter_file:
                counter_file.unlink(missing_ok=True)
            return _allow(antigravity)
        sys.stdout.write(json.dumps({"decision": "continue", "reason": reason}) + "\n")
        return 0
    sys.stderr.write(reason)
    return BLOCK


def _interrupted(event: dict[str, Any]) -> bool:
    """Tell whether the run was cancelled or failed, so there is nothing to check."""
    for key in ("status", "terminationReason"):
        value = event.get(key)
        if isinstance(value, str) and value.lower() in SKIP_REASONS:
            return True
    return False


def _allow(antigravity: bool) -> int:
    """Let the agent stop; Antigravity reads its reply as JSON on stdout."""
    if antigravity:
        sys.stdout.write(json.dumps({"decision": "stop"}) + "\n")
    return 0


def _git(start: Path, flag: str) -> Path | None:
    """
    Ask git for a folder (``--show-toplevel`` or ``--git-common-dir``).

    :param start: Where to run git.
    :param flag: The ``git rev-parse`` flag.
    :returns: The absolute folder, or None outside git.
    """
    result = subprocess.run(
        ["git", "-C", str(start), "rev-parse", "--path-format=absolute", flag],
        capture_output=True,
        text=True,
        check=False,
    )
    value = result.stdout.strip()
    return Path(value) if result.returncode == 0 and value else None


def _failed_stops(counter: Path | None) -> int:
    """
    Count one more failed stop and return the count.

    :param counter: The count file, None outside git.
    :returns: The new count; outside git, always more than :data:`MAX_RETRIES`,
        so the agent is never sent back without a way to stop.
    """
    if counter is None or not counter.parent.is_dir():
        return MAX_RETRIES + 1
    try:
        count = int(counter.read_text(encoding="utf-8")) + 1
    except (OSError, ValueError):
        count = 1
    counter.write_text(str(count), encoding="utf-8")
    return count


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
