# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""Unit tests for the formatting helpers extension (extensions/fmt.py)."""

from __future__ import annotations

import ast
import json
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

    @pytest.mark.regression
    def test_empty_dict_renders_compact(self) -> None:
        """An empty dict renders as {} without inner spaces (MED-01)."""
        assert fmt.toml_value({}) == "{}"


class TestPyStr:
    """Test suite for py_str."""

    @pytest.mark.smoke
    def test_short_stays_on_one_line(self) -> None:
        """A literal that fits is a plain one-line string."""
        assert fmt.py_str("short", 4, 5) == '"short"'

    @pytest.mark.sanity
    def test_long_wraps_within_the_width(self) -> None:
        """A long string wraps into pieces that fit and join back to the value."""
        value = "Polyglot template with a Python root package, " * 4 + "Zürich 🚀"
        text = "    help=" + fmt.py_str(value, 4, 5) + ","
        assert all(len(line) <= 88 for line in text.splitlines())
        assert ast.literal_eval(text.split("=", 1)[1].rstrip(",")) == value

    @pytest.mark.regression
    def test_quotes_are_escaped(self) -> None:
        """Quotes and backslashes survive the round trip."""
        value = 'say "hi" \\ ' * 12
        assert ast.literal_eval(fmt.py_str(value, 4)) == value

    @pytest.mark.regression
    def test_whitespace_only_leading_spaces_and_empty(self) -> None:
        """All-space, leading-space and narrow-indent empty strings round-trip."""
        spaces = " " * 90
        rendered_spaces = fmt.py_str(spaces)
        assert all(len(line) <= 88 for line in rendered_spaces.splitlines())
        assert ast.literal_eval(rendered_spaces) == spaces

        leading = "   hello " + "world " * 20
        assert ast.literal_eval(fmt.py_str(leading)) == leading

        assert fmt.py_str("", indent=86) == '""'


class TestJsonDoc:
    """Test suite for json_doc."""

    @pytest.mark.smoke
    def test_keeps_key_order_and_round_trips(self) -> None:
        """Keys stay in the given order and the text parses back unchanged."""
        value = {"name": "x", "private": True, "a": {"z": 1, "b": None}}
        text = fmt.json_doc(value)
        assert json.loads(text) == value
        assert list(json.loads(text)) == ["name", "private", "a"]

    @pytest.mark.sanity
    def test_short_arrays_stay_on_one_line(self) -> None:
        """Arrays of plain values that fit stay inline; objects always break."""
        text = fmt.json_doc({"files": ["a", "b"], "engines": {"node": ">=24"}})
        assert (
            text
            == '{\n  "files": ["a", "b"],\n  "engines": {\n    "node": ">=24"\n  }\n}'
        )

    @pytest.mark.regression
    def test_long_arrays_break_and_nothing_is_escaped(self) -> None:
        """An array over the width breaks per item; <, & and non-ASCII stay as is."""
        text = fmt.json_doc({"k": ["x" * 60, "<Zürich & 🚀>"]}, width=40)
        assert text.splitlines()[1] == '  "k": ['
        assert "<Zürich & 🚀>" in text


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

    @pytest.mark.regression
    def test_trailing_inline_comments_on_job_keys(self) -> None:
        """Job keys with trailing inline comments are still recognized (MED-01)."""
        text = (
            "  build: # linux\n"
            "    runs-on: ubuntu-latest\n"
            "  # ignored: # comment\n"
            "  test:   # matrix\n"
            "    steps: []\n"
        )
        assert fmt.job_ids(text) == ["build", "test"]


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


class TestRustStr:
    """Test suite for rust_str."""

    @pytest.mark.smoke
    def test_plain_and_utf8_stay_literal(self) -> None:
        """Apostrophes, ampersands, angle brackets, and UTF-8 are not escaped."""
        assert fmt.rust_str("plain") == '"plain"'
        assert fmt.rust_str("Mark's Café & Co <🚀>") == '"Mark\'s Café & Co <🚀>"'

    @pytest.mark.sanity
    def test_escapes_quotes_backslashes_and_whitespace(self) -> None:
        """Quotes, backslashes, and whitespace use Rust escapes."""
        assert fmt.rust_str('a\\b"c\nd\re\tf') == r'"a\\b\"c\nd\re\tf"'

    @pytest.mark.regression
    def test_escapes_control_chars_with_braced_unicode(self) -> None:
        """Control characters use Rust \\u{XXXX} escapes."""
        rendered = fmt.rust_str("\x00\x08\x0c\x1b\x7f")
        assert rendered == r'"\u{0000}\u{0008}\u{000c}\u{001b}\u{007f}"'
        assert r"\b" not in rendered
        assert r"\f" not in rendered
