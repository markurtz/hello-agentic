# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""Unit tests for the render matrix (src/template_tools/matrix.py)."""

from __future__ import annotations

import itertools

import pytest

from extensions.blocks import block_errors
from template_tools import matrix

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
        assert 10 <= len(pairwise) <= 50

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
        assert len(seen) == len(set(seen)) == 108
        assert ("general", False, False, "none", "none") in seen
        assert ("rust", True, True, "none", "every") in seen
        assert ("web", True, True, "none", "ghcr") in seen
        assert ("polyglot", True, True, "all", "every") in seen
        assert ("polyglot", True, False, "all", "none") not in seen


class TestCaseAnswers:
    """Test suite for case_answers."""

    @pytest.mark.sanity
    def test_general_drops_python_answers(self) -> None:
        """A general row carries no Python answers and keeps the example names."""
        row = {name: values[0] for name, values in matrix.FACTORS.items()}
        answers = matrix.case_answers(row | {"size": "general", "docs": False})
        assert answers["project_name"] == "template-apache2.0"
        assert "python_versions" not in answers
        assert "pages" not in answers
        assert answers["blocks"] == ["oci"]

    @pytest.mark.sanity
    def test_illegal_row_raises(self) -> None:
        """An illegal row is refused instead of rendered."""
        row = {name: values[0] for name, values in matrix.FACTORS.items()}
        with pytest.raises(ValueError, match="illegal matrix row"):
            matrix.case_answers(row | {"oci": False, "registries": "ghcr"})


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
