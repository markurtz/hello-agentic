# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-apache2.0 project
# Managed by markurtz/template (version in .copier-answers.yml) — local edits are kept by copier update but may conflict

"""
Agent hook: run ``mise run check:fast`` before an agent stops (check_before_stop).

Providers call this when the agent is about to finish, with a JSON event on
stdin. When the checks fail, the agent is sent back to fix them:

- Claude reads exit code 2 and the reason on stderr.
- Cursor (``--cursor``) reads a ``followup_message`` printed as JSON on stdout.

A Claude event with ``stop_hook_active`` set means the agent is already
continuing because of this hook; the hook then lets it stop, so a check it
cannot fix never loops. Cursor bounds its own follow-ups. Standard library only.
"""

from __future__ import annotations

import json
import subprocess
import sys
from typing import Annotated, Any

__all__ = ["BLOCK", "TAIL", "main"]

BLOCK: Annotated[int, "Exit code that tells Claude to keep working."] = 2
TAIL: Annotated[int, "How many characters of check output the agent is shown."] = 4000


def main(argv: list[str]) -> int:
    """
    Run the fast checks and send the agent back when they fail.

    :param argv: Command-line arguments after the program name; ``--cursor``
        selects Cursor's reply format.
    :returns: 0 to let the agent stop, :data:`BLOCK` to send it back.
    """
    event: Any = {}
    if not sys.stdin.isatty():
        try:
            event = json.loads(sys.stdin.read() or "{}")
        except json.JSONDecodeError:
            event = {}
    if isinstance(event, dict) and event.get("stop_hook_active"):
        return 0
    result = subprocess.run(
        ["mise", "run", "--quiet", "check:fast"],
        capture_output=True,
        text=True,
        check=False,
    )
    if not result.returncode:
        return 0
    reason = (
        "`mise run check:fast` failed. Fix these problems, then finish:\n"
        + (result.stdout + result.stderr)[-TAIL:]
    )
    if "--cursor" in argv:
        sys.stdout.write(json.dumps({"followup_message": reason}) + "\n")
        return 0
    sys.stderr.write(reason)
    return BLOCK


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
