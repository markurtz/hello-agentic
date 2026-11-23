# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""End-to-end tests: the installed ``template-tools`` command (a built wheel in CI)."""

from __future__ import annotations

import shutil
import subprocess

import pytest

pytestmark = pytest.mark.e2e


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    command = shutil.which("template-tools")
    if command is None:
        pytest.skip("template-tools is not installed")
    return subprocess.run(
        [command, *args], capture_output=True, text=True, check=False, timeout=120
    )


class TestCommand:
    """The console script installs and answers."""

    @pytest.mark.smoke
    def test_help(self) -> None:
        """--help lists the generator's commands."""
        result = _run("--help")
        assert result.returncode == 0, result.stderr
        for command in ("render", "snapshots", "self", "matrix", "adopt"):
            assert command in result.stdout

    @pytest.mark.sanity
    def test_unknown_command(self) -> None:
        """An unknown command fails with a usage error, not a traceback."""
        result = _run("no-such-command")
        assert result.returncode == 2
        assert "Traceback" not in result.stderr
