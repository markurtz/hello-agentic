# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
Command line entry point for the generator's tooling.

Run as ``uv run hello-agentic <command>`` or through the mise verbs in
``.config/mise/config.toml``. Commands stay thin: each parses options and calls
a function from the package, so the same behavior is available to tests and tools.

Example:
    .. code-block:: bash

        uv run hello-agentic render general --skip-tasks
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Annotated

import typer
import yaml
from rich.console import Console
from rich.markup import escape

from hello_agentic.adopt import apply_adoption, plan_adoption
from hello_agentic.defaults import render_defaults
from hello_agentic.matrix import matrix_cases
from hello_agentic.render import EXAMPLES_DIR, RENDERS_DIR, ROOT_DIR, render_example
from hello_agentic.schema import validate_answers, write_schemas
from hello_agentic.selfhost import self_host
from hello_agentic.snapshots import update_snapshot
from hello_agentic.structure import write_structure
from hello_agentic.version import __version__

__all__ = [
    "adopt",
    "app",
    "defaults",
    "err_console",
    "main",
    "main_callback",
    "matrix",
    "render",
    "schema",
    "self_command",
    "snapshots",
    "validate",
]

app: Annotated[
    typer.Typer,
    "The Typer application holding every hello-agentic command.",
] = typer.Typer(
    name="hello-agentic",
    help="Tooling for the markurtz/hello-agentic copier generator.",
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
    """Run the Typer application; used by the ``hello-agentic`` script."""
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
        console.print(f"hello-agentic v{__version__}")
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
    :raises typer.BadParameter: If the example does not exist.
    :raises typer.Exit: With code 1 on render failure.
    """
    try:
        output = render_example(example, destination=destination, skip_tasks=skip_tasks)
    except FileNotFoundError as error:
        raise typer.BadParameter(str(error), param_hint="EXAMPLE") from error
    except (yaml.YAMLError, subprocess.CalledProcessError, OSError) as error:
        err_console.print(f"hello-agentic:render: {error}", markup=False)
        raise typer.Exit(1) from error
    console.print(f"rendered [bold]{escape(example)}[/] into {escape(str(output))}")


def _load_answers_file(answers: Path | None) -> dict[str, object] | None:
    if answers is None:
        return None
    if not answers.is_file():
        raise typer.BadParameter(f"{answers} is not a file", param_hint="--answers")
    try:
        loaded = yaml.safe_load(answers.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        raise typer.BadParameter(
            f"invalid YAML in {answers}: {error}", param_hint="--answers"
        ) from error
    if loaded is not None and not isinstance(loaded, dict):
        raise typer.BadParameter(
            f"{answers} must hold a YAML mapping", param_hint="--answers"
        )
    return loaded or {}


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
            help="copier source, such as https://github.com/markurtz/hello-agentic.",
        ),
    ] = str(ROOT_DIR),
) -> None:
    """
    Plan an adoption of an existing repo, and with --apply, carry it out.

    Writes ``answers.yml`` (the inferred answers, each with its source) and
    ``plan.md`` (the draft PR body) to the output folder. The repo itself is
    only changed with ``--apply``, on a new ``hello-agentic/adopt`` branch.

    :param repo: The repo root.
    :param apply: Carry out the plan.
    :param answers: A reviewed answers file.
    :param out: Output folder.
    :param vcs_ref: Template version.
    :param source: copier source.
    :raises typer.BadParameter: If the repo is not a folder or ``--answers`` is invalid.
    :raises typer.Exit: With code 1 when planning or ``--apply`` fails.
    """
    if not repo.is_dir():
        raise typer.BadParameter(f"{repo} is not a folder", param_hint="REPO")
    reviewed = _load_answers_file(answers)
    try:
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
    except (
        FileNotFoundError,
        yaml.YAMLError,
        subprocess.CalledProcessError,
        OSError,
    ) as error:
        err_console.print(f"hello-agentic:adopt: {error}", markup=False)
        raise typer.Exit(1) from error
    console.print(
        f"[bold]{escape(plan.repo.name)}[/]: {len(plan.moves)} moves,"
        f" {len(plan.new)} new files, {len(plan.conflicts)} conflicts,"
        f" {sum(map(len, plan.manual.values()))} manual loguru items,"
        f" {len(plan.workflows)} workflows to port"
    )
    console.print(f"draft answers: {folder / 'answers.yml'}", markup=False)
    console.print(f"plan and PR body: {folder / 'plan.md'}", markup=False)
    if not apply:
        return
    try:
        log = apply_adoption(plan)
    except (RuntimeError, subprocess.CalledProcessError, OSError) as error:
        err_console.print(f"[red]hello-agentic:adopt: {escape(str(error))}[/]")
        raise typer.Exit(1) from error
    for line in log:
        console.print(line, markup=False)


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
    :raises typer.Exit: With code 1 if rendering fails.
    """
    try:
        output = render_defaults(dest)
    except (FileNotFoundError, yaml.YAMLError, ValueError, OSError) as error:
        err_console.print(f"hello-agentic:defaults: {error}", markup=False)
        raise typer.Exit(1) from error
    console.print(f"rendered the .github defaults into {escape(str(output))}")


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
    :raises typer.Exit: With code 1 when --check finds drift or fails.
    """
    try:
        lines = self_host(check=check)
    except (FileNotFoundError, yaml.YAMLError, ValueError, OSError) as error:
        err_console.print(f"hello-agentic:self: {error}", markup=False)
        raise typer.Exit(1) from error
    for line in lines:
        console.print(line, markup=False)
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
        console.print(
            f"[bold]{escape(case.name)}[/]  {escape(str(case.factors['size']))}: "
            f"{escape(case.summary)}"
        )
    console.print(f"{len(cases)} {escape(kind)} cases")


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
    :raises typer.BadParameter: If an example does not exist.
    :raises typer.Exit: With code 1 if updating a snapshot fails.
    """
    names = examples or sorted(
        path.parent.name for path in EXAMPLES_DIR.glob("*/answers.yml")
    )
    for name in names:
        try:
            target = update_snapshot(name)
        except FileNotFoundError as error:
            raise typer.BadParameter(str(error), param_hint="EXAMPLES") from error
        except (ValueError, subprocess.CalledProcessError, OSError) as error:
            err_console.print(f"hello-agentic:snapshots: {error}", markup=False)
            raise typer.Exit(1) from error
        console.print(
            f"updated snapshot [bold]{escape(name)}[/] in {escape(str(target))}"
        )


@app.command()
def schema(
    *,
    check: Annotated[
        bool, typer.Option("--check", help="Report drift instead of writing.")
    ] = False,
) -> None:
    """
    Write the answers schemas and the structure manifest into docs/schema/.

    Both are built from copier.yml, extensions/ and template/, so they change
    whenever a question, block rule or template path does.

    :param check: Fail on drift instead of writing.
    :raises typer.Exit: With code 1 when --check finds drift.
    """
    changed = write_schemas(check=check) + write_structure(check=check)
    for path in changed:
        verb = "out of date" if check else "wrote"
        console.print(f"schema: {verb} {path.relative_to(ROOT_DIR)}")
    if check and changed:
        console.print("run `mise run schema` and commit the result")
        raise typer.Exit(1)
    if not changed:
        console.print("schemas and structure manifest are current")


@app.command()
def validate(
    answers: Annotated[
        Path,
        typer.Argument(help="An answers file (.copier-answers.yml or a --data-file)."),
    ],
    kind: Annotated[
        str | None,
        typer.Option(
            "--kind",
            help="answers or data (default: answers when the file records _src_path).",
        ),
    ] = None,
) -> None:
    """
    Check an answers file against the generated schema.

    :param answers: The YAML file.
    :param kind: ``answers`` (recorded, strict) or ``data`` (input subset).
    :raises typer.BadParameter: For an unknown kind or a missing file.
    :raises typer.Exit: With code 1 when the file is invalid.
    """
    if not answers.is_file():
        raise typer.BadParameter(f"{answers} is not a file", param_hint="ANSWERS")
    data = yaml.safe_load(answers.read_text(encoding="utf-8")) or {}
    chosen = kind or ("answers" if "_src_path" in data else "data")
    if chosen not in {"answers", "data"}:
        raise typer.BadParameter("use answers or data", param_hint="--kind")
    problems = validate_answers(data, chosen)  # type: ignore[arg-type]
    for problem in problems:
        console.print(f"[red]{problem}[/]")
    if problems:
        raise typer.Exit(1)
    console.print(f"{answers}: valid {chosen} file")


if __name__ == "__main__":
    main()
