# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot-service project

"""End-to-end tests: the installed console script runs as users run it."""

from __future__ import annotations

import shutil
import subprocess
import sys

import pytest

from template_polyglot_service import __version__

pytestmark = pytest.mark.e2e


class TestConsoleScript:
    """Test suite for the template-polyglot-service console script."""

    @pytest.mark.smoke
    def test_module_entry_point(self) -> None:
        """python -m template_polyglot_service --version prints the version."""
        result = subprocess.run(
            [sys.executable, "-m", "template_polyglot_service", "--version"],
            capture_output=True,
            text=True,
            check=True,
        )
        assert __version__ in result.stdout

    @pytest.mark.sanity
    def test_console_script(self) -> None:
        """The template-polyglot-service script is on PATH and runs."""
        script = shutil.which("template-polyglot-service")
        assert script, "the console script is not installed"
        result = subprocess.run(
            [script, "--help"], capture_output=True, text=True, check=True
        )
        assert "--log-level" in result.stdout
