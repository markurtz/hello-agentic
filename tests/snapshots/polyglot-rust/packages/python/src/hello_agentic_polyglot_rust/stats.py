# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-rust project
# hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file.

"""
Text statistics: the demo feature every showcase shares.

``analyze`` counts the words, characters and lines of a text and ranks its
most common words. Words are runs of letters, digits, underscores and
apostrophes, compared case-insensitively.

With the ``fast`` extra installed, the counting runs in the compiled Rust core
(``hello_agentic_polyglot_rust_core``), which gives the same results;
:data:`NATIVE` says which one is in use.

Example:
    .. code-block:: python

        from hello_agentic_polyglot_rust import analyze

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

_OTHER_ALPHABETIC: Annotated[
    str,
    "Unicode Other_Alphabetic characters outside \\w for Rust and JS parity.",
] = (
    r"\u0345\u0363-\u036f\u05b0-\u05bd\u05bf\u05c1-\u05c2\u05c4-\u05c5\u05c7"
    r"\u0610-\u061a\u064b-\u0657\u0659-\u065f\u0670\u06d6-\u06dc\u06e1-\u06e4"
    r"\u06e7-\u06e8\u06ed\u0711\u0730-\u073f\u07a6-\u07b0\u0816-\u0817\u081b-\u0823"
    r"\u0825-\u0827\u0829-\u082c\u08d4-\u08df\u08e3-\u08e9\u08f0-\u0903"
    r"\u093a-\u093b\u093e-\u094c\u094e-\u094f\u0955-\u0957\u0962-\u0963"
    r"\u0981-\u0983\u09be-\u09c4\u09c7-\u09c8\u09cb-\u09cc\u09d7\u09e2-\u09e3"
    r"\u0a01-\u0a03\u0a3e-\u0a42\u0a47-\u0a48\u0a4b-\u0a4c\u0a51\u0a70-\u0a71\u0a75"
    r"\u0a81-\u0a83\u0abe-\u0ac5\u0ac7-\u0ac9\u0acb-\u0acc\u0ae2-\u0ae3"
    r"\u0afa-\u0afc\u0b01-\u0b03\u0b3e-\u0b44\u0b47-\u0b48\u0b4b-\u0b4c"
    r"\u0b56-\u0b57\u0b62-\u0b63\u0b82\u0bbe-\u0bc2\u0bc6-\u0bc8\u0bca-\u0bcc\u0bd7"
    r"\u0c00-\u0c04\u0c3e-\u0c44\u0c46-\u0c48\u0c4a-\u0c4c\u0c55-\u0c56"
    r"\u0c62-\u0c63\u0c81-\u0c83\u0cbe-\u0cc4\u0cc6-\u0cc8\u0cca-\u0ccc"
    r"\u0cd5-\u0cd6\u0ce2-\u0ce3\u0d00-\u0d03\u0d3e-\u0d44\u0d46-\u0d48"
    r"\u0d4a-\u0d4c\u0d57\u0d62-\u0d63\u0d81-\u0d83\u0dcf-\u0dd4\u0dd6\u0dd8-\u0ddf"
    r"\u0df2-\u0df3\u0e31\u0e34-\u0e3a\u0e4d\u0eb1\u0eb4-\u0eb9\u0ebb-\u0ebc\u0ecd"
    r"\u0f71-\u0f83\u0f8d-\u0f97\u0f99-\u0fbc\u102b-\u1036\u1038\u103b-\u103e"
    r"\u1056-\u1059\u105e-\u1060\u1062-\u1064\u1067-\u106d\u1071-\u1074"
    r"\u1082-\u108d\u108f\u109a-\u109d\u1712-\u1713\u1732-\u1733\u1752-\u1753"
    r"\u1772-\u1773\u17b6-\u17c8\u1885-\u1886\u18a9\u1920-\u192b\u1930-\u1938"
    r"\u1a17-\u1a1b\u1a55-\u1a5e\u1a61-\u1a74\u1abf-\u1ac0\u1acc-\u1ace"
    r"\u1b00-\u1b04\u1b35-\u1b43\u1b80-\u1b82\u1ba1-\u1ba9\u1bac-\u1bad"
    r"\u1be7-\u1bf1\u1c24-\u1c36\u1dd3-\u1df4\u24b6-\u24e9\u2de0-\u2dff"
    r"\ua674-\ua67b\ua69e-\ua69f\ua802\ua80b\ua823-\ua827\ua880-\ua881\ua8b4-\ua8c3"
    r"\ua8c5\ua8ff\ua926-\ua92a\ua947-\ua952\ua980-\ua983\ua9b4-\ua9bf\ua9e5"
    r"\uaa29-\uaa36\uaa43\uaa4c-\uaa4d\uaa7b-\uaa7d\uaab0\uaab2-\uaab4\uaab7-\uaab8"
    r"\uaabe\uaaeb-\uaaef\uaaf5\uabe3-\uabea\ufb1e\U00010376-\U0001037a"
    r"\U00010a01-\U00010a03\U00010a05-\U00010a06\U00010a0c-\U00010a0f"
    r"\U00010d24-\U00010d27\U00010eab-\U00010eac\U00011000-\U00011002"
    r"\U00011038-\U00011045\U00011073-\U00011074\U00011080-\U00011082"
    r"\U000110b0-\U000110b8\U000110c2\U00011100-\U00011102\U00011127-\U00011132"
    r"\U00011145-\U00011146\U00011180-\U00011182\U000111b3-\U000111bf"
    r"\U000111ce-\U000111cf\U0001122c-\U00011234\U00011237\U0001123e"
    r"\U000112df-\U000112e8\U00011300-\U00011303\U0001133e-\U00011344"
    r"\U00011347-\U00011348\U0001134b-\U0001134c\U00011357\U00011362-\U00011363"
    r"\U00011435-\U00011441\U00011443-\U00011445\U000114b0-\U000114c1"
    r"\U000115af-\U000115b5\U000115b8-\U000115be\U000115dc-\U000115dd"
    r"\U00011630-\U0001163e\U00011640\U000116ab-\U000116b5\U0001171d-\U0001172a"
    r"\U0001182c-\U00011838\U00011930-\U00011935\U00011937-\U00011938"
    r"\U0001193b-\U0001193c\U00011940\U00011942\U000119d1-\U000119d7"
    r"\U000119da-\U000119df\U000119e4\U00011a01-\U00011a0a\U00011a35-\U00011a39"
    r"\U00011a3b-\U00011a3e\U00011a51-\U00011a5b\U00011a8a-\U00011a97"
    r"\U00011c2f-\U00011c36\U00011c38-\U00011c3e\U00011c92-\U00011ca7"
    r"\U00011ca9-\U00011cb6\U00011d31-\U00011d36\U00011d3a\U00011d3c-\U00011d3d"
    r"\U00011d3f-\U00011d41\U00011d43\U00011d47\U00011d8a-\U00011d8e"
    r"\U00011d90-\U00011d91\U00011d93-\U00011d96\U00011ef3-\U00011ef6\U00016f4f"
    r"\U00016f51-\U00016f87\U00016f8f-\U00016f92\U00016ff0-\U00016ff1\U0001bc9e"
    r"\U0001e000-\U0001e006\U0001e008-\U0001e018\U0001e01b-\U0001e021"
    r"\U0001e023-\U0001e024\U0001e026-\U0001e02a\U0001e947\U0001f130-\U0001f149"
    r"\U0001f150-\U0001f169\U0001f170-\U0001f189"
)

WORD_PATTERN: Annotated[
    re.Pattern[str],
    "What counts as a word: letters, digits, underscores and apostrophes.",
] = re.compile(rf"[\w'{_OTHER_ALPHABETIC}]+")

logger = logging.getLogger(__name__)

try:
    import hello_agentic_polyglot_rust_core as _core
except ImportError:  # the fast extra is not installed
    _core = None

NATIVE: Annotated[
    bool,
    "Whether analyze runs in the compiled core (hello_agentic_polyglot_rust_core).",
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
        native = _core.analyze(text, min(top, len(text)))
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
    :raises ValueError: If ``top`` is negative.
    """
    if top < 0:
        raise ValueError(f"top must be zero or more, got {top}")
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
