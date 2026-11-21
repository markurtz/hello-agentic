from __future__ import annotations

from extensions import versions


def test_sorting_is_numeric() -> None:
    assert versions.sort_versions(["3.15", "3.9", "3.11"]) == ["3.9", "3.11", "3.15"]


def test_min_and_classifiers() -> None:
    assert versions.python_min(["3.13", "3.11"]) == "3.11"
    assert versions.python_min(None) == "3.11"
    assert versions.python_classifiers(["3.12", "3.11"]) == [
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ]


def test_pr_matrix_keeps_ends() -> None:
    assert versions.pr_matrix(list(versions.PYTHON_VERSIONS)) == ["3.11", "3.15"]
    assert versions.pr_matrix(["3.12"]) == ["3.12"]


def test_current_year() -> None:
    assert versions.current_year() >= 2026
