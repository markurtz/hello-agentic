# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""Unit tests for repository adoption helpers (src/hello_agentic/adopt.py)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from pytest_mock import MockerFixture

from hello_agentic import adopt

pytestmark = pytest.mark.unit


class TestFindLoguruUses:
    """Test suite for _find_loguru_uses."""

    @pytest.mark.regression
    def test_ignores_comment_with_stdlib_logger(self) -> None:
        """A loguru mention in a comment never flags stdlib logger calls."""
        source = (
            "import logging\n"
            "# Previously used loguru here\n"
            "logger = logging.getLogger(__name__)\n"
            'logger.info("hello")\n'
        )
        assert adopt._find_loguru_uses(source) == []

    @pytest.mark.regression
    def test_two_pass_catches_aliased_imports_regardless_of_order(self) -> None:
        """Calls appearing before the import in AST walk order are still caught."""
        source = (
            "def f():\n"
            '    log.info("inside")\n'
            '    lg.logger.warning("module")\n'
            "\n"
            "from loguru import logger as log\n"
            "import loguru as lg\n"
        )
        findings = adopt._find_loguru_uses(source)
        assert any("log.info() call" in item for item in findings)
        assert any("lg.logger.warning() call" in item for item in findings)
        assert any("from loguru import logger" in item for item in findings)
        assert any("import loguru" in item for item in findings)


class TestIdentityInference:
    """Test suite for identity and shape inference edge cases."""

    @pytest.mark.regression
    @pytest.mark.parametrize(
        ("person", "expected_name", "expected_email"),
        [
            (
                "Pat Example <pat@example.com> (https://example.com)",
                "Pat Example",
                "pat@example.com",
            ),
            ("Pat Example (https://example.com)", "Pat Example", None),
        ],
    )
    def test_npm_author_with_url(
        self,
        tmp_path: Path,
        person: str,
        expected_name: str,
        expected_email: str | None,
    ) -> None:
        """npm author strings with (url) extract name and email cleanly."""
        (tmp_path / "package.json").write_text(
            json.dumps({"name": "@scope/demo", "author": person}), encoding="utf-8"
        )
        answers, _ = adopt.infer_answers(tmp_path)
        assert answers["project_name"] == "demo"
        assert answers["author_name"] == expected_name
        assert answers.get("author_email") == expected_email

    @pytest.mark.regression
    def test_non_string_non_dict_npm_author_ignored(self, tmp_path: Path) -> None:
        """Unexpected non-str/non-dict author values in package.json do not crash."""
        (tmp_path / "package.json").write_text(
            '{"name": "demo", "author": ["Pat"]}\n', encoding="utf-8"
        )
        answers, _ = adopt.infer_answers(tmp_path)
        assert answers["project_name"] == "demo"
        assert "author_name" not in answers

    @pytest.mark.regression
    def test_virtual_cargo_workspace_does_not_shadow_package_json(
        self, tmp_path: Path
    ) -> None:
        """A virtual Cargo.toml without [package] lets package.json name win."""
        (tmp_path / "Cargo.toml").write_text(
            '[workspace]\nmembers = ["crates/*"]\n', encoding="utf-8"
        )
        (tmp_path / "package.json").write_text(
            '{"name": "web-app", "dependencies": {"next": "16.0.0"}}\n',
            encoding="utf-8",
        )
        answers, sources = adopt.infer_answers(tmp_path)
        assert answers["project_name"] == "web-app"
        assert sources["project_name"] == "package.json name"

    @pytest.mark.regression
    def test_packages_python_does_not_crash_or_force_python_primary(
        self, tmp_path: Path
    ) -> None:
        """packages/python/pyproject.toml works alongside Cargo.toml."""
        (tmp_path / "Cargo.toml").write_text(
            '[package]\nname = "core"\nversion = "0.1.0"\n', encoding="utf-8"
        )
        (tmp_path / "packages/python").mkdir(parents=True)
        (tmp_path / "packages/python/pyproject.toml").write_text(
            '[project]\nname = "core-py"\nrequires-python = ">=3.11"\n',
            encoding="utf-8",
        )
        answers, _ = adopt.infer_answers(tmp_path)
        assert answers["primary"] == "rust"
        assert "python" in answers["blocks"]


