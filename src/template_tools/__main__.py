# Copyright 2026 markurtz
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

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

from template_tools.render import render_example
from template_tools.version import __version__

__all__ = ["app", "main", "main_callback", "render"]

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


if __name__ == "__main__":
    main()
