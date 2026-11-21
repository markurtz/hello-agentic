from __future__ import annotations

import tomllib

import pytest
import yaml

from extensions import fmt


def test_indent_block() -> None:
    assert fmt.indent_block("a:\n\n  b: 1\n", 4) == "    a:\n\n      b: 1"
    assert fmt.indent_block("a\nb", 2, first=False) == "a\n  b"


def test_toml_value_round_trips() -> None:
    value = {"s": 'quote " here', "n": 3, "b": True, "l": ["x", 1], "d": {"k": "v"}}
    doc = "\n".join(f"{k} = {fmt.toml_value(v)}" for k, v in value.items())
    assert tomllib.loads(doc) == value


def test_toml_value_rejects_unknown() -> None:
    with pytest.raises(TypeError):
        fmt.toml_value(object())


def test_yaml_list() -> None:
    assert yaml.safe_load(fmt.yaml_list(["a", "b: c", 1])) == ["a", "b: c", 1]
    assert fmt.yaml_list([]) == "[]"


def test_job_ids() -> None:
    text = "  lint:\n    runs-on: x\n  # comment:\n  test-unit:\n    steps: []\n"
    assert fmt.job_ids(text) == ["lint", "test-unit"]
