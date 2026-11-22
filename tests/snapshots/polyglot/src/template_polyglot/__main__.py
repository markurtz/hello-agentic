# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

"""
Command-line interface: ``template-polyglot`` or ``python -m template_polyglot``.

A typer app whose root options configure logging: the package logs through the
standard library, and the CLI routes those records to
``rich.logging.RichHandler`` (and to OpenTelemetry when enabled in settings).
Commands are added with ``@app.command()``.

Example:
    .. code-block:: bash

        template-polyglot --version
        template-polyglot --log-level debug --help
"""

from __future__ import annotations

import logging
from typing import Annotated

import typer
from rich.console import Console
from rich.logging import RichHandler
from rich.table import Table  # template:demo

from . import __version__
from .settings import LogLevel, Settings
from .sources import SourceError, read_source  # template:demo
from .stats import analyze  # template:demo

__all__ = ["app", "configure_logging", "main"]

app: Annotated[typer.Typer, "The CLI application."] = typer.Typer(
    name="template-polyglot",
    help=(
        "Polyglot template with a Python root package, Rust crates, WebAssembly, a "
        "web app, an API, notebooks, a desktop app and a Zensical docs site"
    ),
    no_args_is_help=True,
    add_completion=False,
)
console: Annotated[Console, "Standard output for command results."] = Console()

logger = logging.getLogger(__name__)


@app.callback(invoke_without_command=True)
def root(
    version: Annotated[
        bool, typer.Option("--version", help="Print the version and exit.")
    ] = False,
    log_level: Annotated[
        LogLevel | None,
        typer.Option(help="Log level for the package's loggers (default: settings)."),
    ] = None,
) -> None:
    """Configure logging, then run the chosen command."""
    settings = Settings()
    configure_logging(log_level or settings.log_level, settings)
    if version:
        console.print(f"template-polyglot {__version__}")
        raise typer.Exit


# >>> template:demo
@app.command()
def stats(
    source: Annotated[str, typer.Argument(help="A file path or an http(s) URL.")],
    top: Annotated[
        int | None,
        typer.Option(min=0, help="How many common words to list (default: settings)."),
    ] = None,
    as_json: Annotated[
        bool, typer.Option("--json", help="Print the statistics as JSON.")
    ] = False,
) -> None:
    """Count the words, characters and lines of SOURCE."""
    try:
        text = read_source(source)
    except SourceError as error:
        logger.error("%s", error)  # noqa: TRY400 # the message is the useful part
        raise typer.Exit(code=1) from error
    result = analyze(text, top=Settings().top_words if top is None else top)
    if as_json:
        console.print_json(result.model_dump_json())
        return
    table = Table(title=source, show_header=False)
    table.add_row("words", str(result.words))
    table.add_row("characters", str(result.chars))
    table.add_row("lines", str(result.lines))
    for word, count in result.top_words:
        table.add_row(f"  {word}", str(count))
    console.print(table)


# <<< template:demo


def configure_logging(level: LogLevel, settings: Settings | None = None) -> None:
    """
    Send the package's log records to a rich handler at the given level.

    Repeated calls change the level without adding handlers. With
    ``opentelemetry`` on in settings, records also go to an OpenTelemetry
    logging handler when the ``opentelemetry`` extra is installed.

    :param level: The log level.
    :param settings: Settings to read the OpenTelemetry switch from.
    """
    package = logging.getLogger("template_polyglot")
    package.setLevel(level.value.upper())
    if not any(isinstance(handler, RichHandler) for handler in package.handlers):
        package.addHandler(RichHandler(console=Console(stderr=True), show_path=False))
    if settings is not None and settings.opentelemetry:
        _add_opentelemetry(package)


def main() -> None:
    """Run the CLI; the ``template-polyglot`` console script calls this."""
    app()


def _add_opentelemetry(package: logging.Logger) -> None:
    """
    Attach an OpenTelemetry logging handler once, if the extra is installed.

    The handler sends records to the global logger provider, which the
    application or ``opentelemetry-instrument`` configures with its exporters.
    """
    try:
        from opentelemetry.instrumentation.logging.handler import (  # noqa: PLC0415
            LoggingHandler,
        )
    except ImportError:
        logger.warning(
            "opentelemetry is on, but the extra is missing: "
            "pip install 'template-polyglot[opentelemetry]'"
        )
        return
    if not any(isinstance(handler, LoggingHandler) for handler in package.handlers):
        package.addHandler(LoggingHandler())


if __name__ == "__main__":
    main()
