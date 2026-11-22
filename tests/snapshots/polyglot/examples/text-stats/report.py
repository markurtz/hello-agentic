# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
# template:demo-file: `mise run template:strip` removes this file.

"""Print a short text report for a file or URL with the template_polyglot API."""

from __future__ import annotations

import argparse

from template_polyglot import analyze
from template_polyglot.sources import read_source


def main() -> None:
    """Parse the arguments and print the report."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="A file path or an http(s) URL.")
    parser.add_argument("--top", type=int, default=3, help="Common words to list.")
    args = parser.parse_args()
    stats = analyze(read_source(args.source), top=args.top)
    print(f"{stats.words} words, {stats.chars} characters, {stats.lines} lines")
    for word, count in stats.top_words:
        print(f"{count:>6}  {word}")


if __name__ == "__main__":
    main()
