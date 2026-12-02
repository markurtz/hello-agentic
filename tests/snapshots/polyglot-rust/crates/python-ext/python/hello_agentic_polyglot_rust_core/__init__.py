# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-rust project

"""
The compiled core of hello-agentic-polyglot-rust.

The functions here run in Rust. ``hello_agentic_polyglot_rust`` uses them when this
package is installed, and its pure-Python code otherwise. Install it with the
package's ``fast`` extra: ``pip install "hello-agentic-polyglot-rust[fast]"``.
# >>> hello-agentic:demo

Example:
    .. code-block:: python

        import hello_agentic_polyglot_rust_core

        stats = hello_agentic_polyglot_rust_core.analyze("the cat and the hat")
        assert stats.top_words[0] == ("the", 2)
# <<< hello-agentic:demo
"""

from __future__ import annotations

# The compiled module, which every public name comes from.
from . import _native as _native
from ._native import Stats, analyze  # hello-agentic:demo

__all__ = [
    "Stats",  # hello-agentic:demo
    "analyze",  # hello-agentic:demo
]
