# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""
Fixtures for integration tests: one fresh render per example.

Renders run once per session from the working tree, with copier's post-render
tasks skipped, so these tests need copier but no other tools.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from template_tools.render import EXAMPLES_DIR, render_example

EXAMPLES = sorted(path.parent.name for path in EXAMPLES_DIR.glob("*/answers.yml"))
# Extra renders over template branches the examples do not take: name, base
# example and the answers changed. Variants have no snapshot.
VARIANTS: dict[str, tuple[str, dict[str, Any]]] = {
    "docs-no-pages": ("general", {"pages": False, "github_discussions": True}),
    "python-fuzzing": ("python", {"fuzzing": True}),
    "general-oci": ("general", {"blocks": ["docs", "oci"], "registries": ["ghcr"]}),
    # A one-word slug, where slug, repo, package and dist names all coincide.
    "python-one-word": (
        "python",
        {
            "project_name": "wordy",
            "slug": "wordy",
            "repo_name": "wordy",
            "package_name": "wordy",
        },
    ),
}


@pytest.fixture(scope="session", params=[*EXAMPLES, *VARIANTS])
def rendered(
    request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory
) -> Path:
    """A fresh render of each example and each variant."""
    destination = tmp_path_factory.mktemp("render") / request.param
    base, overrides = VARIANTS.get(request.param, (request.param, {}))
    return render_example(
        base, destination=destination, skip_tasks=True, overrides=overrides
    )
