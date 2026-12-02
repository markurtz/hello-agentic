# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-rust project
# hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file.

"""The compiled core and the pure-Python fallback give the same results."""

from __future__ import annotations

import subprocess
import sys

import pytest

from hello_agentic_polyglot_rust import stats

pytestmark = pytest.mark.unit

TEXTS = [
    "",
    "one two\nthree\n",
    "b a B c a b",
    "It's the cat's hat, isn't it?",
    "snake_case and CamelCase 42 times",
    "a\r\nb\rc\u2028d\x0be\x85f",
    "Zürich straße ÉCOLE école 東京 東京",
    "  \t  \n\n\n",
]


class TestNative:
    """Test suite for the compiled core behind analyze."""

    @pytest.mark.smoke
    def test_dev_environment_uses_the_core(self) -> None:
        """python:setup installs the fast extra, so tests run the compiled core."""
        pytest.importorskip("hello_agentic_polyglot_rust_core")
        assert stats.NATIVE

    @pytest.mark.sanity
    @pytest.mark.parametrize("text", TEXTS)
    @pytest.mark.parametrize("top", [0, 1, 3, 10])
    def test_same_results_as_python(self, text: str, top: int) -> None:
        """The Rust and Python counts agree on words, characters, lines and ranks."""
        pytest.importorskip("hello_agentic_polyglot_rust_core")
        assert stats.analyze(text, top) == stats.analyze_python(text, top)

    @pytest.mark.regression
    def test_analyze_python_rejects_negative_top(self) -> None:
        """analyze_python rejects negative top just like analyze."""
        with pytest.raises(ValueError, match="top"):
            stats.analyze_python("a", -1)

    @pytest.mark.regression
    def test_huge_top_matches_python(self) -> None:
        """Passing top above usize::MAX matches Python without overflowing."""
        pytest.importorskip("hello_agentic_polyglot_rust_core")
        assert stats.analyze("a b a", 10**20) == stats.analyze_python("a b a", 10**20)

    @pytest.mark.regression
    def test_indic_combining_marks_parity(self) -> None:
        """Python and Rust tokenize Indic vowel signs the same way."""
        pytest.importorskip("hello_agentic_polyglot_rust_core")
        text = "हिन्दी नमस्ते தமிழ்"
        assert stats.analyze(text, 10) == stats.analyze_python(text, 10)

    @pytest.mark.regression
    def test_falls_back_without_the_core(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """With no compiled core, analyze counts in pure Python."""
        monkeypatch.setattr(stats, "_core", None)
        assert stats.analyze("a b a", 1).top_words == [("a", 2)]

    @pytest.mark.regression
    def test_imports_without_the_core(self) -> None:
        """The package imports when the fast extra is missing."""
        code = (
            "import sys; sys.modules['hello_agentic_polyglot_rust_core'] = None; "
            "from hello_agentic_polyglot_rust import stats; print(stats.NATIVE)"
        )
        result = subprocess.run(
            [sys.executable, "-c", code], capture_output=True, text=True, check=True
        )
        assert result.stdout.strip() == "False"
