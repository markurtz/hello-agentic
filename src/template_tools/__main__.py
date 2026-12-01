# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""
Command line entry point for the generator's tooling.

Run as ``uv run template-tools <command>`` or through the mise verbs in
``.config/mise/config.toml``. Commands stay thin: each parses options and calls
a function from the package, so the same behavior is available to tests and tools.

Example:
    .. code-block:: bash

        uv run template-tools render general --skip-tasks
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
import yaml
from rich.console import Console

from template_tools.adopt import apply_adoption, plan_adoption
from template_tools.defaults import render_defaults
from template_tools.matrix import matrix_cases
from template_tools.render import EXAMPLES_DIR, RENDERS_DIR, ROOT_DIR, render_example
from template_tools.selfhost import self_host
from template_tools.snapshots import update_snapshot
from template_tools.version import __version__

__all__ = [
    "adopt",
    "app",
    "defaults",
    "err_console",
    "main",
    "main_callback",
    "matrix",
    "render",
    "self_command",
    "snapshots",
]

app: Annotated[
    typer.Typer,
    "The Typer application holding every template-tools command.",
] = typer.Typer(
    name="template-tools",
    help="Tooling for the markurtz/template copier generator.",
    no_args_is_help=True,
    add_completion=False,
    context_settings={"help_option_names": ["-h", "--help"]},
)
console: Annotated[
    Console,
    "Console used for command output, so tests can capture it.",
] = Console()
err_console: Annotated[
    Console,
    "Standard error console for failure messages.",
] = Console(stderr=True)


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
def adopt(
    repo: Annotated[Path, typer.Argument(help="The existing repo to adopt.")],
    *,
    apply: Annotated[
        bool,
        typer.Option("--apply", help="Make the changes on a new branch of the repo."),
    ] = False,
    answers: Annotated[
        Path | None,
        typer.Option(
            "--answers", help="Reviewed answers file to use over the inferred ones."
        ),
    ] = None,
    out: Annotated[
        Path | None,
        typer.Option(
            "--out",
            help="Folder for the answers and plan (default .renders/adopt/<repo>).",
        ),
    ] = None,
    vcs_ref: Annotated[
        str | None,
        typer.Option(
            "--vcs-ref",
            help="Template version to adopt (default: the latest release tag).",
        ),
    ] = None,
    source: Annotated[
        str,
        typer.Option(
            "--source",
            help="copier source, such as https://github.com/markurtz/template.",
        ),
    ] = str(ROOT_DIR),
) -> None:
    """
    Plan an adoption of an existing repo, and with --apply, carry it out.

    Writes ``answers.yml`` (the inferred answers, each with its source) and
    ``plan.md`` (the draft PR body) to the output folder. The repo itself is
    only changed with ``--apply``, on a new ``template/adopt`` branch.

    :param repo: The repo root.
    :param apply: Carry out the plan.
    :param answers: A reviewed answers file.
    :param out: Output folder.
    :param vcs_ref: Template version.
    :param source: copier source.
    :raises typer.BadParameter: If the repo is not a folder.
    :raises typer.Exit: With code 1 when --apply refuses to run.
    """
    if not repo.is_dir():
        raise typer.BadParameter(f"{repo} is not a folder", param_hint="REPO")
    reviewed = (
        yaml.safe_load(answers.read_text(encoding="utf-8")) or {} if answers else None
    )
    folder = out or RENDERS_DIR / "adopt" / repo.resolve().name
    folder.mkdir(parents=True, exist_ok=True)
    plan = plan_adoption(
        repo,
        source=source,
        vcs_ref=vcs_ref,
        answers=reviewed,
        scratch=folder / "render",
    )
    (folder / "answers.yml").write_text(plan.answers_yaml(), encoding="utf-8")
    (folder / "plan.md").write_text(plan.checklist(), encoding="utf-8")
    console.print(
        f"[bold]{repo.name}[/]: {len(plan.moves)} moves, {len(plan.new)} new files,"
        f" {len(plan.conflicts)} conflicts,"
        f" {sum(map(len, plan.manual.values()))} manual loguru items,"
        f" {len(plan.workflows)} workflows to port"
    )
    console.print(f"draft answers: {folder / 'answers.yml'}")
    console.print(f"plan and PR body: {folder / 'plan.md'}")
    if not apply:
        return
    try:
        log = apply_adoption(plan)
    except RuntimeError as error:
        err_console.print(f"[red]template:adopt: {error}[/]")
        raise typer.Exit(1) from error
    for line in log:
        console.print(line)


@app.command()
def defaults(
    *,
    dest: Annotated[
        Path | None,
        typer.Option(help="Destination (default: .renders/github-defaults)."),
    ] = None,
) -> None:
    """
    Render the owner's .github defaults repository from defaults/.

    :param dest: Where to render; recreated on every run.
    """
    output = render_defaults(dest)
    console.print(f"rendered the .github defaults into {output}")


@app.command("self")
def self_command(
    *,
    check: Annotated[
        bool, typer.Option("--check", help="Report drift instead of writing.")
    ] = False,
) -> None:
    """
    Keep the generator's managed files equal to its own render.

    :param check: Fail on drift instead of writing.
    :raises typer.Exit: With code 1 when --check finds drift.
    """
    lines = self_host(check=check)
    for line in lines:
        console.print(line)
    if check and lines:
        console.print("run `mise run self` and commit the result")
        raise typer.Exit(1)
    if not lines:
        console.print("self-hosted files are current")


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
