# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
# hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file.

"""List the most common words of a file with ``read_source`` and ``analyze``."""

from pathlib import Path

from hello_agentic_polyglot_service import analyze
from hello_agentic_polyglot_service.sources import read_source

SAMPLE = Path(__file__).resolve().parent / "sample.txt"


def main() -> None:
    """Rank the sample's words, print the top three and check them."""
    # --8<-- [start:run]
    stats = analyze(read_source(str(SAMPLE)), top=3)
    for word, count in stats.top_words:
        print(f"{count:>3}  {word}")
    # --8<-- [end:run]
    assert stats.top_words == [("the", 3), ("dog", 2), ("brown", 1)], stats.top_words


if __name__ == "__main__":
    main()
