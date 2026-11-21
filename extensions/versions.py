"""Python and Node version matrices from the answers (A4.5, A2.4)."""

from __future__ import annotations

import datetime as dt
from typing import Any

from jinja2.ext import Extension

PYTHON_VERSIONS = ("3.11", "3.12", "3.13", "3.14", "3.15")
NODE_LTS = ("24", "26")


def _key(version: str) -> tuple[int, ...]:
    return tuple(int(p) for p in str(version).split("."))


def sort_versions(versions: list[str] | tuple[str, ...] | None) -> list[str]:
    return sorted({str(v) for v in versions or ()}, key=_key)


def python_min(versions: list[str] | None) -> str:
    return sort_versions(versions or PYTHON_VERSIONS)[0]


def python_classifiers(versions: list[str] | None) -> list[str]:
    return [f"Programming Language :: Python :: {v}" for v in sort_versions(versions)]


def pr_matrix(versions: list[str] | None) -> list[str]:
    """PRs test the oldest and newest version only (A2.4)."""
    ordered = sort_versions(versions)
    return ordered if len(ordered) <= 2 else [ordered[0], ordered[-1]]


def current_year() -> int:
    return dt.datetime.now(tz=dt.UTC).year


class VersionsExtension(Extension):
    def __init__(self, environment: Any) -> None:
        super().__init__(environment)
        environment.filters.update(
            sort_versions=sort_versions,
            python_min=python_min,
            python_classifiers=python_classifiers,
            pr_matrix=pr_matrix,
        )
        environment.globals.update(
            current_year=current_year,
            PYTHON_VERSIONS=list(PYTHON_VERSIONS),
            NODE_LTS=list(NODE_LTS),
        )
