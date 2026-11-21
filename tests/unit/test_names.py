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

"""Unit tests for the name helpers extension (extensions/names.py)."""

from __future__ import annotations

import pytest
from pytest_mock import MockerFixture

from extensions import names

pytestmark = pytest.mark.unit


class TestSlugify:
    """Test suite for slugify."""

    @pytest.mark.smoke
    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("My Project", "my-project"),
            ("  text--stats! ", "text-stats"),
            ("3d Tools", "d-tools"),
        ],
    )
    def test_slugify(self, text: str, expected: str) -> None:
        """Free text becomes a lowercase hyphenated slug."""
        assert names.slugify(text) == expected


class TestDerivedNames:
    """Test suite for package_name, crate_name and npm_name."""

    @pytest.mark.smoke
    def test_derivations(self) -> None:
        """Each registry name derives from the slug."""
        assert names.package_name("text-stats") == "text_stats"
        assert names.crate_name("Text Stats") == "text-stats"
        assert names.npm_name("text-stats", "@markurtz") == "@markurtz/text-stats"


class TestValidators:
    """Test suite for slug_error, package_error and npm_scope_error."""

    @pytest.mark.smoke
    def test_valid_values(self) -> None:
        """Valid answers produce no message."""
        assert names.slug_error("good-name") == ""
        assert names.package_error("good_name") == ""
        assert names.npm_scope_error("@owner") == ""

    @pytest.mark.sanity
    @pytest.mark.parametrize(
        "value", ["Bad_Name", "trailing-", "double--hyphen", "9lives"]
    )
    def test_invalid_slugs(self, value: str) -> None:
        """Invalid slugs produce a message."""
        assert names.slug_error(value)

    @pytest.mark.sanity
    def test_invalid_package_and_scope(self) -> None:
        """Invalid package names and scopes produce a message."""
        assert names.package_error("bad-name")
        assert names.npm_scope_error("owner")


class TestNameWarnings:
    """Test suite for name_warnings."""

    @pytest.mark.smoke
    def test_offline_skips(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """TEMPLATE_OFFLINE skips the network entirely."""
        monkeypatch.setenv("TEMPLATE_OFFLINE", "1")
        assert names.name_warnings({"pypi": "requests"}) == []

    @pytest.mark.sanity
    def test_unknown_results_are_silent(
        self, monkeypatch: pytest.MonkeyPatch, mocker: MockerFixture
    ) -> None:
        """Network failures never produce warnings."""
        monkeypatch.delenv("TEMPLATE_OFFLINE", raising=False)
        mocker.patch.object(names, "_is_taken", return_value=None)
        assert names.name_warnings({"pypi": "name", "crates": "name"}) == []

    @pytest.mark.sanity
    def test_taken_names_warn(
        self, monkeypatch: pytest.MonkeyPatch, mocker: MockerFixture
    ) -> None:
        """A taken name produces one warning naming the registry."""
        monkeypatch.delenv("TEMPLATE_OFFLINE", raising=False)
        mocker.patch.object(names, "_is_taken", return_value=True)
        assert names.name_warnings({"pypi": "name"}) == ["pypi: name is already taken"]
