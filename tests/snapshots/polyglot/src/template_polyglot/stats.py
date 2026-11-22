# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
# template:demo-file: `mise run template:strip` removes this file.

"""
Text statistics: the demo feature every showcase shares.

``analyze`` counts the words, characters and lines of a text and ranks its
most common words. Words are runs of letters, digits, underscores and
apostrophes, compared case-insensitively.

With the ``fast`` extra installed, the counting runs in the compiled Rust core
(``template_polyglot_core``), which gives the same results; :data:`NATIVE` says
which one is in use.

Example:
    .. code-block:: python

        from template_polyglot import analyze

        stats = analyze("the cat and the hat")
        assert stats.words == 5
        assert stats.top_words[0] == ("the", 2)
"""

from __future__ import annotations

import logging
import re
from collections import Counter
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

__all__ = ["NATIVE", "WORD_PATTERN", "Stats", "analyze", "analyze_python"]

WORD_PATTERN: Annotated[
    re.Pattern[str],
    "What counts as a word: letters, digits, underscores and apostrophes.",
] = re.compile(r"[\w']+")

logger = logging.getLogger(__name__)

try:
    import template_polyglot_core as _core
except ImportError:  # the fast extra is not installed
    _core = None

NATIVE: Annotated[
    bool, "Whether analyze runs in the compiled core (template_polyglot_core)."
] = _core is not None


class Stats(BaseModel):
    """Counts for one text; ``top_words`` is most common first, ties alphabetical."""

    model_config = ConfigDict(frozen=True)

    words: Annotated[int, Field(ge=0, description="Number of words.")]
    chars: Annotated[int, Field(ge=0, description="Number of characters.")]
    lines: Annotated[int, Field(ge=0, description="Number of lines.")]
    top_words: Annotated[
        list[tuple[str, int]],
        Field(description="The most common words with their counts."),
    ]


def analyze(text: str, top: int = 10) -> Stats:
    """
    Count the words, characters and lines of a text.

    :param text: The text to analyze.
    :param top: How many of the most common words to return.
    :returns: The text's statistics.
    :raises ValueError: If ``top`` is negative.
    """
    if top < 0:
        raise ValueError(f"top must be zero or more, got {top}")
    if _core is not None:
        native = _core.analyze(text, top)
        return Stats(
            words=native.words,
            chars=native.chars,
            lines=native.lines,
            top_words=native.top_words,
        )
    return analyze_python(text, top)


def analyze_python(text: str, top: int = 10) -> Stats:
    """
    Count like :func:`analyze`, always in pure Python.

    :param text: The text to analyze.
    :param top: How many of the most common words to return; zero or more.
    :returns: The text's statistics.
    """
    words = [word.lower() for word in WORD_PATTERN.findall(text)]
    counts = Counter(words)
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:top]
    logger.debug("analyzed %d characters, %d distinct words", len(text), len(counts))
    return Stats(
        words=len(words),
        chars=len(text),
        lines=len(text.splitlines()),
        top_words=ranked,
    )
