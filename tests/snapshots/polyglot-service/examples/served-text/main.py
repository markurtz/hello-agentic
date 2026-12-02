# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
# hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file.

"""Analyze a text that a Compose service (examples/compose.yaml) serves over HTTP."""

from hello_agentic_polyglot_service import analyze
from hello_agentic_polyglot_service.sources import read_source

URL = "http://127.0.0.1:8765/poem.txt"


def main() -> None:
    """Fetch the poem from the files service and check its counts."""
    stats = analyze(read_source(URL), top=1)
    print(f"served: {stats.words} words")
    assert (stats.words, stats.lines) == (9, 4), stats


if __name__ == "__main__":
    main()
