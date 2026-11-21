# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""
Jinja extensions that copier loads while rendering the template (A4.5).

copier imports each module by file path through copier-template-extensions
(``extensions/<module>.py:<Class>`` in ``copier.yml``), so every module here
is self-contained and never imports a sibling. The package form exists for the
generator's own tests and tooling.
"""

from __future__ import annotations

__all__: list[str] = []
