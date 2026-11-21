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
Fixtures for integration tests: one fresh render per example.

Renders run once per session from the working tree, with copier's post-render
tasks skipped, so these tests need copier but no other tools.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from template_tools.render import EXAMPLES_DIR, render_example

EXAMPLES = sorted(path.parent.name for path in EXAMPLES_DIR.glob("*/answers.yml"))


@pytest.fixture(scope="session", params=EXAMPLES)
def rendered(
    request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory
) -> Path:
    """A fresh render of each example."""
    destination = tmp_path_factory.mktemp("render") / request.param
    return render_example(request.param, destination=destination, skip_tasks=True)
