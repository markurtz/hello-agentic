# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""Unit tests for the structure manifest (hello_agentic/structure.py)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator

from hello_agentic.render import ROOT_DIR
from hello_agentic.schema import SCHEMA_DIR, load_questions
from hello_agentic.structure import (
    DERIVED_FILES,
    DerivedFile,
    answer_usage,
    describe_condition,
    folder_purpose,
    rendered_files,
    structure_manifest,
    template_entries,
    write_structure,
)

pytestmark = pytest.mark.unit

SNAPSHOTS_DIR = ROOT_DIR / "tests" / "snapshots"
EXAMPLE_NAMES = sorted(path.name for path in SNAPSHOTS_DIR.iterdir() if path.is_dir())
TASK_SOURCES = {
    "agents:gen": "template/.config/mise/tasks/agents",
    "agents:compile": "template/.config/mise/tasks/agents",
    "repo:gen": "template/.config/mise/tasks/repo",
    "examples:gen": "template/.config/mise/tasks/examples",
}


class TestRenderedFiles:
    """Test suite for rendered_files."""

    @pytest.mark.sanity
    @pytest.mark.parametrize("example", EXAMPLE_NAMES)
    def test_predicts_each_snapshot(self, example: str) -> None:
        """The path conditions predict each example's render file for file."""
        answers = yaml.safe_load(
            (ROOT_DIR / "examples" / example / "answers.yml").read_text()
        )
        snapshot = SNAPSHOTS_DIR / example
        expected = {
            path.relative_to(snapshot).as_posix()
            for path in snapshot.rglob("*")
            if path.is_file() or path.is_symlink()
        }
        assert set(rendered_files(answers)) == expected


class TestStructureManifest:
    """Test suite for structure_manifest and write_structure."""

    @pytest.mark.regression
    def test_committed_manifest_is_current(self) -> None:
        """docs/schema/structure.json is current; `mise run schema` rewrites it."""
        assert write_structure(check=True) == []

    @pytest.mark.smoke
    def test_follows_its_schema(self) -> None:
        """The manifest is valid against structure.schema.json."""
        schema = json.loads((SCHEMA_DIR / "structure.schema.json").read_text())
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(structure_manifest())

    @pytest.mark.sanity
    def test_every_folder_has_a_purpose(self) -> None:
        """Each rendered folder has a FOLDER_PURPOSES entry."""
        missing = [
            folder["path"]
            for folder in structure_manifest()["folders"]
            if not folder["purpose"]
        ]
        assert missing == []

    @pytest.mark.sanity
    def test_every_file_has_a_purpose(self) -> None:
        """Each template file is described, by its own first line or a curated one."""
        missing = [
            entry["path"]
            for entry in structure_manifest()["files"]
            if not entry["purpose"]
        ]
        assert missing == []

    @pytest.mark.sanity
    def test_every_conditional_file_names_its_owner(self) -> None:
        """A file behind a block test lists that block."""
        for entry in template_entries():
            for test in entry.conditions:
                if "in enabled_blocks" in test and "select" not in test:
                    block = test.split("'")[1]
                    assert block in entry.blocks, entry.source


class TestDerivedFiles:
    """Test suite for DERIVED_FILES."""

    @pytest.mark.sanity
    @pytest.mark.parametrize("item", DERIVED_FILES, ids=lambda item: item.path)
    def test_writer_mentions_the_file(self, item: DerivedFile) -> None:
        """The task named as a derived file's writer refers to that file."""
        pieces = [part for part in item.path.rsplit("/", 1)[-1].split("*") if part]
        task = item.task
        if task in TASK_SOURCES:
            folder = ROOT_DIR / TASK_SOURCES[task]
            text = "\n".join(
                path.read_text(encoding="utf-8") for path in folder.iterdir()
            )
        else:
            text = (ROOT_DIR / "copier.yml").read_text(encoding="utf-8")
        assert any(part.removeprefix(".") in text for part in pieces), (task, pieces)


class TestFolderPurpose:
    """Test suite for folder_purpose."""

    @pytest.mark.smoke
    def test_first_match_wins(self) -> None:
        """A specific pattern beats the general one after it."""
        assert "Fuzz" in folder_purpose("<rust>/fuzz/fuzz_targets")
        assert "skill" in folder_purpose(".agents/skills/fix-ci")

    @pytest.mark.sanity
    def test_unknown_folder_is_empty(self) -> None:
        """A folder no pattern covers has no purpose."""
        assert folder_purpose("nowhere/at/all") == ""


class TestDescribeCondition:
    """Test suite for describe_condition."""

    @pytest.mark.smoke
    def test_block_test_reads_as_words(self) -> None:
        """A block test reads as the block's name."""
        assert describe_condition("'oci' in enabled_blocks") == "the `oci` block"

    @pytest.mark.sanity
    def test_answers_are_code(self) -> None:
        """Answers in a condition are shown as code."""
        assert (
            describe_condition("web_framework == 'astro'")
            == "`web_framework` is `astro`"
        )

    @pytest.mark.sanity
    def test_unreadable_test_falls_back_to_code(self) -> None:
        """A condition that does not reduce to words is shown whole."""
        assert describe_condition("foo(bar)[0]") == "`foo(bar)[0]`"


class TestAnswerUsage:
    """Test suite for answer_usage."""

    @pytest.mark.smoke
    def test_lists_every_question(self) -> None:
        """Every question has an entry, used or not."""
        assert set(answer_usage()) == set(load_questions())

    @pytest.mark.sanity
    def test_finds_known_readers(self) -> None:
        """project_name is read by the README and funding by FUNDING.yml."""
        usage = answer_usage()
        assert "README.md" in usage["project_name"]
        assert usage["funding"] == [".github/FUNDING.yml"]


def test_snapshot_folders_exist() -> None:
    """The snapshots this suite compares against are present."""
    assert {"general", "python"} <= set(EXAMPLE_NAMES)
    assert all(isinstance(path, Path) for path in SNAPSHOTS_DIR.iterdir())
