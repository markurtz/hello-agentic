# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-python project

"""
The template-python package.

Python package template with uv, ruff, ty, pytest and a Zensical docs site

The package logs through the standard library: every module calls
``logging.getLogger(__name__)``, and only a ``NullHandler`` is attached here, so
importing the package never configures logging for the application that uses
it. The CLI in ``__main__`` sets up rich output (A1.4).
"""

from __future__ import annotations

import logging

from .version import __version__

__all__ = ["__version__"]

logging.getLogger(__name__).addHandler(logging.NullHandler())
