# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-python project

"""
The hello-agentic-python package.

Python package template with uv, ruff, ty, pytest, a Zensical docs site and a container
image

The package logs through the standard library: every module calls
``logging.getLogger(__name__)``, and only a ``NullHandler`` is attached here, so
importing the package never configures logging for the application that uses
it. The CLI in ``__main__`` sets up rich output.

Example:
    .. code-block:: python

        import hello_agentic_python

        print(hello_agentic_python.__version__)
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
