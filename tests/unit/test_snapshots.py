# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""Unit tests for the snapshot helpers (src/hello_agentic/snapshots.py)."""

from __future__ import annotations

from pathlib import Path

import pytest

from hello_agentic import snapshots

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

    @pytest.mark.regression
    def test_binary_passes_through(self) -> None:
        """Bytes that are not UTF-8 are returned unchanged."""
        assert snapshots.normalize(b"\xff\xfe_commit: x") == b"\xff\xfe_commit: x"

    @pytest.mark.regression
    def test_non_answers_file_keeps_commit_and_src_path(self) -> None:
        """Non-.copier-answers.yml files are never altered by normalize."""
        raw = b"_commit: v0.1.0\n_src_path: /tmp/repo\n"
        assert snapshots.normalize(raw, "docs/notes.md") == raw


class TestCompareSnapshot:
    """Test suite for compare_snapshot."""

    @pytest.mark.sanity
    def test_missing_snapshot_reports_all_new(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Comparing against a missing snapshot directory lists every file as new."""
        rendered = tmp_path / "render"
        rendered.mkdir()
        (rendered / "a.txt").write_text("a\n", encoding="utf-8")
        monkeypatch.setattr(snapshots, "SNAPSHOTS_DIR", tmp_path / "snapshots")
        assert snapshots.compare_snapshot("demo", rendered) == ["new file: a.txt"]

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


class TestTreeFiles:
    """Test suite for tree_files."""

    @pytest.mark.regression
    @pytest.mark.parametrize("dirname", [".venv", "node_modules", "target"])
    def test_raises_on_forbidden_artifact_dirs(
        self, tmp_path: Path, dirname: str
    ) -> None:
        """Unexpected tool artifact directories fail fast instead of walking."""
        artifact = tmp_path / "nested" / dirname
        artifact.mkdir(parents=True)
        (artifact / "junk.txt").write_text("x\n", encoding="utf-8")
        with pytest.raises(ValueError, match=r"unexpected artifact directory"):
            snapshots.tree_files(tmp_path)

    @pytest.mark.sanity
    def test_skips_git_and_symlinks(self, tmp_path: Path) -> None:
        """Git metadata and symlinks are omitted while regular files are normalized."""
        root = tmp_path / "tree"
        root.mkdir()
        (root / ".git").mkdir()
        (root / ".git" / "config").write_text("git\n", encoding="utf-8")
        kept = root / ".copier-answers.yml"
        kept.write_text("_commit: abc\n", encoding="utf-8")
        (root / "link.yml").symlink_to(kept)
        dir_target = tmp_path / "outside"
        dir_target.mkdir()
        (dir_target / "secret.txt").write_text("x\n", encoding="utf-8")
        (root / "dir_link").symlink_to(dir_target)
        assert snapshots.tree_files(root) == {
            ".copier-answers.yml": b"_commit: SNAPSHOT\n"
        }


class TestUpdateSnapshot:
    """Test suite for update_snapshot."""

    @pytest.mark.smoke
    def test_atomic_swap_normalizes_modes_and_answers(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """update_snapshot writes normalized files with 0644/0755 modes."""
        snaps = tmp_path / "snapshots"
        monkeypatch.setattr(snapshots, "SNAPSHOTS_DIR", snaps)

        def fake_render(
            _name: str, *, destination: Path, skip_tasks: bool = False
        ) -> Path:
            assert skip_tasks is True
            destination.mkdir(parents=True, exist_ok=True)
            answers = destination / ".copier-answers.yml"
            answers.write_text("_commit: v1.0.0\n_src_path: /abs\n", encoding="utf-8")
            answers.chmod(0o600)
            script = destination / "run.sh"
            script.write_text("#!/bin/sh\n", encoding="utf-8")
            script.chmod(0o700)
            return destination

        monkeypatch.setattr(snapshots, "render_example", fake_render)
        target = snapshots.update_snapshot("demo")
        assert target == snaps / "demo"
        assert (target / ".copier-answers.yml").read_text(
            encoding="utf-8"
        ) == "_commit: SNAPSHOT\n_src_path: SOURCE\n"
        assert ((target / ".copier-answers.yml").stat().st_mode & 0o777) == 0o644
        assert ((target / "run.sh").stat().st_mode & 0o777) == 0o755

    @pytest.mark.regression
    def test_preserves_existing_snapshot_on_failure(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A failing render or tree scan leaves the prior committed snapshot intact."""
        snaps = tmp_path / "snapshots"
        existing = snaps / "demo"
        existing.mkdir(parents=True)
        (existing / "keep.txt").write_text("original\n", encoding="utf-8")
        monkeypatch.setattr(snapshots, "SNAPSHOTS_DIR", snaps)

        def failing_render(
            _name: str, *, destination: Path, skip_tasks: bool = False
        ) -> Path:
            (destination / ".venv").mkdir(parents=True)
            (destination / ".venv/junk.txt").write_text("bad\n", encoding="utf-8")
            return destination

        monkeypatch.setattr(snapshots, "render_example", failing_render)
        with pytest.raises(ValueError, match="unexpected artifact directory"):
            snapshots.update_snapshot("demo")
        assert (existing / "keep.txt").read_text(encoding="utf-8") == "original\n"
