# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""
Fixtures for end-to-end tests: a render of each example with its tools installed.

Each example renders once per session into a temporary folder outside this
repo (so the generator's own mise.toml does not apply), becomes a git repo,
and runs ``mise run setup``. Tests then run the render's own verbs. These
tests need mise on the PATH and are skipped without it.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

from template_tools.render import EXAMPLES_DIR, render_example

EXAMPLES = sorted(path.parent.name for path in EXAMPLES_DIR.glob("*/answers.yml"))
# Offline switches for the render's verbs, so results do not depend on the network.
OFFLINE_ENV = {"SECURITY_OFFLINE": "1", "LINKS_OFFLINE": "1", "MISE_YES": "1"}

Runner = Callable[..., subprocess.CompletedProcess[str]]


@pytest.fixture(scope="session")
def mise() -> str:
    """Path to mise, or skip the e2e tier when it is not installed."""
    path = shutil.which("mise")
    if path is None:
        pytest.skip("mise is not installed")
    return path


@pytest.fixture(scope="session", params=EXAMPLES)
def project(
    request: pytest.FixtureRequest,
    tmp_path_factory: pytest.TempPathFactory,
    mise: str,
) -> Path:
    """A staged render of each example after ``mise run gen`` and ``mise run setup``."""
    destination = tmp_path_factory.mktemp("e2e") / request.param
    render_example(request.param, destination=destination, skip_tasks=True)
    python = (destination / "pyproject.toml").is_file()
    env = {**os.environ, **OFFLINE_ENV}
    git = ["git", "-c", "user.name=e2e", "-c", "user.email=e2e@example.com"]
    # The same steps as copier's post-copy tasks, then setup and staging.
    for command in (
        [*git, "init", "--quiet", "--initial-branch=main"],
        [mise, "trust", "--quiet", "."],
        *([[mise, "exec", "--", "uv", "lock", "--quiet"]] if python else []),
        [mise, "run", "--quiet", "gen"],
        [mise, "run", "--quiet", "setup"],
        [*git, "add", "--all"],
    ):
        subprocess.run(command, cwd=destination, env=env, check=True)
    return destination


@pytest.fixture
def run(project: Path, mise: str) -> Runner:
    """Run a mise task in the render and return the completed process."""

    def runner(*args: str, **env: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [mise, "run", *args],
            cwd=project,
            env={**os.environ, **OFFLINE_ENV, **env},
            capture_output=True,
            text=True,
            check=False,
        )

    return runner
