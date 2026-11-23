# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""Unit tests for example rendering (template_tools/render.py)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from pytest_mock import MockerFixture

from template_tools import render

pytestmark = pytest.mark.unit


class TestExampleAnswers:
    """Test suite for example_answers."""

    @pytest.mark.smoke
    def test_loads_general(self) -> None:
        """The general example's answers load as a mapping."""
        answers = render.example_answers("general")
        assert answers["size"] == "general"
        assert "docs" in answers["blocks"]

    @pytest.mark.sanity
    def test_unknown_lists_known(self) -> None:
        """An unknown example names the examples that exist."""
        with pytest.raises(FileNotFoundError, match=r"known: .*general"):
            render.example_answers("does-not-exist")


class TestRenderExample:
    """Test suite for render_example."""

    @pytest.mark.smoke
    def test_calls_copier(self, tmp_path: Path, mocker: MockerFixture) -> None:
        """copier runs with the example's answers, trust and defaults."""
        run_copy = mocker.patch.object(render, "run_copy")
        output = render.render_example("general", destination=tmp_path / "out")
        assert output == tmp_path / "out"
        kwargs = run_copy.call_args.kwargs
        assert kwargs["data"] == render.example_answers("general")
        assert kwargs["unsafe"] is True
        assert kwargs["defaults"] is True

    @pytest.mark.regression
    def test_clears_stale_output(self, tmp_path: Path, mocker: MockerFixture) -> None:
        """A previous render is removed before rendering again."""
        mocker.patch.object(render, "run_copy")
        stale = tmp_path / "out" / "stale.txt"
        stale.parent.mkdir()
        stale.write_text("old")
        render.render_example("general", destination=tmp_path / "out")
        assert not stale.exists()


class TestRenderEnv:
    """render_env keeps the generator's own virtual environment out of a render."""

    @pytest.mark.regression
    def test_drops_the_generator_venv(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """VIRTUAL_ENV and its bin folder are gone; the offline switches are set."""
        venv = tmp_path / ".venv"
        monkeypatch.setenv("VIRTUAL_ENV", str(venv))
        monkeypatch.setenv("PATH", os.pathsep.join([str(venv / "bin"), "/usr/bin"]))
        env = render.render_env(EXTRA="1")
        assert "VIRTUAL_ENV" not in env
        assert env["PATH"] == "/usr/bin"
        assert env["EXTRA"] == "1"
        assert env["SECURITY_OFFLINE"] == "1"
