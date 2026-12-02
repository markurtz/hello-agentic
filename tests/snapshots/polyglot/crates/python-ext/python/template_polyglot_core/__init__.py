# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

"""
The compiled core of template-polyglot.

The functions here run in Rust. ``template_polyglot`` uses them when this
package is installed, and its pure-Python code otherwise. Install it with the
package's ``fast`` extra: ``pip install "template-polyglot[fast]"``.
# >>> template:demo

Example:
    .. code-block:: python

        import template_polyglot_core

        stats = template_polyglot_core.analyze("the cat and the hat")
        assert stats.top_words[0] == ("the", 2)
# <<< template:demo
"""

from __future__ import annotations

# The compiled module, which every public name comes from.
from . import _native as _native
from ._native import Stats, analyze  # template:demo

__all__ = [
    "Stats",  # template:demo
    "analyze",  # template:demo
]
