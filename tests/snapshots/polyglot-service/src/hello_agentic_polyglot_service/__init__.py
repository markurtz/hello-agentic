# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project

"""
The hello-agentic-polyglot-service package.

Python-first service polyglot template with a root Python package, a FastAPI service
with a database, marimo notebooks, a Zensical docs site and container images

The package logs through the standard library: every module calls
``logging.getLogger(__name__)``, and only a ``NullHandler`` is attached here, so
importing the package never configures logging for the application that uses
it. The CLI in ``__main__`` sets up rich output.

Example:
    .. code-block:: python

        import hello_agentic_polyglot_service

        print(hello_agentic_polyglot_service.__version__)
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
