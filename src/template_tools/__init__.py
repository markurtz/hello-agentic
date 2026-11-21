# Copyright 2026 markurtz
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""
Tooling for the markurtz/template copier generator.

The package backs the generator's own mise verbs: rendering the examples from
the working tree, and (in later phases) adopting existing repos, building the
render matrix and syncing the showcase repos. The Jinja extensions that copier
loads at render time live in the top-level ``extensions`` package instead,
because copier imports them by file path.
"""

from __future__ import annotations

from typing import Annotated

from .render import EXAMPLES_DIR, RENDERS_DIR, ROOT_DIR, example_answers, render_example
from .version import __version__ as _version

__all__ = [
    "EXAMPLES_DIR",
    "RENDERS_DIR",
    "ROOT_DIR",
    "__version__",
    "example_answers",
    "render_example",
]

__version__: Annotated[
    str,
    "The package version identifier string conforming to PEP 440 specifications.",
] = _version
