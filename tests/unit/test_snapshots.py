# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""Unit tests for the snapshot helpers (src/template_tools/snapshots.py)."""

from __future__ import annotations

from pathlib import Path

import pytest

from template_tools import snapshots

pytestmark = pytest.mark.unit


class TestNormalize:
    """Test suite for normalize."""

    @pytest.mark.smoke
    def test_commit_and_source_are_masked(self) -> None:
        """The answers file reads the same on any machine and at any commit."""
        text = b"_commit: v0.1.0-3-gabc1234\n_src_path: /Users/me/template\nowner: x\n"
        assert snapshots.normalize(text) == (
            b"_commit: SNAPSHOT\n_src_path: SOURCE\nowner: x\n"
        )

    @pytest.mark.sanity
    def test_managed_header_is_masked(self) -> None:
        """The managed-file header loses its template version."""
        text = b"# Managed by markurtz/template v0.1.0 - local edits are kept\n"
        assert snapshots.normalize(text) == (
            b"# Managed by markurtz/template SNAPSHOT - local edits are kept\n"
        )

    @pytest.mark.regression
    def test_binary_passes_through(self) -> None:
        """Bytes that are not UTF-8 are returned unchanged."""
        assert snapshots.normalize(b"\xff\xfe_commit: x") == b"\xff\xfe_commit: x"


class TestCompareSnapshot:
    """Test suite for compare_snapshot."""

    @pytest.mark.sanity
    def test_reports_each_kind_of_change(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """New, removed, changed and re-moded files each get a line."""
        expected = tmp_path / "snapshots" / "demo"
        rendered = tmp_path / "render"
        for root in (expected, rendered):
            root.mkdir(parents=True)
            (root / "same.txt").write_text("same\n", encoding="utf-8")
            (root / "mode.sh").write_text("true\n", encoding="utf-8")
        (expected / "gone.txt").write_text("x\n", encoding="utf-8")
        (rendered / "added.txt").write_text("x\n", encoding="utf-8")
        (expected / "edit.txt").write_text("old\n", encoding="utf-8")
        (rendered / "edit.txt").write_text("new\n", encoding="utf-8")
        (rendered / "mode.sh").chmod(0o755)
        monkeypatch.setattr(snapshots, "SNAPSHOTS_DIR", tmp_path / "snapshots")
        assert snapshots.compare_snapshot("demo", rendered) == [
            "new file: added.txt",
            "removed file: gone.txt",
            "changed: edit.txt",
            "mode changed: mode.sh",
        ]
