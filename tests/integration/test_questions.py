# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""Integration tests: copier question defaults and when-clauses render cleanly."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

from hello_agentic.render import render_example

pytestmark = pytest.mark.integration


def _answers(tmp_path: Path, **answers: Any) -> dict[str, Any]:
    """Render with only ``answers`` given (the rest default); load its answers."""
    rendered = render_example(
        "general",
        destination=tmp_path / "render",
        overrides={"project_name": "acme/widget", **answers},
        exact=True,
        skip_tasks=True,
    )
    return yaml.safe_load(
        (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
    )


class TestAgentEngine:
    """The CI engine defaults to an enabled provider and never deadlocks."""

    @pytest.mark.regression
    def test_local_only_providers_render(self, tmp_path: Path) -> None:
        """Only local providers: the engine question is skipped, not unanswerable."""
        answers = _answers(tmp_path, providers=["antigravity", "cursor", "gemini"])
        assert answers.get("agent_engine", "claude") == "claude"

    @pytest.mark.regression
    def test_default_is_an_enabled_provider(self, tmp_path: Path) -> None:
        """Without claude, --defaults picks the first enabled CI provider."""
        answers = _answers(tmp_path, providers=["codex", "cursor"])
        assert answers["agent_engine"] == "codex"

    @pytest.mark.regression
    def test_skipped_without_ci_agent_jobs(self, tmp_path: Path) -> None:
        """No CI agent job: ``when`` is false (an empty list renders truthy "[]")."""
        answers = _answers(
            tmp_path,
            providers=["claude"],
            agent_review="never",
            agent_intake=["local"],
        )
        assert "agent_engine" not in answers


class TestNpmScope:
    """The npm scope is asked once the blocks are known."""

    @pytest.mark.regression
    def test_scope_follows_blocks_and_lowercases_owner(self, tmp_path: Path) -> None:
        """npm_scope comes after blocks and lowercases a mixed-case owner."""
        answers = _answers(
            tmp_path,
            owner="AcmeOrg",
            size="polyglot",
            blocks=["python", "rust", "wasm"],
        )
        assert answers["npm_scope"] == "@acmeorg"
