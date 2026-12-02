# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot-web project

"""
The template-polyglot-web package.

Web-first polyglot template with a root Next.js app, a FastAPI service with a database
and typed client, a Python package, a Rust core, a Tauri desktop app, a Zensical docs
site and container images

The package logs through the standard library: every module calls
``logging.getLogger(__name__)``, and only a ``NullHandler`` is attached here, so
importing the package never configures logging for the application that uses
it. The CLI in ``__main__`` sets up rich output.

Example:
    .. code-block:: python

        import template_polyglot_web

        print(template_polyglot_web.__version__)
"""

from __future__ import annotations

import logging

from .stats import Stats, analyze  # template:demo
from .version import __version__

__all__ = [
    "Stats",  # template:demo
    "__version__",
    "analyze",  # template:demo
]

logging.getLogger(__name__).addHandler(logging.NullHandler())
