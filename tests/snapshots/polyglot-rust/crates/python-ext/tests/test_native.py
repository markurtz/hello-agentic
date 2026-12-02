# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot-rust project

"""Tests of the compiled binding, called from Python."""

from __future__ import annotations

import pytest

import template_polyglot_rust_core  # template:demo
from template_polyglot_rust_core import _native

pytestmark = pytest.mark.unit


class TestModule:
    """Test suite for the compiled module itself."""

    @pytest.mark.smoke
    def test_imports(self) -> None:
        """The extension module loads under the binding's package."""
        assert _native.__name__ == "template_polyglot_rust_core._native"


# >>> template:demo
class TestAnalyze:
    """Test suite for the compiled analyze."""

    @pytest.mark.smoke
    def test_counts(self) -> None:
        """Words, characters, lines and the top words come back from Rust."""
        stats = template_polyglot_rust_core.analyze("One two\ntwo three three three\n")
        assert (stats.words, stats.chars, stats.lines) == (6, 30, 2)
        assert stats.top_words[0] == ("three", 3)

    @pytest.mark.sanity
    def test_top_defaults_to_ten(self) -> None:
        """top is optional, like the Python signature."""
        text = " ".join(f"w{i}" for i in range(20))
        assert len(template_polyglot_rust_core.analyze(text).top_words) == 10

    @pytest.mark.regression
    def test_negative_top_is_rejected(self) -> None:
        """A negative top cannot convert to usize and raises OverflowError."""
        with pytest.raises(OverflowError):
            template_polyglot_rust_core.analyze("a", -1)

    @pytest.mark.sanity
    def test_stats_is_frozen(self) -> None:
        """Stats fields are read-only."""
        stats = template_polyglot_rust_core.analyze("a")
        with pytest.raises(AttributeError):
            setattr(stats, "words", 2)  # noqa: B010 - the stubs say read-only


# <<< template:demo
