"""Fast structural checks on every showcase render (no tools needed)."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.render


def _files(root: Path, *suffixes: str) -> list[Path]:
    return [p for p in root.rglob("*") if p.is_file() and p.suffix in suffixes]


def test_no_jinja_leftovers(rendered: Path) -> None:
    leftovers = [p for p in rendered.rglob("*") if p.suffix == ".jinja" or "{%" in p.name]
    assert not leftovers


def test_toml_files_parse(rendered: Path) -> None:
    for path in _files(rendered, ".toml"):
        tomllib.loads(path.read_text(encoding="utf-8"))


def test_yaml_files_parse(rendered: Path) -> None:
    for path in _files(rendered, ".yml", ".yaml"):
        list(yaml.safe_load_all(path.read_text(encoding="utf-8")))


def test_json_files_parse(rendered: Path) -> None:
    for path in _files(rendered, ".json"):
        json.loads(path.read_text(encoding="utf-8"))


def test_blocks_toml_lists_enabled_blocks(rendered: Path) -> None:
    blocks = tomllib.loads((rendered / ".config/blocks.toml").read_text(encoding="utf-8"))
    assert next(iter(blocks)) == "core"
    for name in blocks:
        assert (rendered / f".config/mise/conf.d/{name}.toml").is_file()


def test_every_declared_verb_has_a_task(rendered: Path) -> None:
    blocks = tomllib.loads((rendered / ".config/blocks.toml").read_text(encoding="utf-8"))
    mise = tomllib.loads((rendered / "mise.toml").read_text(encoding="utf-8"))
    inline = set(mise.get("tasks", {}))
    files = (
        {
            str(p.relative_to(rendered / ".mise/tasks")).replace("/", ":")
            for p in (rendered / ".mise/tasks").rglob("*")
            if p.is_file() and not p.name.startswith("_")
        }
        if (rendered / ".mise/tasks").is_dir()
        else set()
    )
    known = inline | files
    missing = [f"{b}:{v}" for b, m in blocks.items() for v in m["verbs"] if f"{b}:{v}" not in known]
    assert not missing, f"blocks declare verbs with no task: {missing}"
