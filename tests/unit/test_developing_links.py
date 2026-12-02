# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""Unit tests for root DEVELOPING.md package link generation and site rewriting."""

from __future__ import annotations

import importlib.util
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from types import ModuleType

pytestmark = pytest.mark.unit

ROOT = Path(__file__).resolve().parents[2]


def _load_module(name: str, path: Path) -> ModuleType:
    """Load a Python module from an explicit file path, even without a .py suffix."""
    loader = SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


class TestDevelopingPackageLinks:
    """Test suite for root-relative package links in DEVELOPING.md."""

    @pytest.mark.sanity
    def test_packages_links_resolve_from_repo_root(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Non-root package links use repo-root-relative paths for DEVELOPING.md."""
        (tmp_path / "apps/web").mkdir(parents=True)
        (tmp_path / "apps/web/README.md").write_text("# Web\n", encoding="utf-8")
        (tmp_path / ".github/workflows").mkdir(parents=True)

        gen_mod: Any = _load_module(
            "_agents_gen_g9", ROOT / ".config/mise/tasks/agents/gen"
        )
        monkeypatch.setattr(gen_mod, "ROOT", tmp_path)
        src = gen_mod.Sources(
            agents={},
            blocks={
                "core": {"folder": ".", "kind": "core", "description": "Core"},
                "web": {
                    "folder": "apps/web",
                    "kind": "app",
                    "description": "Web app",
                },
            },
            tasks=[],
            env_keys=[],
            skills=[],
            keep={},
        )

        regions = gen_mod.developing_regions(src)

        assert "[README](apps/web/README.md)" in regions["packages"]
        assert "[AGENTS.md](apps/web/AGENTS.md)" in regions["packages"]

    @pytest.mark.sanity
    def test_docs_macros_rewrite_root_package_links(self) -> None:
        """Zensical include_root rewrites root package links to repository blob URLs."""
        macros_mod: Any = _load_module(
            "_docs_macros_g9", ROOT / "docs/.scripts/macros.py"
        )
        sample = (
            "- **`web`** (`apps/web`): Web app. "
            "See its [README](apps/web/README.md) "
            "and [AGENTS.md](apps/web/AGENTS.md)."
        )

        rewritten = macros_mod.rewrite_links(sample, "", "project/developing.md")

        assert f"[README]({macros_mod.REPO_BLOB}/apps/web/README.md)" in rewritten
        assert f"[AGENTS.md]({macros_mod.REPO_BLOB}/apps/web/AGENTS.md)" in rewritten
