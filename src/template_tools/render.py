# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""
Render examples from the generator's working tree.

Each example is a folder under ``examples/`` holding an ``answers.yml`` file.
Rendering runs copier against the local repository at ``HEAD``; copier includes
uncommitted changes automatically, so a render always reflects the files on
disk. Renders land in ``.renders/<example>/`` unless a destination is given,
and the destination is recreated on every run.

Example:
    .. code-block:: python

        from template_tools.render import render_example

        destination = render_example("general", skip_tasks=True)
        assert (destination / "mise.toml").is_file()
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Annotated, Any

import yaml
from copier import run_copy

__all__ = [
    "EXAMPLES_DIR",
    "OFFLINE_ENV",
    "RENDERS_DIR",
    "ROOT_DIR",
    "bootstrap_render",
    "example_answers",
    "render_example",
]

ROOT_DIR: Annotated[
    Path,
    "The generator repository root: the copier source that renders run from.",
] = Path(__file__).resolve().parents[2]
EXAMPLES_DIR: Annotated[
    Path,
    "Folder holding one subfolder per example, each with an answers.yml file.",
] = ROOT_DIR / "examples"
RENDERS_DIR: Annotated[
    Path,
    "Default parent folder for renders; gitignored and safe to delete.",
] = ROOT_DIR / ".renders"
OFFLINE_ENV: Annotated[
    dict[str, str],
    "Switches that keep a render's verbs off the network and never prompting, "
    "so results do not depend on the network.",
] = {"SECURITY_OFFLINE": "1", "LINKS_OFFLINE": "1", "MISE_YES": "1"}


def render_example(
    name: str,
    *,
    destination: str | Path | None = None,
    vcs_ref: str = "HEAD",
    source: str | Path = ROOT_DIR,
    skip_tasks: bool = False,
    overrides: dict[str, Any] | None = None,
) -> Path:
    """
    Render one example with copier and return the folder it was written to.

    The destination is removed first so stale files from an earlier render can
    never leak into checks or snapshots.

    :param name: Example folder name under ``examples/``.
    :param destination: Output folder; defaults to ``.renders/<name>``.
    :param vcs_ref: Git reference of the template to render.
    :param source: The copier source, a local path or a git URL.
    :param skip_tasks: Skip copier's post-render tasks (``git init`` and
        ``mise run gen``), for checks that only inspect files.
    :param overrides: Answers to change on top of the example's, for test
        variants that cover other branches of the templates.
    :returns: The folder holding the render.
    :raises FileNotFoundError: If the example does not exist.
    """
    answers = {**example_answers(name), **(overrides or {})}
    output = Path(destination) if destination else RENDERS_DIR / name
    if output.exists():
        shutil.rmtree(output)
    run_copy(
        str(source),
        output,
        data=answers,
        vcs_ref=vcs_ref,
        defaults=True,
        unsafe=True,
        quiet=True,
        skip_tasks=skip_tasks,
    )
    return output


def example_answers(name: str) -> dict[str, Any]:
    """
    Load the copier answers for one example.

    :param name: Example folder name under ``examples/``.
    :returns: The answers as a mapping, ready to pass to copier as data.
    :raises FileNotFoundError: If ``examples/<name>/answers.yml`` does not exist;
        the message lists the examples that do.
    """
    path = EXAMPLES_DIR / name / "answers.yml"
    if not path.is_file():
        known = sorted(item.parent.name for item in EXAMPLES_DIR.glob("*/answers.yml"))
        raise FileNotFoundError(
            f"unknown example {name!r} (known: {', '.join(known) or 'none'})"
        )
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def bootstrap_render(path: str | Path, *, mise: str = "mise") -> None:
    """
    Turn a render made with ``skip_tasks`` into a staged repo with its tools.

    Runs the same steps as copier's post-render tasks (``git init``, ``mise
    trust``, ``uv lock`` for Python renders and ``mise run gen``), then ``mise
    run setup`` and ``git add --all``, all with ``OFFLINE_ENV`` set.

    :param path: The render folder.
    :param mise: The mise executable.
    :raises subprocess.CalledProcessError: If a step fails.
    """
    folder = Path(path)
    env = {**os.environ, **OFFLINE_ENV}
    git = ["git", "-c", "user.name=e2e", "-c", "user.email=e2e@example.com"]
    python = (folder / "pyproject.toml").is_file()
    for command in (
        [*git, "init", "--quiet", "--initial-branch=main"],
        [mise, "trust", "--quiet", "."],
        *([[mise, "exec", "--", "uv", "lock", "--quiet"]] if python else []),
        [mise, "run", "--quiet", "gen"],
        [mise, "run", "--quiet", "setup"],
        [*git, "add", "--all"],
    ):
        subprocess.run(command, cwd=folder, env=env, check=True)
