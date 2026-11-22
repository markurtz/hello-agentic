# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""
Command line entry point for the generator's tooling.

Run as ``uv run template-tools <command>`` or through the mise verbs in
``mise.toml``. Commands stay thin: each one parses options and calls a function
from the package, so the same behavior is available to tests and other tools.

Example:
    .. code-block:: bash

        uv run template-tools render general --skip-tasks
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console

from template_tools.matrix import matrix_cases
from template_tools.render import EXAMPLES_DIR, render_example
from template_tools.snapshots import update_snapshot
from template_tools.version import __version__

__all__ = ["app", "main", "main_callback", "matrix", "render", "snapshots"]

app: Annotated[
    typer.Typer,
    "The Typer application holding every template-tools command.",
] = typer.Typer(
    name="template-tools",
    help="Tooling for the markurtz/template copier generator.",
    no_args_is_help=True,
    add_completion=False,
)
console: Annotated[
    Console,
    "Console used for command output, so tests can capture it.",
] = Console()


def main() -> None:
    """Run the Typer application; used by the ``template-tools`` script."""
    app()


@app.callback(invoke_without_command=True)
def main_callback(
    version: Annotated[
        bool,
        typer.Option("--version", help="Print the version and exit.", is_eager=True),
    ] = False,
) -> None:
    """
    Handle options shared by every command.

    :param version: Print the package version and exit.
    :raises typer.Exit: After printing the version.
    """
    if version:
        console.print(f"template-tools v{__version__}")
        raise typer.Exit


@app.command()
def render(
    example: Annotated[
        str, typer.Argument(help="Example under examples/.")
    ] = "general",
    destination: Annotated[
        Path | None,
        typer.Option("--dest", help="Output folder (default .renders/<example>)."),
    ] = None,
    skip_tasks: Annotated[
        bool,
        typer.Option("--skip-tasks", help="Skip copier's post-render tasks."),
    ] = False,
) -> None:
    """
    Render an example from the working tree.

    :param example: Example folder name under ``examples/``.
    :param destination: Output folder; defaults to ``.renders/<example>``.
    :param skip_tasks: Skip copier's post-render tasks.
    """
    output = render_example(example, destination=destination, skip_tasks=skip_tasks)
    console.print(f"rendered [bold]{example}[/] into {output}")


@app.command()
def matrix(
    kind: Annotated[
        str, typer.Argument(help="Matrix to list: pairwise or full.")
    ] = "pairwise",
) -> None:
    """
    List the render matrix cases and the factors each one changes.

    :param kind: ``pairwise`` or ``full``.
    :raises typer.BadParameter: For an unknown kind.
    """
    try:
        cases = matrix_cases(kind)
    except ValueError as error:
        raise typer.BadParameter(str(error), param_hint="KIND") from error
    for case in cases:
        console.print(f"[bold]{case.name}[/]  {case.factors['size']}: {case.summary}")
    console.print(f"{len(cases)} {kind} cases")


@app.command()
def snapshots(
    examples: Annotated[
        list[str] | None,
        typer.Argument(help="Examples to refresh (default: every example)."),
    ] = None,
) -> None:
    """
    Re-render examples into ``tests/snapshots/`` after a change to rendered output.

    :param examples: Example folder names; every example when omitted.
    """
    names = examples or sorted(
        path.parent.name for path in EXAMPLES_DIR.glob("*/answers.yml")
    )
    for name in names:
        console.print(f"updated snapshot [bold]{name}[/] in {update_snapshot(name)}")


if __name__ == "__main__":
    main()
