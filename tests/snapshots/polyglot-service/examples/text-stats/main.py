# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
# hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file.

"""Count words, characters and lines with ``hello_agentic_polyglot_service.analyze``."""

from hello_agentic_polyglot_service import analyze

TEXT = "The cat and the hat.\nThe end."


def main() -> None:
    """Analyze the text, print the counts and check them."""
    # --8<-- [start:run]
    stats = analyze(TEXT, top=2)
    print(f"{stats.words} words, {stats.chars} characters, {stats.lines} lines")
    for word, count in stats.top_words:
        print(f"{count:>3}  {word}")
    # --8<-- [end:run]
    assert (stats.words, stats.chars, stats.lines) == (7, 29, 2), stats
    assert stats.top_words == [("the", 3), ("and", 1)], stats.top_words


if __name__ == "__main__":
    main()
