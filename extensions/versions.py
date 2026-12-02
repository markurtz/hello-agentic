# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
Python and Node version matrices derived from the answers.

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
import re
from typing import Annotated, Any

from jinja2.ext import Extension

__all__ = [
    "NODE_LTS",
    "NODE_RELEASES",
    "PYTHON_PRERELEASES",
    "PYTHON_VERSIONS",
    "RUST_MSRV",
    "RUST_STABLE",
    "VersionsExtension",
    "current_year",
    "pr_matrix",
    "python_classifiers",
    "python_min",
    "sort_versions",
]

_PRE_LABELS: Annotated[
    dict[str, int],
    "PEP 440 pre-release tag rank: alpha < beta < rc.",
] = {
    "a": 0,
    "alpha": 0,
    "b": 1,
    "beta": 1,
    "c": 2,
    "pre": 2,
    "preview": 2,
    "rc": 2,
}
_PEP440_RE: Annotated[
    re.Pattern[str],
    "PEP 440 version parser for release, pre-release, post and dev segments.",
] = re.compile(
    r"""
    \A\s*v?
    (?P<release>[0-9]+(?:\.[0-9]+)*)
    (?P<pre>[-_.]?(?P<pre_l>alpha|beta|preview|pre|rc|a|b|c)[-_.]?(?P<pre_n>[0-9]+)?)?
    (?P<post>(?:-(?P<post_n1>[0-9]+))|(?:[-_.]?(?:post|rev|r)[-_.]?(?P<post_n2>[0-9]+)?))?
    (?P<dev>[-_.]?dev[-_.]?(?P<dev_n>[0-9]+)?)?
    \s*\Z
    """,
    re.IGNORECASE | re.VERBOSE,
)

PYTHON_VERSIONS: Annotated[
    tuple[str, ...],
    "Python versions offered by the python_versions question.",
] = ("3.11", "3.12", "3.13", "3.14", "3.15")
PYTHON_PRERELEASES: Annotated[
    tuple[str, ...],
    "Offered versions with no final release yet; their CI cells may fail. "
    "Empty while every offered version is final.",
] = ()
NODE_LTS: Annotated[
    tuple[str, ...],
    "Node LTS lines offered by the node_lts question, newest first; "
    "apps run on the first.",
] = ("26", "24")
NODE_RELEASES: Annotated[
    dict[str, str],
    "The Node release new renders pin for each LTS line; repos bump it themselves "
    "afterwards (mise upgrade --bump).",
] = {"26": "26.13.1", "24": "24.22.3"}
RUST_MSRV: Annotated[
    str,
    "The rust-version new renders support: latest stable (1.100 in November "
    "2026) minus two. Repos raise it themselves in a normal PR afterwards.",
] = "1.98"
RUST_STABLE: Annotated[
    str,
    "The exact toolchain rust-toolchain.toml pins in new renders; "
    "Renovate (rust toolchain group) moves it to each new stable release.",
] = "1.100.0"


class VersionsExtension(Extension):
    """
    Add the version helpers as Jinja filters and globals.

    Filters: ``sort_versions``, ``python_min``, ``python_classifiers`` and
    ``pr_matrix``. Globals: ``current_year``, ``PYTHON_VERSIONS``,
    ``PYTHON_PRERELEASES``, ``NODE_LTS``, ``NODE_RELEASES``, ``RUST_MSRV`` and
    ``RUST_STABLE``.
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
            NODE_RELEASES=dict(NODE_RELEASES),
            PYTHON_PRERELEASES=list(PYTHON_PRERELEASES),
            PYTHON_VERSIONS=list(PYTHON_VERSIONS),
            RUST_MSRV=RUST_MSRV,
            RUST_STABLE=RUST_STABLE,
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
    Pick the versions PR runs test: the oldest and the newest.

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


def _version_key(
    version: str,
) -> tuple[tuple[int, ...], tuple[int, int], tuple[int, int], tuple[int, int]]:
    """
    Turn a PEP 440 version into a tuple that sorts in release order.

    :param version: A version such as ``"3.11"`` or ``"3.15rc1"``.
    :returns: ``(release, pre, post, dev)`` ordering
        ``.devN < a < b < rc < final < .postN``.
    :raises ValueError: If ``version`` is not a recognizable PEP 440 version.
    """
    match = _PEP440_RE.fullmatch(str(version))
    if match is None:
        raise ValueError(f"invalid version: {version!r}")
    parts = [int(part) for part in match.group("release").split(".")]
    while len(parts) > 1 and parts[-1] == 0:
        parts.pop()
    release = tuple(parts)
    has_pre = match.group("pre") is not None
    has_post = match.group("post") is not None
    has_dev = match.group("dev") is not None
    if has_pre:
        pre_tag = _PRE_LABELS[match.group("pre_l").lower()]
        pre_num = int(match.group("pre_n") or 0)
        pre = (pre_tag, pre_num)
    elif has_dev and not has_post:
        pre = (-1, 0)
    else:
        pre = (3, 0)
    if has_post:
        post_raw = match.group("post_n1") or match.group("post_n2") or "0"
        post = (1, int(post_raw))
    else:
        post = (0, 0)
    dev = (0, int(match.group("dev_n") or 0)) if has_dev else (1, 0)
    return (release, pre, post, dev)
