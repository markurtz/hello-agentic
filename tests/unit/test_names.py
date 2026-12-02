# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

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
        "value",
        [
            "Bad_Name",
            "trailing-",
            "double--hyphen",
            "9lives",
            "good-name\n",
            " good-name",
        ],
    )
    def test_invalid_slugs(self, value: str) -> None:
        """Invalid slugs produce a message."""
        assert names.slug_error(value)

    @pytest.mark.regression
    def test_rust_keyword_slug_rejected_only_for_rust_primary(self) -> None:
        """Rust keywords are rejected as slugs only when primary is rust (LOW-01)."""
        assert names.slug_error("async") == ""
        assert names.slug_error("async", primary="python") == ""
        assert "Rust keyword" in names.slug_error("async", primary="rust")

    @pytest.mark.sanity
    @pytest.mark.parametrize("value", ["hello-agentic-apache2.0", "Repo_Name", "a"])
    def test_valid_repo_names(self, value: str) -> None:
        """GitHub repo names may hold dots, underscores and capitals."""
        assert names.repo_name_error(value) == ""

    @pytest.mark.sanity
    @pytest.mark.parametrize(
        "value", ["", ".", "..", "has space", "x" * 101, "repo\n", " repo"]
    )
    def test_invalid_repo_names(self, value: str) -> None:
        """Empty, reserved, spaced and overlong repo names produce a message."""
        assert names.repo_name_error(value)

    @pytest.mark.sanity
    def test_invalid_package_and_scope(self) -> None:
        """Invalid package names and scopes produce a message."""
        assert names.package_error("bad-name")
        assert names.package_error("class")
        assert names.package_error("good_name\n")
        assert names.package_error(" good_name")
        assert names.npm_scope_error("owner")
        assert names.npm_scope_error("@owner\n")
        assert names.npm_scope_error(" @owner")

    @pytest.mark.regression
    @pytest.mark.parametrize(
        "value", ["", "me@example.com", "first.last+tag@mail.example.org"]
    )
    def test_valid_emails(self, value: str) -> None:
        """An empty answer or a plausible address passes."""
        assert names.email_error(value) == ""

    @pytest.mark.regression
    @pytest.mark.parametrize(
        "value",
        [
            "me",
            "me@localhost",
            "me @example.com",
            "a@b@c.com",
            " me@example.com",
            "me@example.com ",
            "me@example.com\n",
            "a-->b@example.com",
            "a{{1}}@example.com",
            "a{%if%}@example.com",
        ],
    )
    def test_invalid_emails(self, value: str) -> None:
        """Malformed, padded or injection-bearing addresses produce a message."""
        assert names.email_error(value)

    @pytest.mark.sanity
    @pytest.mark.parametrize("value", ["octocat", "my-org", "a" * 39])
    def test_valid_owners(self, value: str) -> None:
        """GitHub logins pass the owner check."""
        assert names.owner_error(value) == ""

    @pytest.mark.regression
    @pytest.mark.parametrize(
        "value",
        [
            "",
            "-me",
            "me-",
            "a--b",
            "org/team",
            "a" * 40,
            " octocat",
            "octocat ",
            "octocat\n",
        ],
    )
    def test_invalid_owners(self, value: str) -> None:
        """Teams, edge hyphens, padded and long names are not owners."""
        assert names.owner_error(value)

    @pytest.mark.regression
    @pytest.mark.parametrize(
        "value",
        [
            "bad--org-/team",
            "bad-org-/team",
            " octocat",
            "octocat ",
            "octocat\n",
            "@octocat",
        ],
    )
    def test_invalid_handles(self, value: str) -> None:
        """Malformed org/team, padded or @-prefixed handles are refused."""
        assert names.handle_error(value)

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
    """Test suite for name_warnings and is_offline."""

    @pytest.mark.smoke
    def test_offline_skips(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """HELLO_AGENTIC_OFFLINE skips the network entirely."""
        monkeypatch.setenv("HELLO_AGENTIC_OFFLINE", "1")
        assert names.name_warnings({"pypi": "requests"}) == []

    @pytest.mark.regression
    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            ("", False),
            ("0", False),
            ("false", False),
            ("FALSE", False),
            ("no", False),
            ("off", False),
            ("1", True),
            ("true", True),
            ("yes", True),
            ("on", True),
            (" 1 ", True),
        ],
    )
    def test_is_offline_truthiness(
        self, monkeypatch: pytest.MonkeyPatch, value: str, expected: bool
    ) -> None:
        """HELLO_AGENTIC_OFFLINE reads boolean-like strings consistently (HIGH-10)."""
        monkeypatch.setenv("HELLO_AGENTIC_OFFLINE", value)
        assert names.is_offline() is expected

    @pytest.mark.regression
    def test_falsy_offline_env_still_checks_registry(
        self, monkeypatch: pytest.MonkeyPatch, mocker: MockerFixture
    ) -> None:
        """HELLO_AGENTIC_OFFLINE=0 or false does not disable name lookups (HIGH-10)."""
        mocker.patch.object(names, "_is_taken", return_value=True)
        for value in ("0", "false"):
            monkeypatch.setenv("HELLO_AGENTIC_OFFLINE", value)
            assert names.name_warnings({"pypi": "name"}) == [
                "pypi: name is already taken"
            ]

    @pytest.mark.sanity
    def test_unknown_results_are_silent(
        self, monkeypatch: pytest.MonkeyPatch, mocker: MockerFixture
    ) -> None:
        """Network failures never produce warnings."""
        monkeypatch.delenv("HELLO_AGENTIC_OFFLINE", raising=False)
        mocker.patch.object(names, "_is_taken", return_value=None)
        assert names.name_warnings({"pypi": "name", "crates": "name"}) == []

    @pytest.mark.sanity
    def test_taken_names_warn(
        self, monkeypatch: pytest.MonkeyPatch, mocker: MockerFixture
    ) -> None:
        """A taken name produces one warning naming the registry."""
        monkeypatch.delenv("HELLO_AGENTIC_OFFLINE", raising=False)
        mocker.patch.object(names, "_is_taken", return_value=True)
        assert names.name_warnings({"pypi": "name"}) == ["pypi: name is already taken"]

    @pytest.mark.regression
    def test_multiple_names_per_registry_warn(
        self, monkeypatch: pytest.MonkeyPatch, mocker: MockerFixture
    ) -> None:
        """Multiple candidate names per registry each produce a warning (MED-03)."""
        monkeypatch.delenv("HELLO_AGENTIC_OFFLINE", raising=False)
        mocker.patch.object(names, "_is_taken", return_value=True)
        assert names.name_warnings(
            {"pypi": ["text-stats", "text-stats-core"], "crates": "text-stats-core"}
        ) == [
            "pypi: text-stats is already taken",
            "pypi: text-stats-core is already taken",
            "crates: text-stats-core is already taken",
        ]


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

    @pytest.mark.regression
    def test_block_aware_crate_and_pypi_names(self) -> None:
        """Enabled blocks determine published PyPI, crates.io and npm names (MED-03)."""
        # Polyglot with python primary, python-ext + wasm on, cli off:
        # crates checks <slug>-core only (not <slug>); pypi checks both.
        assert names.registry_names(
            ["pypi", "crates", "npm"],
            "text-stats",
            "@me",
            enabled_blocks=["core", "python", "python-ext", "rust", "wasm"],
            size="polyglot",
            primary="python",
        ) == {
            "pypi": ["text-stats", "text-stats-core"],
            "crates": "text-stats-core",
            "npm": "@me/text-stats",
        }
        # Polyglot with python primary and cli on checks <slug>-core and <slug>.
        assert names.registry_names(
            ["crates"],
            "text-stats",
            enabled_blocks=["core", "python", "rust", "cli"],
            size="polyglot",
            primary="python",
        ) == {"crates": ["text-stats-core", "text-stats"]}
        # Polyglot with rust primary and cli on checks <slug> and <slug>-cli.
        assert names.registry_names(
            ["crates"],
            "text-stats",
            enabled_blocks=["core", "rust", "cli"],
            size="polyglot",
            primary="rust",
        ) == {"crates": ["text-stats", "text-stats-cli"]}
        # Rust single-package checks <slug>.
        assert names.registry_names(
            ["crates"],
            "text-stats",
            enabled_blocks=["core", "rust"],
            size="rust",
        ) == {"crates": "text-stats"}
        # Web without wasm omits npm.
        assert (
            names.registry_names(
                ["npm"],
                "text-stats",
                "@me",
                enabled_blocks=["core", "web"],
                size="web",
            )
            == {}
        )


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

    @pytest.mark.regression
    def test_rejects_injection_and_padded_github_in_maintainers(self) -> None:
        """Maintainer name, areas and github handles enforce HIGH-07 checks."""
        assert "name" in names.maintainers_error(
            [{"name": "Evil\n-->{{1}}", "github": "ada", "areas": ["all"]}]
        )
        assert "areas" in names.maintainers_error(
            [{"name": "Ada", "github": "ada", "areas": ["all\n-->"]}]
        )
        assert "areas" in names.maintainers_error(
            [{"name": "Ada", "github": "ada", "areas": ["{{ x }}"]}]
        )
        assert names.maintainers_error(
            [{"name": "Ada", "github": "@@markurtz", "areas": ["all"]}]
        )
        assert names.maintainers_error(
            [{"name": "Ada", "github": " ada", "areas": ["all"]}]
        )
        assert names.maintainers_error(
            [{"name": "Ada", "github": "ada\n", "areas": ["all"]}]
        )
