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
Jinja extensions that copier loads while rendering the template (A4.5).

copier imports each module by file path through copier-template-extensions
(``extensions/<module>.py:<Class>`` in ``copier.yml``), so every module here
is self-contained and never imports a sibling. The package form exists for the
generator's own tests and tooling.
"""

from __future__ import annotations

__all__: list[str] = []
