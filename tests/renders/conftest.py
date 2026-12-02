# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
Fixtures for end-to-end tests: a render of each example with its tools installed.

Each example renders once per session into a temporary folder outside this
repo (so the generator's own mise.toml does not apply), becomes a git repo,
and runs ``mise run setup``. Tests then run the render's own verbs. These
tests need mise on the PATH and are skipped without it.
"""

from __future__ import annotations

import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

from hello_agentic.render import (
    EXAMPLES_DIR,
    bootstrap_render,
    render_env,
    render_example,
)

EXAMPLES = sorted(path.parent.name for path in EXAMPLES_DIR.glob("*/answers.yml"))

Runner = Callable[..., subprocess.CompletedProcess[str]]


def pytest_addoption(parser: pytest.Parser) -> None:
    """Register exact flavour filtering for CI matrix sharding."""
    parser.addoption(
        "--flavour",
        action="store",
        default="",
        help=(
            "Run only one showcase flavour (exact match) or 'lifecycle' for "
            "lifecycle tests."
        ),
    )


def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    """
    Filter by ``--flavour`` and keep each example's tests on one xdist worker.

    With ``--dist loadgroup`` (the test-renders task's default), every test of an
    example lands on the same worker, so its render is set up once instead of
    once per worker.

    :param config: The pytest config.
    :param items: The collected tests.
    """
    flavour = str(config.getoption("--flavour") or "").strip()
    if flavour:
        valid = set(EXAMPLES) | {"lifecycle"}
        if flavour not in valid:
            choices = ", ".join(sorted(valid))
            raise pytest.UsageError(
                f"unknown --flavour {flavour!r}; expected one of: {choices}"
            )
        selected: list[pytest.Item] = []
        deselected: list[pytest.Item] = []
        for item in items:
            callspec = getattr(item, "callspec", None)
            project_param = (
                callspec.params.get("project") if callspec is not None else None
            )
            match = (
                project_param is None
                if flavour == "lifecycle"
                else project_param == flavour
            )
            (selected if match else deselected).append(item)
        if deselected:
            config.hook.pytest_deselected(items=deselected)
        items[:] = selected

    for item in items:
        callspec = getattr(item, "callspec", None)
        if callspec is not None and "project" in callspec.params:
            item.add_marker(pytest.mark.xdist_group(callspec.params["project"]))


@pytest.fixture(scope="session")
def mise() -> str:
    """Path to mise, or skip the renders tier when it is not installed."""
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
    """
    A staged render of each example after ``mise run gen`` and ``mise run setup``.

    It is shared by every test of the session, so tests must leave it as they
    found it: tests that commit, branch or write files work on a
    ``scratch_copy`` instead.
    """
    destination = tmp_path_factory.mktemp("e2e") / request.param
    render_example(request.param, destination=destination, skip_tasks=True)
    bootstrap_render(destination, mise=mise)
    return destination


@pytest.fixture
def run(project: Path, mise: str) -> Runner:
    """Run a mise task in the render and return the completed process."""

    def runner(*args: str, **env: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [mise, "run", *args],
            cwd=project,
            env=render_env(**env),
            capture_output=True,
            text=True,
            check=False,
            timeout=900,
        )

    return runner
