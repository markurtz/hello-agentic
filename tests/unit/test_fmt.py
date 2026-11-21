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
