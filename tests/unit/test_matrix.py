# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""Unit tests for the render matrix (src/hello_agentic/matrix.py)."""

from __future__ import annotations

import itertools

import pytest

from extensions.blocks import block_errors
from hello_agentic import matrix

pytestmark = pytest.mark.unit


@pytest.fixture(scope="module")
def pairwise() -> list[matrix.MatrixCase]:
    """The pairwise cases, built once."""
    return matrix.pairwise_cases()


class TestIsLegal:
    """Test suite for is_legal."""

    @pytest.mark.smoke
    def test_defaults_are_legal(self) -> None:
        """The first value of every factor makes a legal row."""
        assert matrix.is_legal(
            {name: values[0] for name, values in matrix.FACTORS.items()}
        )

    @pytest.mark.sanity
    @pytest.mark.parametrize(
        "change",
        [
            {"size": "general", "registries": "pypi"},
            {"oci": False, "registries": "ghcr"},
            {"registries": "none", "pypi_repository": "testpypi"},
            {"size": "general", "fuzzing": True},
            {"size": "general", "python_versions": "newest"},
            {"stack": "crates"},
            {"size": "polyglot", "registries": "every"},
            {"size": "polyglot", "stack": "crates", "oci": False, "registries": "ghcr"},
            {"size": "polyglot", "stack": "all", "oci": False, "registries": "none"},
            {"size": "python", "web_framework": "astro"},
            {"docs": False, "pages": False},
        ],
    )
    def test_rules(self, change: dict[str, object]) -> None:
        """Each rule rejects the combination it guards."""
        row = {name: values[0] for name, values in matrix.FACTORS.items()} | change
        assert not matrix.is_legal(row)


class TestPairwiseCases:
    """Test suite for pairwise_cases."""

    @pytest.mark.smoke
    def test_small(self, pairwise: list[matrix.MatrixCase]) -> None:
        """The pairwise set stays small relative to the full cross product."""
        assert 10 <= len(pairwise) <= 65

    @pytest.mark.sanity
    def test_every_legal_pair_is_covered(
        self, pairwise: list[matrix.MatrixCase]
    ) -> None:
        """Every pair of values that some legal row holds appears in a case."""
        legal: set[tuple[str, object, str, object]] = set()
        for row in matrix.legal_rows():
            legal |= {
                (a, row[a], b, row[b])
                for a, b in itertools.combinations(matrix.FACTORS, 2)
            }
        covered = {
            (a, case.factors[a], b, case.factors[b])
            for case in pairwise
            for a, b in itertools.combinations(matrix.FACTORS, 2)
        }
        assert legal - covered == set()

    @pytest.mark.sanity
    def test_answers_pass_the_validators(
        self, pairwise: list[matrix.MatrixCase]
    ) -> None:
        """Each case's answers pass the copier validators they touch."""
        for case in pairwise:
            answers = case.answers
            primary = answers.get("primary")
            errors = block_errors(answers["blocks"], answers["size"], primary)
            assert errors == "", case.name
            assert answers["agent_engine"] in answers["providers"], case.name
            if "ghcr" in answers["registries"]:
                assert "oci" in answers["blocks"], case.name
            assert ("pypi_repository" in answers) == ("pypi" in answers["registries"])

    @pytest.mark.regression
    def test_covers_blind_spot_factors(self, pairwise: list[matrix.MatrixCase]) -> None:
        """Pairwise covers web-astro, rust/web-first-py, and dependabot/none."""
        assert any(
            case.answers["size"] == "web"
            and case.answers.get("web_framework") == "astro"
            for case in pairwise
        )
        for stack_name, expected_primary in (
            ("rust-first-py", "rust"),
            ("web-first-py", "web"),
        ):
            assert any(
                case.factors["stack"] == stack_name
                and case.answers.get("primary") == expected_primary
                and "python" in case.answers["blocks"]
                for case in pairwise
            ), stack_name
        updaters = {case.answers["dependency_updater"] for case in pairwise}
        assert updaters == {"renovate", "dependabot", "none"}

    @pytest.mark.regression
    def test_stable(self, pairwise: list[matrix.MatrixCase]) -> None:
        """Two runs give the same cases in the same order, so names are stable."""
        again = matrix.pairwise_cases()
        assert [c.factors for c in again] == [c.factors for c in pairwise]


