# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
# template:demo-file: `mise run template:strip` removes this file.

"""End-to-end tests: the scripts under examples/ run as documented."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.e2e

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"


class TestTextStats:
    """Test suite for examples/text-stats."""

    @pytest.mark.smoke
    def test_report(self, tmp_path: Path) -> None:
        """report.py prints the counts and the most common word."""
        sample = tmp_path / "sample.txt"
        sample.write_text("the cat and the hat\n", encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(EXAMPLES / "text-stats" / "report.py"), str(sample)],
            capture_output=True,
            text=True,
            check=True,
        )
        assert result.stdout.startswith("5 words, 20 characters, 1 lines")
        assert "2  the" in result.stdout
