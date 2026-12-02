# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
# hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file.

"""Fetch a page over HTTPS with ``read_source`` and count its words."""

from hello_agentic_polyglot_service import analyze
from hello_agentic_polyglot_service.sources import read_source

URL = "https://www.rfc-editor.org/rfc/rfc2119.txt"


def main() -> None:
    """Fetch RFC 2119, count it and check the counts are plausible."""
    stats = analyze(read_source(URL), top=10)
    words = [word for word, _ in stats.top_words]
    print(f'RFC 2119: {stats.words} words, "must" among the top 10')
    assert stats.words > 500, stats.words
    assert "must" in words, words


if __name__ == "__main__":
    main()
