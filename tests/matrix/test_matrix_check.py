# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
Matrix tests: every matrix render passes its own local gate.

``MATRIX`` picks the cases: ``pairwise`` (the default, run on pull requests),
``full`` (every block and registry combination, run nightly) or ``none``. Each
case renders outside this repo, gets its tools with ``mise run setup`` and
then runs ``mise run check``. These tests need mise and the network for tool
downloads, and skip without mise.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

from hello_agentic.matrix import MatrixCase, matrix_cases
from hello_agentic.render import bootstrap_render, render_env, render_example

pytestmark = pytest.mark.matrix

CASES = matrix_cases(os.environ.get("MATRIX", "pairwise"))


@pytest.fixture(scope="session")
def mise() -> str:
    """Path to mise, or skip the matrix tier when it is not installed."""
    path = shutil.which("mise")
    if path is None:
        pytest.skip("mise is not installed")
    return path


class TestMatrixCheck:
    """Test suite for matrix renders."""

    @pytest.mark.sanity
    @pytest.mark.parametrize("case", CASES, ids=[case.name for case in CASES])
    def test_check_passes(self, case: MatrixCase, mise: str, tmp_path: Path) -> None:
        """The render passes ``mise run check`` after setup."""
        destination = tmp_path / case.name
        render_example(
            case.factors["size"],
            destination=destination,
            skip_tasks=True,
            overrides=case.answers,
            exact=True,
        )
        try:
            bootstrap_render(destination, mise=mise)
            result = subprocess.run(
                [mise, "run", "--quiet", "check"],
                cwd=destination,
                env=render_env(),
                capture_output=True,
                text=True,
                check=False,
                timeout=1800,
            )
        finally:
            # A polyglot render's target/ and node_modules/ take gigabytes.
            shutil.rmtree(destination, ignore_errors=True)
        assert result.returncode == 0, (
            f"{case.name} ({case.summary})\n{result.stdout}\n{result.stderr}"
        )
