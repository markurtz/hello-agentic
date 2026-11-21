# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-python project

"""
Command-line interface: ``template-python`` or ``python -m template_python``.

A typer app with a ``--log-level`` option that routes the package's standard
library logging through ``rich.logging.RichHandler`` (A1.4). Commands are added
with ``@app.command()``.

Example:
    .. code-block:: bash

        template-python --version
        template-python --log-level debug --help
"""

from __future__ import annotations

import logging
from enum import StrEnum
from typing import Annotated

import typer
from rich.console import Console
from rich.logging import RichHandler

from . import __version__

__all__ = ["LogLevel", "app", "main"]

app: Annotated[typer.Typer, "The CLI application."] = typer.Typer(
    name="template-python",
    help="Python package template with uv, ruff, ty, pytest and a Zensical docs site",
    no_args_is_help=True,
    add_completion=False,
)


class LogLevel(StrEnum):
    """Log levels accepted by ``--log-level``."""

    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


@app.callback(invoke_without_command=True)
def root(
    version: Annotated[
        bool, typer.Option("--version", help="Print the version and exit.")
    ] = False,
    log_level: Annotated[
        LogLevel, typer.Option(help="Log level for the package's loggers.")
    ] = LogLevel.WARNING,
) -> None:
    """Configure logging, then run the chosen command."""
    configure_logging(log_level)
    if version:
        Console().print(f"template-python {__version__}")
        raise typer.Exit


def configure_logging(level: LogLevel) -> None:
    """
    Send the package's log records to a rich handler at the given level.

    :param level: The ``--log-level`` value.
    """
    logger = logging.getLogger("template_python")
    logger.setLevel(level.value.upper())
    if not any(isinstance(handler, RichHandler) for handler in logger.handlers):
        logger.addHandler(RichHandler(console=Console(stderr=True), show_path=False))


def main() -> None:
    """Run the CLI; the ``template-python`` console script calls this."""
    app()


if __name__ == "__main__":
    main()
