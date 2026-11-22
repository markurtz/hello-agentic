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