class TestPublishers:
    """Test suite for _publishers."""

    @pytest.mark.regression
    @pytest.mark.parametrize(
        "content",
        [
            "not: [valid: yaml",
            "- list root\n",
            "jobs: null\n",
            "jobs:\n  build: null\n",
        ],
    )
    def test_malformed_or_unexpected_yaml_returns_empty(
        self, tmp_path: Path, content: str
    ) -> None:
        """Malformed or non-mapping workflow YAML returns [] safely."""
        wf = tmp_path / ".github/workflows/release.yml"
        wf.parent.mkdir(parents=True)
        wf.write_text(content, encoding="utf-8")
        assert adopt._publishers(wf, tmp_path) == []

    @pytest.mark.regression
    def test_broken_workflow_symlink_is_skipped(self, tmp_path: Path) -> None:
        """Broken workflow symlinks never raise in _workflow_text or _publishers."""
        wf = tmp_path / ".github/workflows/ci.yml"
        wf.parent.mkdir(parents=True)
        wf.symlink_to("missing.yml")
        assert adopt._workflow_text(tmp_path) == ""
        assert adopt._publishers(wf, tmp_path) == []


class TestSortRenderedAndPlan:
    """Test suite for _sort_rendered, _diff, AdoptionPlan, and plan_adoption."""

    @pytest.mark.regression
    def test_broken_symlinks_do_not_crash_plan_adoption(
        self, tmp_path: Path, mocker: MockerFixture
    ) -> None:
        """Broken .py and workflow symlinks in the repo do not crash plan_adoption."""
        repo = tmp_path / "repo"
        (repo / ".github/workflows").mkdir(parents=True)
        (repo / "pyproject.toml").write_text(
            '[project]\nname = "demo"\n', encoding="utf-8"
        )
        (repo / "broken.py").symlink_to("missing.py")
        (repo / ".github/workflows/ci.yml").symlink_to("missing.yml")

        def fake_copy(_src: str, dst: Path, **_kwargs: Any) -> None:
            dst.mkdir(parents=True, exist_ok=True)
            (dst / ".copier-answers.yml").write_text(
                "_src_path: .\nblocks: []\n", encoding="utf-8"
            )
            (dst / ".github/workflows").mkdir(parents=True)

        mocker.patch.object(adopt, "run_copy", side_effect=fake_copy)
        with adopt.plan_adoption(repo, vcs_ref="HEAD") as plan:
            assert plan.manual == {}
            assert plan.publishers == []
            assert ".github/workflows/ci.yml" in plan.workflows

    @pytest.mark.regression
    def test_scan_loguru_skips_symlinks(self, tmp_path: Path) -> None:
        """_scan_loguru skips broken and valid .py symlinks without reading them."""
        repo = tmp_path / "repo"
        repo.mkdir()
        (repo / "target.txt").write_text(
            "from loguru import logger\n", encoding="utf-8"
        )
        (repo / "link.py").symlink_to("target.txt")
        (repo / "broken.py").symlink_to("missing.py")
        plan = adopt.AdoptionPlan(repo=repo, answers={}, sources={})
        adopt._scan_loguru(plan)
        assert plan.manual == {}

    @pytest.mark.regression
    def test_sort_rendered_and_diff_handle_directory_and_broken_symlinks(
        self, tmp_path: Path
    ) -> None:
        """Directory, broken and mismatched symlinks classify and diff safely."""
        repo = tmp_path / "repo"
        render = tmp_path / "render"
        repo.mkdir()
        render.mkdir()

        # Directory symlink in render vs regular file in repo -> conflict, safe diff
        real_dir = render / ".agents/skills"
        real_dir.mkdir(parents=True)
        (render / ".claude").mkdir()
        (render / ".claude/skills").symlink_to("../.agents/skills")
        (repo / ".claude").mkdir()
        (repo / ".claude/skills").write_text("plain file\n", encoding="utf-8")

        # Broken symlink in render vs regular file in repo -> conflict, safe diff
        (render / "broken.md").symlink_to("missing.md")
        (repo / "broken.md").write_text("repo content\n", encoding="utf-8")

        # Matching symlinks -> same
        (render / "AGENTS.md").write_text("agents\n", encoding="utf-8")
        (repo / "AGENTS.md").write_text("agents\n", encoding="utf-8")
        (render / "CLAUDE.md").symlink_to("AGENTS.md")
        (repo / "CLAUDE.md").symlink_to("AGENTS.md")

        # Mismatched symlinks -> conflict even if targets have identical bytes
        (repo / "OTHER.md").write_text("agents\n", encoding="utf-8")
        (render / "MISMATCH.md").symlink_to("AGENTS.md")
        (repo / "MISMATCH.md").symlink_to("OTHER.md")

        plan = adopt.AdoptionPlan(repo=repo, answers={}, sources={}, render=render)
        adopt._sort_rendered(plan)
        assert sorted(plan.same) == ["AGENTS.md", "CLAUDE.md"]
        assert sorted(plan.conflicts) == [
            ".claude/skills",
            "MISMATCH.md",
            "broken.md",
        ]

        dir_diff = adopt._diff(
            repo / ".claude/skills", render / ".claude/skills", ".claude/skills"
        )
        assert "+symlink -> ../.agents/skills" in dir_diff
        broken_diff = adopt._diff(repo / "broken.md", render / "broken.md", "broken.md")
        assert "+symlink -> missing.md" in broken_diff
        mismatch_diff = adopt._diff(
            repo / "MISMATCH.md", render / "MISMATCH.md", "MISMATCH.md"
        )
        assert "-symlink -> OTHER.md" in mismatch_diff
        assert "+symlink -> AGENTS.md" in mismatch_diff

    @pytest.mark.regression
    def test_review_move_is_not_treated_as_removed(self, tmp_path: Path) -> None:
        """Files marked for review stay classified as conflicts instead of new."""
        repo = tmp_path / "repo"
        render = tmp_path / "render"
        repo.mkdir()
        render.mkdir()
        (repo / "README.md").write_text("existing\n", encoding="utf-8")
        (render / "README.md").write_text("template\n", encoding="utf-8")
        plan = adopt.AdoptionPlan(
            repo=repo,
            answers={},
            sources={},
            moves=[adopt.Move("review", "README.md", None, "keep")],
            render=render,
        )
        adopt._sort_rendered(plan)
        assert plan.conflicts == ["README.md"]
        assert plan.new == []

    @pytest.mark.regression
    def test_remote_source_uses_vcs_ref_none_and_cleans_mkdtemp_on_error(
        self, tmp_path: Path, mocker: MockerFixture
    ) -> None:
        """Remote source passes vcs_ref=None and failed plan cleans mkdtemp."""
        repo = tmp_path / "repo"
        repo.mkdir()
        created_dirs: list[Path] = []
        real_mkdtemp = adopt.tempfile.mkdtemp

        def tracking_mkdtemp(**kwargs: Any) -> str:
            path = Path(real_mkdtemp(**kwargs))
            created_dirs.append(path)
            return str(path)

        mocker.patch.object(adopt.tempfile, "mkdtemp", side_effect=tracking_mkdtemp)
        run_copy = mocker.patch.object(
            adopt, "run_copy", side_effect=RuntimeError("boom")
        )
        with pytest.raises(RuntimeError, match="boom"):
            adopt.plan_adoption(
                repo, source="https://github.com/markurtz/hello-agentic"
            )
        assert run_copy.call_args.kwargs["vcs_ref"] is None
        assert len(created_dirs) == 1
        assert not created_dirs[0].exists()

    @pytest.mark.sanity
    def test_context_manager_cleans_owned_scratch(
        self, tmp_path: Path, mocker: MockerFixture
    ) -> None:
        """Using AdoptionPlan as a context manager removes owned scratch dirs."""
        repo = tmp_path / "repo"
        repo.mkdir()

        def fake_copy(_src: str, dst: Path, **_kwargs: Any) -> None:
            dst.mkdir(parents=True, exist_ok=True)
            (dst / ".copier-answers.yml").write_text(
                "_src_path: .\nblocks: []\n", encoding="utf-8"
            )
            (dst / ".github/workflows").mkdir(parents=True)

        mocker.patch.object(adopt, "run_copy", side_effect=fake_copy)
        with adopt.plan_adoption(repo) as plan:
            assert plan.render is not None
            scratch_root = plan.render.parent
            assert scratch_root.is_dir()
            assert "owner: " in plan.answers_yaml() or "size: " in plan.answers_yaml()
        assert not scratch_root.exists()
