# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
# Managed by markurtz/template (version in .copier-answers.yml) — local edits are kept by copier update but may conflict

"""
Collect the Python code samples in README.md and docs/ as tests (test-docs).

Sybil runs every ``python`` fenced block in order, sharing one namespace per
file, so a later block can use names an earlier one defined. Put
``<!-- skip: next -->`` before a block that should not run, such as one that
needs the network. ``mise run test-docs`` runs these; the tier folders under
``tests/`` never collect Markdown.
"""

from __future__ import annotations

from sybil import Sybil
from sybil.parsers.markdown import PythonCodeBlockParser, SkipParser

pytest_collect_file = Sybil(
    parsers=[PythonCodeBlockParser(), SkipParser()],
    patterns=["README.md", "docs/**/*.md"],
    # Generated pages (docs:gen, agents:gen) are not hand-written samples.
    excludes=[
        "docs/api/**",
        "docs/community/agents/**",
        "docs/examples/**",
        "docs/packages/**",
        "docs/reference/**",
    ],
).pytest()
