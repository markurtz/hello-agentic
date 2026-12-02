# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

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

    @pytest.mark.regression
    def test_pep440_prerelease_order(self) -> None:
        """PEP 440 dev, alpha, beta, rc, final and post tags sort in release order."""
        expected = [
            "3.15.0.dev1",
            "3.15a1",
            "3.15alpha2",
            "3.15b1",
            "3.15beta2",
            "3.15c1",
            "3.15pre2",
            "3.15preview3",
            "3.15rc4",
            "3.15",
            "3.15.post1",
        ]
        assert versions.sort_versions(list(reversed(expected))) == expected
        assert versions.sort_versions(["3.15", "3.15rc1", "3.11"]) == [
            "3.11",
            "3.15rc1",
            "3.15",
        ]

    @pytest.mark.regression
    def test_invalid_version_raises(self) -> None:
        """Non-PEP-440 strings raise ValueError instead of falling back."""
        with pytest.raises(ValueError, match="invalid version"):
            versions.sort_versions(["not-a-version"])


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

    @pytest.mark.regression
    def test_prerelease_sorts_before_final(self) -> None:
        """A final release beats its release candidate at the upper end."""
        assert versions.pr_matrix(["3.11", "3.15rc1", "3.15"]) == ["3.11", "3.15"]


class TestCurrentYear:
    """Test suite for current_year."""

    @pytest.mark.smoke
    def test_plausible(self) -> None:
        """The year is current."""
        assert versions.current_year() >= 2026