class TestFullCases:
    """Test suite for full_cases."""

    @pytest.mark.sanity
    def test_every_block_selection(self) -> None:
        """Each legal size, docs, oci, stack and registries combination renders once."""
        shaping = ("size", "docs", "oci", "stack", "registries")
        seen = [
            tuple(case.factors[name] for name in shaping)
            for case in matrix.full_cases()
        ]
        assert len(seen) == len(set(seen)) == 132
        assert ("general", False, False, "none", "none") in seen
        assert ("rust", True, True, "none", "every") in seen
        assert ("web", True, True, "none", "ghcr") in seen
        assert ("polyglot", True, True, "all", "every") in seen
        assert ("polyglot", True, True, "rust-first-py", "every") in seen
        assert ("polyglot", True, True, "web-first-py", "both") in seen
        assert ("polyglot", True, False, "all", "none") not in seen


class TestCaseAnswers:
    """Test suite for case_answers."""

    @pytest.mark.sanity
    def test_general_drops_python_answers(self) -> None:
        """A general row carries no Python answers and keeps the example names."""
        row = {name: values[0] for name, values in matrix.FACTORS.items()}
        answers = matrix.case_answers(row | {"size": "general", "docs": False})
        assert answers["project_name"] == "hello-agentic-apache2.0"
        assert "python_versions" not in answers
        assert "pages" not in answers
        assert answers["blocks"] == ["oci"]

    @pytest.mark.sanity
    def test_illegal_row_raises(self) -> None:
        """An illegal row is refused instead of rendered."""
        row = {name: values[0] for name, values in matrix.FACTORS.items()}
        with pytest.raises(ValueError, match="illegal matrix row"):
            matrix.case_answers(row | {"oci": False, "registries": "ghcr"})

    @pytest.mark.regression
    def test_providers_list_is_fresh_copy(self) -> None:
        """Mutating case_answers()['providers'] never mutates PROVIDER_SETS."""
        row = {name: values[0] for name, values in matrix.FACTORS.items()}
        first = matrix.case_answers(row)
        first["providers"].append("evil-provider")
        second = matrix.case_answers(row)
        assert "evil-provider" not in second["providers"]
        assert "evil-provider" not in matrix.PROVIDER_SETS["all"][0]
        assert isinstance(matrix.PROVIDER_SETS["all"][0], tuple)

    @pytest.mark.regression
    def test_web_astro_and_dependency_updater(self) -> None:
        """web_framework=astro and dependency_updater propagate to answers."""
        row = {name: values[0] for name, values in matrix.FACTORS.items()}
        web_astro = matrix.case_answers(
            row
            | {"size": "web", "web_framework": "astro", "dependency_updater": "none"}
        )
        assert web_astro["web_framework"] == "astro"
        assert web_astro["blocks"] == ["docs", "oci", "web"]
        assert web_astro["dependency_updater"] == "none"

        rust_py = matrix.case_answers(
            row
            | {
                "size": "polyglot",
                "stack": "rust-first-py",
                "dependency_updater": "dependabot",
            }
        )
        assert rust_py["primary"] == "rust"
        assert "python" in rust_py["blocks"]
        assert "rust" in rust_py["blocks"]
        assert rust_py["dependency_updater"] == "dependabot"


class TestMatrixCases:
    """Test suite for matrix_cases."""

    @pytest.mark.smoke
    @pytest.mark.parametrize(
        ("kind", "prefix"), [("pairwise", "pairwise-"), ("full", "full-")]
    )
    def test_kinds(self, kind: str, prefix: str) -> None:
        """Each kind returns its own named cases."""
        assert all(case.name.startswith(prefix) for case in matrix.matrix_cases(kind))

    @pytest.mark.smoke
    def test_none_is_empty(self) -> None:
        """The ``none`` kind returns no cases."""
        assert matrix.matrix_cases("none") == []

    @pytest.mark.sanity
    def test_unknown_kind(self) -> None:
        """An unknown kind names the valid ones."""
        with pytest.raises(ValueError, match="expected pairwise, full or none"):
            matrix.matrix_cases("everything")

    @pytest.mark.smoke
    def test_summary(self) -> None:
        """The summary lists only factors that differ from their defaults."""
        first = matrix.full_cases()[0]
        assert first.summary == "defaults"
        assert matrix.full_cases()[1].summary == "registries=pypi"


class TestRegistriesFor:
    """Test suite for registries_for."""

    @pytest.mark.regression
    def test_returns_fresh_list(self) -> None:
        """Mutating the returned list never mutates REGISTRY_SETS."""
        row = {name: values[0] for name, values in matrix.FACTORS.items()} | {
            "registries": "pypi"
        }
        first = matrix.registries_for(row)
        first.append("mutated")
        assert matrix.registries_for(row) == ["pypi"]
        assert matrix.REGISTRY_SETS["pypi"] == ("pypi",)
