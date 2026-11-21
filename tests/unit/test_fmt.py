# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""Unit tests for the formatting helpers extension (extensions/fmt.py)."""

from __future__ import annotations

import tomllib

import pytest
import yaml

from extensions import fmt

pytestmark = pytest.mark.unit


class TestIndentBlock:
    """Test suite for indent_block."""

    @pytest.mark.smoke
    def test_blank_lines_stay_empty(self) -> None:
        """Content lines are indented and blank lines gain no spaces."""
        assert fmt.indent_block("a:\n\n  b: 1\n", 4) == "    a:\n\n      b: 1"

    @pytest.mark.sanity
    def test_skip_first_line(self) -> None:
        """first=False leaves the first line alone."""
        assert fmt.indent_block("a\nb", 2, first=False) == "a\n  b"


class TestTomlValue:
    """Test suite for toml_value."""

    @pytest.mark.smoke
    def test_round_trips(self) -> None:
        """Every supported type renders to TOML that parses back unchanged."""
        value = {"s": 'quote " here', "n": 3, "b": True, "l": ["x", 1], "d": {"k": "v"}}
        document = "\n".join(
            f"{key} = {fmt.toml_value(item)}" for key, item in value.items()
        )
        assert tomllib.loads(document) == value

    @pytest.mark.sanity
    def test_rejects_unknown(self) -> None:
        """Unsupported types raise TypeError."""
        with pytest.raises(TypeError):
            fmt.toml_value(object())


class TestYamlList:
    """Test suite for yaml_list."""

    @pytest.mark.smoke
    def test_round_trips(self) -> None:
        """Scalars, including ones with colons, parse back unchanged."""
        assert yaml.safe_load(fmt.yaml_list(["a", "b: c", 1])) == ["a", "b: c", 1]

    @pytest.mark.sanity
    def test_empty(self) -> None:
        """An empty list renders as []."""
        assert fmt.yaml_list([]) == "[]"


class TestJobIds:
    """Test suite for job_ids."""

    @pytest.mark.smoke
    def test_top_level_keys_only(self) -> None:
        """Only keys at the job indent count; comments and nested keys do not."""
        text = "  lint:\n    runs-on: x\n  # comment:\n  test-unit:\n    steps: []\n"
        assert fmt.job_ids(text) == ["lint", "test-unit"]


class TestTomlKey:
    """Test suite for toml_key."""

    @pytest.mark.regression
    @pytest.mark.parametrize(
        ("key", "expected"),
        [
            ("plain", "plain"),
            ("python-dotenv", "python-dotenv"),
            ("editor.formatOnSave", '"editor.formatOnSave"'),
            ("has space", '"has space"'),
        ],
    )
    def test_quotes_only_when_needed(self, key: str, expected: str) -> None:
        """Dotted and spaced keys are quoted so they stay one key."""
        assert fmt.toml_key(key) == expected
        assert fmt.toml_value({key: 1}) == "{ " + expected + " = 1 }"
