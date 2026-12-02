# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot project
# hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file.

"""Unit tests for text statistics (src/hello_agentic_polyglot/stats.py)."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st
from pydantic import ValidationError

from hello_agentic_polyglot.stats import Stats, analyze

pytestmark = pytest.mark.unit


class TestAnalyze:
    """Test suite for analyze."""

    @pytest.mark.smoke
    def test_counts(self) -> None:
        """Words, characters and lines are counted."""
        stats = analyze("one two\nthree\n")
        assert (stats.words, stats.chars, stats.lines) == (3, 14, 2)

    @pytest.mark.sanity
    def test_top_words_rank_by_count_then_name(self) -> None:
        """Ties are broken alphabetically and case is ignored."""
        stats = analyze("b a B c a b", top=2)
        assert stats.top_words == [("b", 3), ("a", 2)]

    @pytest.mark.sanity
    @pytest.mark.parametrize(
        ("text", "expected"),
        [("", 0), ("   ", 0), ("it's", 1), ("snake_case word", 2), ("a-b", 2)],
    )
    def test_word_boundaries(self, text: str, expected: int) -> None:
        """Apostrophes and underscores join words; punctuation splits them."""
        assert analyze(text).words == expected

    @pytest.mark.regression
    def test_negative_top_is_refused(self) -> None:
        """A negative top is an error, not an empty list."""
        with pytest.raises(ValueError, match="top must be zero or more"):
            analyze("x", top=-1)

    @pytest.mark.regression
    @given(st.text())
    def test_properties(self, text: str) -> None:
        """For any text the counts are consistent with each other."""
        stats = analyze(text, top=5)
        assert stats.chars == len(text)
        assert sum(count for _, count in stats.top_words) <= stats.words
        assert len(stats.top_words) <= 5


class TestStats:
    """Test suite for the Stats model."""

    @pytest.mark.sanity
    def test_is_frozen(self) -> None:
        """Results cannot be changed after they are computed."""
        stats = analyze("x")
        with pytest.raises(ValidationError):
            setattr(stats, "words", 2)  # noqa: B010 # a typed assignment would not type check

    @pytest.mark.regression
    def test_json_round_trip(self) -> None:
        """The JSON the CLI prints loads back into an equal model."""
        stats = analyze("a b a")
        assert Stats.model_validate_json(stats.model_dump_json()) == stats
