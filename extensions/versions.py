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

"""
Python and Node version matrices derived from the answers (A4.5, A2.4).

``pyproject.toml``, mise pins and CI matrices all read versions through these
helpers, so one answer (``python_versions`` or ``node_lts``) drives every file.

Example:
    .. code-block:: python

        from extensions.versions import pr_matrix, python_min

        versions = ["3.11", "3.12", "3.13", "3.14", "3.15"]
        assert python_min(versions) == "3.11"
        assert pr_matrix(versions) == ["3.11", "3.15"]
"""

from __future__ import annotations

import datetime as dt
from typing import Annotated, Any

from jinja2.ext import Extension

__all__ = [
    "NODE_LTS",
    "PYTHON_VERSIONS",
    "VersionsExtension",
    "current_year",
    "pr_matrix",
    "python_classifiers",
    "python_min",
    "sort_versions",
]

PYTHON_VERSIONS: Annotated[
    tuple[str, ...],
    "Python versions offered by the python_versions question (A1.4).",
] = ("3.11", "3.12", "3.13", "3.14", "3.15")
NODE_LTS: Annotated[
    tuple[str, ...],
    "Node LTS lines offered by the node_lts question; apps run on the first (A1.7).",
] = ("24", "26")


class VersionsExtension(Extension):
    """
    Add the version helpers as Jinja filters and globals.

    Filters: ``sort_versions``, ``python_min``, ``python_classifiers`` and
    ``pr_matrix``. Globals: ``current_year``, ``PYTHON_VERSIONS`` and
    ``NODE_LTS``.
    """

    def __init__(self, environment: Any) -> None:
        super().__init__(environment)
        environment.filters.update(
            pr_matrix=pr_matrix,
            python_classifiers=python_classifiers,
            python_min=python_min,
            sort_versions=sort_versions,
        )
        environment.globals.update(
            NODE_LTS=list(NODE_LTS),
            PYTHON_VERSIONS=list(PYTHON_VERSIONS),
            current_year=current_year,
        )


def sort_versions(versions: list[str] | tuple[str, ...] | None) -> list[str]:
    """
    Sort dotted versions numerically and drop duplicates.

    :param versions: Versions such as ``["3.15", "3.11"]``.
    :returns: The versions in ascending numeric order.
    """
    return sorted({str(item) for item in versions or ()}, key=_version_key)


def python_min(versions: list[str] | None) -> str:
    """
    Return the oldest supported Python version, for ``requires-python``.

    :param versions: The ``python_versions`` answer; the full range when empty.
    :returns: The lowest version.
    """
    return sort_versions(versions or PYTHON_VERSIONS)[0]


def python_classifiers(versions: list[str] | None) -> list[str]:
    """
    Build the trove classifiers for the supported Python versions.

    :param versions: The ``python_versions`` answer.
    :returns: One ``Programming Language :: Python :: X.Y`` entry per version.
    """
    return [
        f"Programming Language :: Python :: {item}" for item in sort_versions(versions)
    ]


def pr_matrix(versions: list[str] | None) -> list[str]:
    """
    Pick the versions PR runs test: the oldest and the newest (A2.4).

    :param versions: Supported versions.
    :returns: The first and last version, or all of them when there are two or fewer.
    """
    ordered = sort_versions(versions)
    return ordered if len(ordered) <= 2 else [ordered[0], ordered[-1]]  # noqa: PLR2004


def current_year() -> int:
    """
    Return the current UTC year, the default for the ``year`` question.

    :returns: The year as an integer.
    """
    return dt.datetime.now(tz=dt.UTC).year


def _version_key(version: str) -> tuple[int, ...]:
    """
    Turn a dotted version into a tuple that sorts numerically.

    :param version: A version such as ``"3.11"``.
    :returns: The numeric parts, such as ``(3, 11)``.
    """
    return tuple(int(part) for part in str(version).split("."))
