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
            "# Rendered from markurtz/template's own blocks by `mise run self`:"
            " change the template, then rerun.\n"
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


class TestManaged:
    """managed tells the render's files from the generator's own."""

    @pytest.mark.smoke
    @pytest.mark.parametrize(
        ("path", "expected"),
        [
            (".github/workflows/pr.yml", True),
            ("mise.toml", True),
            ("README.md", False),
            ("docs/index.md", False),
            ("docs/.scripts/macros.py", True),
            (".config/mise/conf.d/generator.toml", False),
            (".config/mise/conf.d/core.toml", True),
        ],
    )
    def test_paths(self, path: str, expected: bool) -> None:
        """Each path lands on the side its glob says."""
        assert selfhost.managed(path) is expected


class TestSelfHost:
    """self_host writes and checks files, keeping gen's regions."""

    @pytest.fixture
    def render(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
        """A render with a managed file holding a gen region, and a seed."""
        render = tmp_path / "render"
        render.mkdir()
        (render / "a.md").write_text(
            "top\n<!-- >>> repo:gen -->\n<!-- <<< repo:gen -->\nend\n", encoding="utf-8"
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
        filled = "top\n<!-- >>> repo:gen -->\nmade by gen\n<!-- <<< repo:gen -->\nend\n"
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
