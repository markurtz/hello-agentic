from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from template_tools import render

SHOWCASES = sorted(p.stem for p in render.SHOWCASES.glob("*.yml"))


@pytest.fixture(scope="session", params=SHOWCASES)
def rendered(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A fresh render of each showcase from the working tree, without copier tasks."""
    dest = tmp_path_factory.mktemp("render") / request.param
    render.render_showcase(request.param, dest=dest, skip_tasks=True)
    return dest


@pytest.fixture(scope="session")
def mise_available() -> bool:
    return shutil.which("mise") is not None
