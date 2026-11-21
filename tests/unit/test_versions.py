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

"""Unit tests for the version helpers extension (extensions/versions.py)."""

from __future__ import annotations

import pytest

from extensions import versions

pytestmark = pytest.mark.unit


class TestSortVersions:
    """Test suite for sort_versions."""

    @pytest.mark.smoke
    def test_numeric_order(self) -> None:
        """Versions sort numerically, not as strings."""
        assert versions.sort_versions(["3.15", "3.9", "3.11"]) == [
            "3.9",
            "3.11",
            "3.15",
        ]

    @pytest.mark.regression
    def test_drops_duplicates(self) -> None:
        """Duplicate versions appear once."""
        assert versions.sort_versions(["3.12", "3.12"]) == ["3.12"]


class TestPythonHelpers:
    """Test suite for python_min and python_classifiers."""

    @pytest.mark.smoke
    def test_minimum(self) -> None:
        """The minimum is the oldest version, or 3.11 when unset."""
        assert versions.python_min(["3.13", "3.11"]) == "3.11"
        assert versions.python_min(None) == "3.11"

    @pytest.mark.sanity
    def test_classifiers(self) -> None:
        """One classifier per version, in order."""
        assert versions.python_classifiers(["3.12", "3.11"]) == [
            "Programming Language :: Python :: 3.11",
            "Programming Language :: Python :: 3.12",
        ]


class TestPrMatrix:
    """Test suite for pr_matrix."""

    @pytest.mark.smoke
    def test_keeps_ends(self) -> None:
        """PRs test the oldest and newest version."""
        assert versions.pr_matrix(list(versions.PYTHON_VERSIONS)) == ["3.11", "3.15"]

    @pytest.mark.sanity
    def test_short_lists_unchanged(self) -> None:
        """Lists of two or fewer versions are kept whole."""
        assert versions.pr_matrix(["3.12"]) == ["3.12"]


class TestCurrentYear:
    """Test suite for current_year."""

    @pytest.mark.smoke
    def test_plausible(self) -> None:
        """The year is current."""
        assert versions.current_year() >= 2026
