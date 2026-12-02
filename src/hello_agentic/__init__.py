# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
Tooling for the markurtz/hello-agentic copier generator.

The package backs the generator's own mise verbs: rendering examples from
the working tree, adopting existing repos, building the render matrix,
rendering org ``.github`` defaults, self-hosting the generator's managed
files, running template migrations and maintaining the committed showcase
snapshots. The Jinja extensions that copier loads at render time live in the
top-level ``extensions`` package instead, because copier imports them by
file path.
"""

from __future__ import annotations

from typing import Annotated

from .render import EXAMPLES_DIR, RENDERS_DIR, ROOT_DIR, example_answers, render_example
from .version import __version__ as _version

__all__ = [
    "EXAMPLES_DIR",
    "RENDERS_DIR",
    "ROOT_DIR",
    "__version__",
    "example_answers",
    "render_example",
]

__version__: Annotated[
    str,
    "The package version identifier string conforming to PEP 440 specifications.",
] = _version
