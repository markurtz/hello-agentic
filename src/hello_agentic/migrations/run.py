# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
Run migration steps from copier's ``_migrations``, in the repo being updated.

copier calls this file with its own Python and the repo as the working
directory, for example::

    python src/hello_agentic/migrations/run.py raise-pins

It loads ``steps.py`` from its own folder by path, so it needs neither the
generator package nor any dependency installed. Each step prints what it changed.

Example:
    .. code-block:: bash

        python src/hello_agentic/migrations/run.py move-tests-python
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

__all__ = ["main"]

# Loaded by path: copier runs this file directly, outside any installed package.
_spec = importlib.util.spec_from_file_location(
    "template_migration_steps", Path(__file__).resolve().with_name("steps.py")
)
if _spec is None or _spec.loader is None:
    raise ImportError("steps.py is missing next to run.py")
steps = importlib.util.module_from_spec(_spec)
_previous_dont_write_bytecode = sys.dont_write_bytecode
sys.dont_write_bytecode = True
try:
    _spec.loader.exec_module(steps)
finally:
    sys.dont_write_bytecode = _previous_dont_write_bytecode


def main(argv: list[str] | None = None) -> int:
    """
    Run the named migration steps in the target repo (current directory by default).

    :param argv: Arguments, ``sys.argv[1:]`` by default.
    :returns: The exit code, 0 on success.
    """
    parser = argparse.ArgumentParser(
        prog="run.py", description="Run markurtz/hello-agentic migration steps."
    )
    parser.add_argument(
        "steps",
        nargs="+",
        choices=[
            "raise-pins",
            "move-tests-python",
            "migrate-pypi-pins",
            "migrate-taplo-to-tombi",
            "migrate-v07-tools",
        ],
        help="Steps to run, in order.",
    )
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="The repo root.")
    args = parser.parse_args(argv)
    actions = {
        "raise-pins": steps.raise_pins,
        "move-tests-python": steps.move_tests_python,
        "migrate-pypi-pins": steps.migrate_pypi_pins,
        "migrate-taplo-to-tombi": steps.migrate_taplo_to_tombi,
        "migrate-v07-tools": steps.migrate_v07_tools,
    }
    for name in args.steps:
        for line in actions[name](args.root):
            sys.stdout.write(f"migration {name}: {line}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
