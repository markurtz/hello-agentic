# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""Unit tests for the migration steps (src/template_tools/migrations/)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from template_tools.migrations import steps

pytestmark = pytest.mark.unit

RUN = Path(steps.__file__).with_name("run.py")


def _pins(root: Path, block: str, text: str) -> Path:
    path = root / ".config/mise/conf.d" / f"{block}.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


class TestParseVersion:
    """Test suite for parse_version."""

    @pytest.mark.smoke
    def test_plain(self) -> None:
        """Dotted numbers parse into a comparable tuple."""
        assert steps.parse_version("0.13.9") == (0, 13, 9)
        assert steps.parse_version("26") == (26,)

    @pytest.mark.sanity
    @pytest.mark.parametrize("text", ["latest", "lts", "1.2.3-rc1", "v1.2", ""])
    def test_other_forms(self, text: str) -> None:
        """Anything but plain numbers is left alone."""
        assert steps.parse_version(text) is None


class TestRaisePin:
    """Test suite for raise_pin."""

    @pytest.mark.smoke
    def test_raises_an_old_pin(self, tmp_path: Path) -> None:
        """An older plain pin rises to the floor and the change is reported."""
        path = _pins(tmp_path, "core", 'prek = "0.5.11"\nuv = "0.11.33"\n')
        changes = steps.raise_pin(tmp_path, "core", "uv", "0.13.9")
        assert path.read_text(encoding="utf-8") == 'prek = "0.5.11"\nuv = "0.13.9"\n'
        assert changes == [
            "raised uv in .config/mise/conf.d/core.toml from 0.11.33 to 0.13.9"
        ]

    @pytest.mark.sanity
    def test_table_and_quoted_keys(self, tmp_path: Path) -> None:
        """Quoted keys and inline tables with a version field are read too."""
        path = _pins(
            tmp_path,
            "core",
            '"pipx:copier" = { version = "9.1", uvx_args = "--with x" }\n',
        )
        assert steps.raise_pin(tmp_path, "core", "pipx:copier", "9.19.1")
        assert 'version = "9.19.1", uvx_args' in path.read_text(encoding="utf-8")

    @pytest.mark.sanity
    @pytest.mark.parametrize("pin", ["0.13.9", "1.0.0", "latest"])
    def test_keeps_new_or_symbolic_pins(self, tmp_path: Path, pin: str) -> None:
        """A pin at or above the floor, or not a plain version, is untouched."""
        path = _pins(tmp_path, "core", f'uv = "{pin}"\n')
        assert steps.raise_pin(tmp_path, "core", "uv", "0.13.9") == []
        assert path.read_text(encoding="utf-8") == f'uv = "{pin}"\n'

    @pytest.mark.sanity
    def test_missing_file_or_tool(self, tmp_path: Path) -> None:
        """No pin file, or no pin for the tool, changes nothing."""
        assert steps.raise_pin(tmp_path, "core", "uv", "0.13.9") == []
        _pins(tmp_path, "core", 'prek = "0.5.11"\n')
        assert steps.raise_pin(tmp_path, "core", "uv", "0.13.9") == []

    @pytest.mark.regression
    def test_prefix_names_do_not_match(self, tmp_path: Path) -> None:
        """Raising ``uv`` never touches a tool whose name only ends in uv."""
        path = _pins(tmp_path, "core", '"pipx:uv" = "0.1"\n')
        assert steps.raise_pin(tmp_path, "core", "uv", "0.13.9") == []
        assert path.read_text(encoding="utf-8") == '"pipx:uv" = "0.1"\n'

    @pytest.mark.regression
    def test_idempotent(self, tmp_path: Path) -> None:
        """A second run finds nothing to do."""
        _pins(tmp_path, "core", 'uv = "0.11.33"\n')
        assert steps.raise_pins(tmp_path)
        assert steps.raise_pins(tmp_path) == []


class TestMoveTestsPython:
    """Test suite for move_tests_python."""

    @pytest.mark.smoke
    def test_moves_tiers(self, tmp_path: Path) -> None:
        """Each tier moves up a level and tests/python/ goes away."""
        (tmp_path / "tests/python/unit").mkdir(parents=True)
        (tmp_path / "tests/python/unit/test_a.py").write_text("a", encoding="utf-8")
        (tmp_path / "tests/python/conftest.py").write_text("c", encoding="utf-8")
        changes = steps.move_tests_python(tmp_path)
        assert (tmp_path / "tests/unit/test_a.py").read_text(encoding="utf-8") == "a"
        assert (tmp_path / "tests/conftest.py").is_file()
        assert not (tmp_path / "tests/python").exists()
        assert changes[-1] == "removed the empty tests/python/"

    @pytest.mark.sanity
    def test_merges_and_keeps_conflicts(self, tmp_path: Path) -> None:
        """Existing folders merge; a differing file stays put and is reported."""
        (tmp_path / "tests/python/unit").mkdir(parents=True)
        (tmp_path / "tests/unit").mkdir(parents=True)
        (tmp_path / "tests/python/unit/test_new.py").write_text("n", encoding="utf-8")
        (tmp_path / "tests/python/unit/test_same.py").write_text("s", encoding="utf-8")
        (tmp_path / "tests/unit/test_same.py").write_text("s", encoding="utf-8")
        (tmp_path / "tests/python/unit/test_diff.py").write_text("1", encoding="utf-8")
        (tmp_path / "tests/unit/test_diff.py").write_text("2", encoding="utf-8")
        changes = steps.move_tests_python(tmp_path)
        assert (tmp_path / "tests/unit/test_new.py").is_file()
        assert not (tmp_path / "tests/python/unit/test_same.py").exists()
        assert (tmp_path / "tests/python/unit/test_diff.py").is_file()
        assert any(
            line.startswith("kept tests/python/unit/test_diff.py") for line in changes
        )

    @pytest.mark.regression
    def test_nothing_to_move(self, tmp_path: Path) -> None:
        """Without tests/python/, the step does nothing."""
        assert steps.move_tests_python(tmp_path) == []


class TestRunScript:
    """Test suite for run.py, the entry point copier calls."""

    @pytest.mark.sanity
    def test_runs_standalone(self, tmp_path: Path) -> None:
        """run.py works with a bare Python and prints what it changed."""
        _pins(tmp_path, "core", 'uv = "0.11.33"\n')
        result = subprocess.run(
            [sys.executable, "-I", str(RUN), "raise-pins", "move-tests-python"],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stderr
        assert "migration raise-pins: raised uv" in result.stdout

    @pytest.mark.sanity
    def test_unknown_step(self, tmp_path: Path) -> None:
        """An unknown step exits with a usage error."""
        result = subprocess.run(
            [sys.executable, "-I", str(RUN), "rename-everything"],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 2
