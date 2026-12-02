# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot-service project

"""
The template-polyglot-service package.

Python-first service polyglot template with a root Python package, a FastAPI service
with a database, marimo notebooks, a Zensical docs site and container images

The package logs through the standard library: every module calls
``logging.getLogger(__name__)``, and only a ``NullHandler`` is attached here, so
importing the package never configures logging for the application that uses
it. The CLI in ``__main__`` sets up rich output.

Example:
    .. code-block:: python

        import template_polyglot_service

        print(template_polyglot_service.__version__)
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
