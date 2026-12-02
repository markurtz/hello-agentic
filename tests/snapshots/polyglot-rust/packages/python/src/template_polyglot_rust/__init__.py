# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot-rust project

"""
The template-polyglot-rust package.

Rust-first polyglot template with a root Rust crate, a CLI, a Python package and PyO3
binding, a WebAssembly package, a Zensical docs site and a container image

The package logs through the standard library: every module calls
``logging.getLogger(__name__)``, and only a ``NullHandler`` is attached here, so
importing the package never configures logging for the application that uses
it. The CLI in ``__main__`` sets up rich output.

Example:
    .. code-block:: python

        import template_polyglot_rust

        print(template_polyglot_rust.__version__)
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
