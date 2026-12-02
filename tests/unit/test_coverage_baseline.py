# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""Unit tests for the self-hosted core:coverage-baseline task."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

pytestmark = pytest.mark.unit

SCRIPT = (
    Path(__file__).resolve().parents[2] / ".config/mise/tasks/core/coverage-baseline"
)


def _load_task() -> ModuleType:
    """Import .config/mise/tasks/core/coverage-baseline by path."""
    loader = importlib.machinery.SourceFileLoader("_coverage_baseline", str(SCRIPT))
    spec = importlib.util.spec_from_loader("_coverage_baseline", loader)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


def _run(
    monkeypatch: pytest.MonkeyPatch,
    root: Path,
    *argv: str,
) -> int:
    """Run coverage-baseline main() isolated under ``root``."""
    task = _load_task()
    monkeypatch.setattr(task, "ROOT", root)
    monkeypatch.setattr(task, "BASELINE", root / ".coverage-baseline.json")
    monkeypatch.setattr(sys, "argv", ["coverage-baseline", *argv])
    for key in ("usage_write", "usage_force", "usage_block"):
        monkeypatch.delenv(key, raising=False)
    return int(task.main())


def _write_cov(root: Path, block: str, total: float) -> None:
    cov = root / "coverage"
    cov.mkdir(parents=True, exist_ok=True)
    (cov / f"{block}.json").write_text(
        json.dumps({"total": total}) + "\n", encoding="utf-8"
    )


class TestCoverageBaseline:
    """Test suite for check mode, bidirectional deadband (--write), and --force."""

    @pytest.mark.smoke
    def test_check_passes_within_tolerance_including_exact_boundary(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """A drop up to 0.5 points passes cleanly, avoiding IEEE-754 false fails."""
        (tmp_path / ".coverage-baseline.json").write_text(
            json.dumps({"python": 80.6}) + "\n", encoding="utf-8"
        )
        _write_cov(tmp_path, "python", 80.1)
        assert _run(monkeypatch, tmp_path, "python") == 0
        out = capsys.readouterr().out
        assert "python 80.1% (baseline 80.6%)" in out

    @pytest.mark.smoke
    def test_check_fails_when_drop_exceeds_tolerance(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """A drop greater than 0.5 points returns 1 with an error annotation."""
        (tmp_path / ".coverage-baseline.json").write_text(
            json.dumps({"rust": 80.6}) + "\n", encoding="utf-8"
        )
        _write_cov(tmp_path, "rust", 80.0)
        assert _run(monkeypatch, tmp_path, "rust") == 1
        out = capsys.readouterr().out
        assert "::error::rust coverage fell 0.6 points" in out

    @pytest.mark.sanity
    def test_missing_report_or_entry_warns_without_failing(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """Missing coverage JSON or baseline entries emit warnings and exit 0."""
        _write_cov(tmp_path, "python", 91.2)
        assert _run(monkeypatch, tmp_path, "python", "rust") == 0
        out = capsys.readouterr().out
        assert "no coverage/rust.json" in out
        assert "has no python entry yet" in out

    @pytest.mark.sanity
    def test_write_initializes_and_tracks_bidirectional_deadband(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """Write initializes keys and updates >=0.5 shifts in both directions."""
        _write_cov(tmp_path, "python", 80.14)
        assert _run(monkeypatch, tmp_path, "--write", "python") == 0
        baseline_file = tmp_path / ".coverage-baseline.json"
        assert json.loads(baseline_file.read_text(encoding="utf-8")) == {"python": 80.1}

        # Noise within +/-0.4 leaves file bytes untouched.
        for delta_value in (80.5, 79.7, 80.1):
            _write_cov(tmp_path, "python", delta_value)
            before = baseline_file.read_text(encoding="utf-8")
            assert _run(monkeypatch, tmp_path, "--write", "python") == 0
            assert baseline_file.read_text(encoding="utf-8") == before
            assert "unchanged" in capsys.readouterr().out

        # Exact +0.5 gain raises the baseline.
        _write_cov(tmp_path, "python", 80.6)
        assert _run(monkeypatch, tmp_path, "--write", "python") == 0
        assert json.loads(baseline_file.read_text(encoding="utf-8")) == {"python": 80.6}
        assert "80.1% -> 80.6%" in capsys.readouterr().out

        # Exact -0.5 and larger drops lower the baseline cleanly.
        _write_cov(tmp_path, "python", 80.1)
        assert _run(monkeypatch, tmp_path, "--write", "python") == 0
        assert json.loads(baseline_file.read_text(encoding="utf-8")) == {"python": 80.1}
        assert "80.6% -> 80.1%" in capsys.readouterr().out

        _write_cov(tmp_path, "python", 78.5)
        assert _run(monkeypatch, tmp_path, "--write", "python") == 0
        assert json.loads(baseline_file.read_text(encoding="utf-8")) == {"python": 78.5}
        assert "80.1% -> 78.5%" in capsys.readouterr().out

    @pytest.mark.regression
    def test_write_force_resets_downward_or_sub_tolerance(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """--write --force updates the baseline even when coverage drops."""
        baseline_file = tmp_path / ".coverage-baseline.json"
        baseline_file.write_text(json.dumps({"python": 85.0}) + "\n", encoding="utf-8")
        _write_cov(tmp_path, "python", 82.4)
        assert _run(monkeypatch, tmp_path, "--write", "--force", "python") == 0
        assert json.loads(baseline_file.read_text(encoding="utf-8")) == {"python": 82.4}
        assert "(forced)" in capsys.readouterr().out

    @pytest.mark.regression
    def test_usage_block_shlex_and_rejects_boolean_total(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """Boolean total values are ignored and usage_block splits via shlex."""
        task = _load_task()
        monkeypatch.setattr(task, "ROOT", tmp_path)
        monkeypatch.setattr(task, "BASELINE", tmp_path / ".coverage-baseline.json")
        monkeypatch.setattr(sys, "argv", ["coverage-baseline"])
        monkeypatch.delenv("usage_write", raising=False)
        monkeypatch.delenv("usage_force", raising=False)
        monkeypatch.setenv("usage_block", "'python' rust")
        cov = tmp_path / "coverage"
        cov.mkdir()
        (cov / "python.json").write_text(
            json.dumps({"total": True}) + "\n", encoding="utf-8"
        )
        _write_cov(tmp_path, "rust", 88.0)
        assert task.main() == 0
        out = capsys.readouterr().out
        assert "no coverage/python.json" in out
        assert "has no rust entry yet" in out
