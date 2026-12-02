# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project

"""
Command-line interface.

Run ``hello-agentic-polyglot-service`` or
``python -m hello_agentic_polyglot_service``.

A typer app whose root options configure logging: the package logs through the
standard library, and the CLI routes those records to
``rich.logging.RichHandler`` (and to OpenTelemetry when enabled in settings).
Commands are added with ``@app.command()``.

Example:
    .. code-block:: bash

        hello-agentic-polyglot-service --version
        hello-agentic-polyglot-service --log-level debug --help
"""

from __future__ import annotations

import logging
import sys  # hello-agentic:demo
from typing import Annotated

import typer
from rich.console import Console
from rich.logging import RichHandler
from rich.table import Table  # hello-agentic:demo

from . import __version__
from .settings import LogLevel, Settings
from .sources import SourceError, read_source  # hello-agentic:demo
from .stats import analyze  # hello-agentic:demo

__all__ = ["app", "configure_logging", "main"]

app: Annotated[typer.Typer, "The CLI application."] = typer.Typer(
    name="hello-agentic-polyglot-service",
    help=(
        "Python-first service polyglot template with a root Python package, a "
        "FastAPI service with a database, marimo notebooks, a Zensical docs site "
        "and container images"
    ),
    no_args_is_help=True,
    add_completion=False,
    context_settings={"help_option_names": ["-h", "--help"]},
)
console: Annotated[Console, "Standard output for command results."] = Console()

logger = logging.getLogger(__name__)


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"hello-agentic-polyglot-service {__version__}")
        raise typer.Exit


@app.callback(invoke_without_command=True)
def root(
    ctx: typer.Context,
    version: Annotated[
        bool,
        typer.Option(
            "--version",
            callback=_version_callback,
            is_eager=True,
            help="Print the version and exit.",
        ),
    ] = False,
    log_level: Annotated[
        LogLevel | None,
        typer.Option(help="Log level for the package's loggers (default: settings)."),
    ] = None,
) -> None:
    """Configure logging, then run the chosen command."""
    _ = version
    settings = Settings()
    ctx.obj = settings
    configure_logging(log_level or settings.log_level, settings)


# >>> hello-agentic:demo
@app.command()
def stats(
    ctx: typer.Context,
    source: Annotated[
        str,
        typer.Argument(help="A file path, '-' for stdin, or an http(s) URL."),
    ],
    top: Annotated[
        int | None,
        typer.Option(min=0, help="How many common words to list (default: settings)."),
    ] = None,
    follow_redirects: Annotated[
        bool,
        typer.Option(
            "--follow-redirects",
            help="Follow HTTP redirects when fetching a URL.",
        ),
    ] = False,
    as_json: Annotated[
        bool, typer.Option("--json", help="Print the statistics as JSON.")
    ] = False,
) -> None:
    """Count the words, characters and lines of SOURCE."""
    try:
        text = read_source(source, follow_redirects=follow_redirects)
    except SourceError as error:
        logger.error("%s", error)  # noqa: TRY400 # the message is the useful part
        raise typer.Exit(code=1) from error
    settings = ctx.obj if isinstance(ctx.obj, Settings) else Settings()
    result = analyze(text, top=settings.top_words if top is None else top)
    if as_json:
        sys.stdout.write(f"{result.model_dump_json(indent=2)}\n")
        return
    table = Table(title=source, show_header=False)
    table.add_row("words", str(result.words))
    table.add_row("characters", str(result.chars))
    table.add_row("lines", str(result.lines))
    for word, count in result.top_words:
        table.add_row(f"  {word}", str(count))
    console.print(table)


# <<< hello-agentic:demo


def configure_logging(level: LogLevel, settings: Settings | None = None) -> None:
    """
    Send the package's log records to a rich handler at the given level.

    Repeated calls change the level without adding handlers. With
    ``opentelemetry`` on in settings, records also go to an OpenTelemetry
    logging handler when the ``opentelemetry`` extra is installed.

    :param level: The log level.
    :param settings: Settings to read the OpenTelemetry switch from.
    """
    package = logging.getLogger("hello_agentic_polyglot_service")
    package.setLevel(level.value.upper())
    if not any(isinstance(handler, RichHandler) for handler in package.handlers):
        package.addHandler(RichHandler(console=Console(stderr=True), show_path=False))
    if settings is not None and settings.opentelemetry:
        _add_opentelemetry(package)


def main() -> None:
    """Run the CLI; the ``hello-agentic-polyglot-service`` console script calls this."""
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
            "pip install 'hello-agentic-polyglot-service[opentelemetry]'"
        )
        return
    if not any(isinstance(handler, LoggingHandler) for handler in package.handlers):
        package.addHandler(LoggingHandler())


if __name__ == "__main__":
    main()
