# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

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
