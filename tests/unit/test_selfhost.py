# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""Unit tests for the self-hosting overlay (src/template_tools/selfhost.py)."""

from __future__ import annotations

from pathlib import Path

import pytest

from template_tools import selfhost

pytestmark = pytest.mark.unit


class TestSelfFiles:
    """self_files applies each overlay to the rendered text."""

    @pytest.fixture
    def render(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
        """A fake render with one-line and multi-line arrays."""
        (tmp_path / "a.toml").write_text(
            "# SPDX-FileCopyrightText: Copyright contributors to the template project\n"
            "# Managed by markurtz/template (version in .copier-answers.yml) — kept\n"
            'exclude = ["x"]\n',
            encoding="utf-8",
        )
        (tmp_path / "b.toml").write_text(
            'extend-exclude = [\n  "x",\n]\n', encoding="utf-8"
        )
        monkeypatch.setattr(
            selfhost,
            "SELF_HOSTED",
            {
                "a.toml": selfhost.Overlay(
                    extend={"exclude": ("y",)}, append="z = 1\n"
                ),
                "b.toml": selfhost.Overlay(extend={"extend-exclude": ("y",)}),
            },
        )
        return tmp_path

    @pytest.mark.smoke
    def test_overlays(self, render: Path) -> None:
        """Arrays grow in their own style, headers name the generator, text appends."""
        files = selfhost.self_files(render)
        assert files["a.toml"] == (
            "# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template"
            " project\n"
            "# Managed by markurtz/template (its own render): change the template,"
            " then run `mise run self`.\n"
            'exclude = ["x", "y"]\n'
            "z = 1\n"
        )
        assert files["b.toml"] == 'extend-exclude = [\n  "x",\n  "y",\n]\n'

    @pytest.mark.regression
    def test_missing_array(self, render: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """An overlay for an array the render dropped fails loudly."""
        overlay = selfhost.Overlay(extend={"gone": ("y",)})
        monkeypatch.setattr(selfhost, "SELF_HOSTED", {"b.toml": overlay})
        with pytest.raises(ValueError, match="no gone array"):
            selfhost.self_files(render)

    @pytest.mark.sanity
    def test_replace(self, render: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """A replace pair rewrites its text, and fails when the text is gone."""
        overlay = selfhost.Overlay(replace=(('"x"', '"w"'),))
        monkeypatch.setattr(selfhost, "SELF_HOSTED", {"b.toml": overlay})
        assert (
            selfhost.self_files(render)["b.toml"] == 'extend-exclude = [\n  "w",\n]\n'
        )
        overlay = selfhost.Overlay(replace=(("nowhere", "w"),))
        monkeypatch.setattr(selfhost, "SELF_HOSTED", {"b.toml": overlay})
        with pytest.raises(ValueError, match="no 'nowhere' to replace"):
            selfhost.self_files(render)

    @pytest.mark.sanity
    def test_project_owned(self, render: Path) -> None:
        """Project-owned files become seeds; the demo package and tests are left out."""
        (render / "README.md").write_text("# Readme\n", encoding="utf-8")
        (render / "src/pkg").mkdir(parents=True)
        (render / "src/pkg/stats.py").write_text("x = 1\n", encoding="utf-8")
        files = selfhost.self_files(render)
        assert files["README.md"] == selfhost.Seed("# Readme\n")
        assert "src/pkg/stats.py" not in files

    @pytest.mark.regression
    def test_html_managed_line_rewritten(
        self, render: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """HTML comment headers from managed_html() also rewrite for self-hosting."""
        lic = "-".join(("SPDX", "License", "Identifier")) + ": Apache-2.0"
        copy = "-".join(("SPDX", "FileCopyrightText")) + ": Copyright contributors to"
        (render / "guide.md").write_text(
            "<!--\n"
            f"{lic}\n"
            f"{copy} the template project\n"
            "Managed by markurtz/template (version in .copier-answers.yml)"
            " — local edits are kept by copier update but may conflict\n"
            "-->\n"
            "# Guide\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(selfhost, "SELF_HOSTED", {})
        files = selfhost.self_files(render)
        assert files["guide.md"] == (
            "<!--\n"
            f"{lic}\n"
            f"{copy} the markurtz/template project\n"
            "Managed by markurtz/template (its own render): change the template,"
            " then run `mise run self`.\n"
            "-->\n"
            "# Guide\n"
        )

    @pytest.mark.regression
    def test_single_line_html_managed_line_rewritten(
        self, render: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Single-line HTML comment headers preserve the closing delimiter."""
        (render / "note.md").write_text(
            "<!-- Managed by markurtz/template (version in .copier-answers.yml) -->\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(selfhost, "SELF_HOSTED", {})
        files = selfhost.self_files(render)
        assert files["note.md"] == (
            "<!-- Managed by markurtz/template (its own render): change the template,"
            " then run `mise run self`. -->\n"
        )

    @pytest.mark.sanity
    def test_ci_overlay_sets_fetch_depth_zero(self) -> None:
        """The generator ci.yml overlay sets fetch-depth: 0 on python-test only."""
        overlay = selfhost.SELF_HOSTED[".github/workflows/ci.yml"]
        assert overlay.replace_re
        sample = (
            "  python-test:\n"
            "    steps:\n"
            "      # Depth 2 keeps the PR merge commit's base parent"
            " for changed-line unit coverage.\n"
            "      - uses: actions/checkout@deadbeef # v7.0.1\n"
            "        with:\n"
            "          persist-credentials: false\n"
            "          fetch-depth: 2\n"
            "  python-cov:\n"
            "    steps:\n"
            "      # Depth 2 keeps the PR merge commit's base parent when available.\n"
            "      - uses: actions/checkout@deadbeef # v7.0.1\n"
            "        with:\n"
            "          persist-credentials: false\n"
            "          fetch-depth: 2\n"
        )
        updated = selfhost._overlay(".github/workflows/ci.yml", sample)
        assert "fetch-depth: 0\n  python-cov:" in updated
        assert updated.endswith("fetch-depth: 2\n")


class TestManaged:
    """managed tells the render's files from the generator's own."""

    @pytest.mark.smoke
    @pytest.mark.parametrize(
        ("path", "expected"),
        [
            (".github/workflows/pr.yml", True),
            (".config/mise/config.toml", True),
            ("README.md", False),
            ("docs/index.md", False),
            ("docs/.scripts/macros.py", True),
            (".config/mise/conf.d/generator.toml", False),
            (".config/mise/conf.d/core.toml", True),
            (".github/settings.toml", True),
        ],
    )
    def test_paths(self, path: str, expected: bool) -> None:
        """Each path lands on the side its glob says."""
        assert selfhost.managed(path) is expected

    @pytest.mark.sanity
    def test_settings_overlay(self) -> None:
        """Root .github/settings.toml uses the SELF_HOSTED overlay."""
        assert ".github/settings.toml" not in selfhost.PROJECT_OWNED
        overlay = selfhost.SELF_HOSTED[".github/settings.toml"]
        assert overlay.extend["local_workflows"] == ("generator.yml",)


class TestSelfHost:
    """self_host writes and checks files, keeping gen's regions."""

    @pytest.fixture
    def render(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
        """A render with a managed file holding a gen region, and a seed."""
        render = tmp_path / "render"
        render.mkdir()
        (render / "a.md").write_text(
            "top\n<!-- >>> template:repo-gen -->\n"
            "<!-- <<< template:repo-gen -->\nend\n",
            encoding="utf-8",
        )
        (render / "run").write_text("#!/bin/sh\n", encoding="utf-8")
        (render / "run").chmod(0o755)
        (render / "README.md").write_text("seed\n", encoding="utf-8")

        def fake_render(destination: Path, **_: object) -> Path:
            return render

        monkeypatch.setattr(selfhost, "render_self", fake_render)
        monkeypatch.setattr(selfhost, "SELF_HOSTED", {})
        return render

    @pytest.mark.smoke
    def test_write_then_check(self, render: Path, tmp_path: Path) -> None:
        """A first run writes everything; a check after it finds nothing."""
        root = tmp_path / "root"
        root.mkdir()
        assert sorted(selfhost.self_host(root=root)) == [
            "wrote README.md",
            "wrote a.md",
            "wrote run",
        ]
        assert (root / "run").stat().st_mode & 0o111
        assert selfhost.self_host(check=True, root=root) == []

    @pytest.mark.sanity
    def test_regions_kept(self, render: Path, tmp_path: Path) -> None:
        """Region bodies written by gen never count as drift and survive a rewrite."""
        root = tmp_path / "root"
        root.mkdir()
        selfhost.self_host(root=root)
        filled = (
            "top\n<!-- >>> template:repo-gen -->\n"
            "made by gen\n"
            "<!-- <<< template:repo-gen -->\nend\n"
        )
        (root / "a.md").write_text(filled, encoding="utf-8")
        (root / "README.md").write_text("our own words\n", encoding="utf-8")
        assert selfhost.self_host(check=True, root=root) == []
        (root / "a.md").write_text(filled.replace("top", "edited"), encoding="utf-8")
        assert selfhost.self_host(check=True, root=root) == [
            "a.md differs from the render"
        ]
        selfhost.self_host(root=root)
        assert (root / "a.md").read_text(encoding="utf-8") == filled
        assert (root / "README.md").read_text(encoding="utf-8") == "our own words\n"

    @pytest.mark.regression
    def test_prose_marker_mentions_not_treated_as_region(
        self, render: Path, tmp_path: Path
    ) -> None:
        """Docstrings or regexes naming >>>/<<< markers still update on self."""
        (render / "script.py").write_text(
            '"""\nUses ``<!-- >>> template:<name> -->``.\n"""\n'
            "X = 2\n"
            'RE = r"<!-- <<< template:{name} -->"\n',
            encoding="utf-8",
        )
        root = tmp_path / "root"
        root.mkdir()
        selfhost.self_host(root=root)
        (root / "script.py").write_text(
            (render / "script.py")
            .read_text(encoding="utf-8")
            .replace("X = 2", "X = 1"),
            encoding="utf-8",
        )
        assert selfhost.self_host(check=True, root=root) == [
            "script.py differs from the render"
        ]
        selfhost.self_host(root=root)
        assert "X = 2" in (root / "script.py").read_text(encoding="utf-8")

    @pytest.mark.sanity
    def test_hash_region_kept(self, render: Path, tmp_path: Path) -> None:
        """Hash-commented # >>> template:repo-gen regions are preserved by self."""
        (render / "cfg.toml").write_text(
            "top = 1\n# >>> template:repo-gen\n# <<< template:repo-gen\n",
            encoding="utf-8",
        )
        root = tmp_path / "root"
        root.mkdir()
        selfhost.self_host(root=root)
        filled = (
            "top = 1\n# >>> template:repo-gen\nname = 'x'\n# <<< template:repo-gen\n"
        )
        (root / "cfg.toml").write_text(filled, encoding="utf-8")
        assert selfhost.self_host(check=True, root=root) == []

    @pytest.mark.sanity
    def test_orphan_detected_and_removed(self, render: Path, tmp_path: Path) -> None:
        """Flagged orphans report on check and unlink on write."""
        root = tmp_path / "root"
        root.mkdir()
        selfhost.self_host(root=root)
        orphan = root / ".github/workflows/stale.yml"
        orphan.parent.mkdir(parents=True, exist_ok=True)
        orphan.write_text(f"# {selfhost.SELF_NOTICE}\nname: stale\n", encoding="utf-8")
        project = root / "notes.md"
        project.write_text("# user file\n", encoding="utf-8")
        assert selfhost.self_host(check=True, root=root) == [
            ".github/workflows/stale.yml is orphaned (no longer rendered)"
        ]
        log = selfhost.self_host(root=root)
        assert "removed orphan .github/workflows/stale.yml" in log
        assert not orphan.exists()
        assert project.is_file()
