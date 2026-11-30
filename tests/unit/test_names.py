# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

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
    """Test suite for slug_error, repo_name_error, package_error and npm_scope_error."""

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
    @pytest.mark.parametrize("value", ["template-apache2.0", "Repo_Name", "a"])
    def test_valid_repo_names(self, value: str) -> None:
        """GitHub repo names may hold dots, underscores and capitals."""
        assert names.repo_name_error(value) == ""

    @pytest.mark.sanity
    @pytest.mark.parametrize("value", ["", ".", "..", "has space", "x" * 101])
    def test_invalid_repo_names(self, value: str) -> None:
        """Empty, reserved, spaced and overlong repo names produce a message."""
        assert names.repo_name_error(value)

    @pytest.mark.sanity
    def test_invalid_package_and_scope(self) -> None:
        """Invalid package names and scopes produce a message."""
        assert names.package_error("bad-name")
        assert names.package_error("class")
        assert names.npm_scope_error("owner")

    @pytest.mark.regression
    @pytest.mark.parametrize(
        "value", ["", "me@example.com", "first.last+tag@mail.example.org"]
    )
    def test_valid_emails(self, value: str) -> None:
        """An empty answer or a plausible address passes."""
        assert names.email_error(value) == ""

    @pytest.mark.regression
    @pytest.mark.parametrize(
        "value", ["me", "me@localhost", "me @example.com", "a@b@c.com"]
    )
    def test_invalid_emails(self, value: str) -> None:
        """Malformed addresses produce a message."""
        assert names.email_error(value)

    @pytest.mark.sanity
    @pytest.mark.parametrize("value", ["octocat", "my-org", "a" * 39])
    def test_valid_owners(self, value: str) -> None:
        """GitHub logins pass the owner check."""
        assert names.owner_error(value) == ""

    @pytest.mark.regression
    @pytest.mark.parametrize("value", ["", "-me", "me-", "a--b", "org/team", "a" * 40])
    def test_invalid_owners(self, value: str) -> None:
        """Teams, edge hyphens and long names are not owners."""
        assert names.owner_error(value)

    @pytest.mark.regression
    @pytest.mark.parametrize(
        "value", ["two\nlines", "cr\rhere", "end -->", "{{ x }}", "{% if %}"]
    )
    def test_unsafe_text(self, value: str) -> None:
        """Line breaks, comment ends and Jinja markers are refused."""
        assert names.text_error(value)

    @pytest.mark.sanity
    def test_text_required(self) -> None:
        """An empty answer fails only when required; quotes are fine."""
        assert names.text_error("") == ""
        assert names.text_error("  ", required=True)
        assert names.text_error("My Project", required=True) == ""
        assert names.text_error('Acme "Rocket" Tools') == ""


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


class TestRegistryNames:
    """Test suite for registry_names."""

    @pytest.mark.smoke
    def test_maps_chosen_registries(self) -> None:
        """Each chosen registry maps to its publish name; ghcr has no lookup."""
        assert names.registry_names(["pypi", "npm", "ghcr"], "text-stats", "@me") == {
            "pypi": "text-stats",
            "npm": "@me/text-stats",
        }
        assert names.registry_names(None, "x") == {}


class TestMaintainersValidation:
    """Test suite for maintainers_error."""

    @pytest.mark.sanity
    def test_valid_maintainers_and_optional_affiliation(self) -> None:
        """Personal handles, org/team slugs, and optional affiliation pass."""
        assert (
            names.maintainers_error(
                [
                    {
                        "name": "Ada Lovelace",
                        "github": "ada",
                        "areas": ["all"],
                        "access": ["admin", "release", "secrets"],
                        "affiliation": "Analytical Engine Lab",
                    },
                    {
                        "name": "Core Team",
                        "github": "org/maintainers",
                        "areas": ["docs"],
                        "access": ["release"],
                    },
                ]
            )
            == ""
        )

    @pytest.mark.regression
    def test_rejects_bad_access_empty_areas_dups_and_release_cap(self) -> None:
        """Bad access, empty areas, duplicates, bad affiliation, and >6 release fail."""
        assert "unknown access" in names.maintainers_error(
            [
                {
                    "name": "Ada",
                    "github": "ada",
                    "areas": ["all"],
                    "access": ["release-typo"],
                }
            ]
        )
        assert "non-empty list" in names.maintainers_error(
            [{"name": "Ada", "github": "ada", "areas": [], "access": ["admin"]}]
        )
        assert "duplicate" in names.maintainers_error(
            [
                {"name": "Ada", "github": "Ada", "areas": ["all"]},
                {"name": "Ada 2", "github": "@ada", "areas": ["docs"]},
            ]
        )
        assert "affiliation" in names.maintainers_error(
            [
                {
                    "name": "Ada",
                    "github": "ada",
                    "areas": ["all"],
                    "affiliation": "Bad --> Line",
                }
            ]
        )
        seven_release = [
            {
                "name": f"User {i}",
                "github": f"user-{i}",
                "areas": ["all"],
                "access": ["release"],
            }
            for i in range(7)
        ]
        assert "at most 6" in names.maintainers_error(seven_release)
