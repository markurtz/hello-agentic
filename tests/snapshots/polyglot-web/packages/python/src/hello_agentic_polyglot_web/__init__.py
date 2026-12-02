# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project

"""
The hello-agentic-polyglot-web package.

Web-first polyglot template with a root Next.js app, a FastAPI service with a database
and typed client, a Python package, a Rust core, a Tauri desktop app, a Zensical docs
site and container images

The package logs through the standard library: every module calls
``logging.getLogger(__name__)``, and only a ``NullHandler`` is attached here, so
importing the package never configures logging for the application that uses
it. The CLI in ``__main__`` sets up rich output.

Example:
    .. code-block:: python

        import hello_agentic_polyglot_web

        print(hello_agentic_polyglot_web.__version__)
"""

from __future__ import annotations

import logging

from .stats import Stats, analyze  # hello-agentic:demo
from .version import __version__

__all__ = [
    "Stats",  # hello-agentic:demo
    "__version__",
    "analyze",  # hello-agentic:demo
]

logging.getLogger(__name__).addHandler(logging.NullHandler())
