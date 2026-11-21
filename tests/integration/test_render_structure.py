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

"""Integration tests: structural checks on every example render (A4.10)."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.integration


def _files(root: Path, *suffixes: str) -> list[Path]:
    return [
        path for path in root.rglob("*") if path.is_file() and path.suffix in suffixes
    ]


class TestRenderedFiles:
    """Every rendered file is fully rendered and parses."""

    @pytest.mark.smoke
    def test_no_jinja_leftovers(self, rendered: Path) -> None:
        """No .jinja suffix or unrendered condition survives in a path."""
        leftovers = [
            path
            for path in rendered.rglob("*")
            if path.suffix == ".jinja" or "{%" in path.name
        ]
        assert not leftovers

    @pytest.mark.sanity
    def test_toml_parses(self, rendered: Path) -> None:
        """Every TOML file parses."""
        for path in _files(rendered, ".toml"):
            tomllib.loads(path.read_text(encoding="utf-8"))

    @pytest.mark.sanity
    def test_yaml_parses(self, rendered: Path) -> None:
        """Every YAML file parses."""
        for path in _files(rendered, ".yml", ".yaml"):
            list(yaml.safe_load_all(path.read_text(encoding="utf-8")))

    @pytest.mark.sanity
    def test_json_parses(self, rendered: Path) -> None:
        """Every JSON file parses."""
        for path in _files(rendered, ".json"):
            json.loads(path.read_text(encoding="utf-8"))


class TestBlockWiring:
    """Blocks are wired consistently through blocks.toml, pins and tasks."""

    @pytest.mark.smoke
    def test_blocks_toml_and_pins(self, rendered: Path) -> None:
        """blocks.toml starts with core and every block has a pin file."""
        enabled = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        assert next(iter(enabled)) == "core"
        for name in enabled:
            assert (rendered / f".config/mise/conf.d/{name}.toml").is_file()

    @pytest.mark.sanity
    @pytest.mark.xfail(
        reason="TODO(M3, M4): core and docs verb tasks are written in M3 and M4",
        strict=True,
    )
    def test_every_declared_verb_has_a_task(self, rendered: Path) -> None:
        """Every verb a block declares exists as a mise task (A4.10 lint check)."""
        enabled = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        mise = tomllib.loads((rendered / "mise.toml").read_text(encoding="utf-8"))
        tasks_dir = rendered / ".mise/tasks"
        file_tasks = (
            {
                str(path.relative_to(tasks_dir)).replace("/", ":")
                for path in tasks_dir.rglob("*")
                if path.is_file() and not path.name.startswith("_")
            }
            if tasks_dir.is_dir()
            else set()
        )
        known = set(mise.get("tasks", {})) | file_tasks
        missing = [
            f"{name}:{verb}"
            for name, info in enabled.items()
            for verb in info["verbs"]
            if f"{name}:{verb}" not in known
        ]
        assert not missing, f"blocks declare verbs with no task: {missing}"

    @pytest.mark.regression
    def test_docs_only_when_enabled(self, rendered: Path) -> None:
        """Docs block files appear only when the docs block is on."""
        enabled = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        assert (rendered / ".config/mise/conf.d/docs.toml").exists() == (
            "docs" in enabled
        )
