# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
# hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file.

"""Find the words two texts share and round-trip their ``Stats`` through JSON."""

import tempfile
from pathlib import Path

from hello_agentic_polyglot_service import Stats, analyze

FIRST = "The cat sat on the mat."
SECOND = "The cat and the hat."


def vocabulary(stats: Stats) -> set[str]:
    """Every distinct word of an analysis that kept all of them."""
    return {word for word, _ in stats.top_words}


def main() -> None:
    """Compare the texts, save both analyses and check what loads back."""
    first = analyze(FIRST, top=len(FIRST))
    second = analyze(SECOND, top=len(SECOND))
    shared = sorted(vocabulary(first) & vocabulary(second))
    print("shared:", ", ".join(shared))
    with tempfile.TemporaryDirectory() as folder:
        saved = []
        for name, stats in (("first", first), ("second", second)):
            path = Path(folder) / f"{name}.json"
            path.write_text(stats.model_dump_json(), encoding="utf-8")
            saved.append(Stats.model_validate_json(path.read_text(encoding="utf-8")))
    assert shared == ["cat", "the"], shared
    assert saved == [first, second]
    print("round trip: ok")


if __name__ == "__main__":
    main()
