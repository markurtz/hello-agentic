# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""End-to-end tests: the installed ``template-tools`` command (a built wheel in CI)."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

from template_tools import render

pytestmark = pytest.mark.e2e


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    command = shutil.which("template-tools")
    if command is None:
        ci = os.environ.get("CI", "").strip().lower() not in (
            "",
            "0",
            "false",
            "no",
            "off",
        )
        wheel = bool(os.environ.get("PYTHON_WHEEL"))
        if ci or wheel:
            pytest.fail("template-tools is not installed on PATH")
        pytest.skip("template-tools is not installed")
    return subprocess.run(
        [command, *args], capture_output=True, text=True, check=False, timeout=120
    )


class TestCommand:
    """The console script installs and answers."""

    @pytest.mark.smoke
    def test_version(self) -> None:
        """--version prints the installed package version and exits 0."""
        result = _run("--version")
        assert result.returncode == 0, result.stderr
        assert "template-tools v" in result.stdout

    @pytest.mark.smoke
    def test_help(self) -> None:
        """--help lists the generator's commands."""
        result = _run("--help")
        assert result.returncode == 0, result.stderr
        for command in ("render", "snapshots", "self", "matrix", "adopt", "defaults"):
            assert command in result.stdout

    @pytest.mark.sanity
    def test_subcommand_help(self) -> None:
        """defaults --help and matrix --help work cleanly from any install."""
        defaults_help = _run("defaults", "--help")
        assert defaults_help.returncode == 0, defaults_help.stderr
        assert "--dest" in defaults_help.stdout
        matrix_help = _run("matrix", "--help")
        assert matrix_help.returncode == 0, matrix_help.stderr
        assert "pairwise" in matrix_help.stdout

    @pytest.mark.sanity
    def test_defaults_and_matrix_live(self, tmp_path: Path) -> None:
        """defaults and matrix run end-to-end when checkout data is present."""
        if not (render.ROOT_DIR / "examples").is_dir():
            pytest.skip("installed wheel does not bundle checkout examples/")
        dest = tmp_path / "defaults"
        defaults_res = _run("defaults", "--dest", str(dest))
        assert defaults_res.returncode == 0, defaults_res.stderr
        assert (dest / "CODE_OF_CONDUCT.md").is_file()
        matrix_res = _run("matrix", "full")
        assert matrix_res.returncode == 0, matrix_res.stderr
        assert "full-01" in matrix_res.stdout

    @pytest.mark.sanity
    def test_unknown_command(self) -> None:
        """An unknown command fails with a usage error, not a traceback."""
        result = _run("no-such-command")
        assert result.returncode == 2
        assert "Traceback" not in result.stderr
