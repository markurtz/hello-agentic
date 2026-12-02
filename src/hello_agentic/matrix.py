# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
Render matrix: answer sets that cover the template's branches.

The examples cover the showcases; the matrix covers the combinations between
them. ``pairwise_cases`` picks a small set of answer sets in which every legal
pair of factor values appears at least once, which catches most interaction
bugs at a fraction of the full product. It is a greedy search over every legal
row, not allpairspy: allpairspy's filter drops legal pairs once rules apply.
``full_cases`` renders every legal block and registry combination with the
other answers at their defaults.
Each case starts from the example of its size, so names and authors match the
showcases.

Example:
    .. code-block:: python

        from hello_agentic.matrix import pairwise_cases

        for case in pairwise_cases():
            print(case.name, case.summary)
"""

from __future__ import annotations

import itertools
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Annotated, Any

from extensions.versions import PYTHON_VERSIONS
from hello_agentic.render import example_answers

__all__ = [
    "FACTORS",
    "PRIMARIES",
    "PROVIDER_SETS",
    "REGISTRY_SETS",
    "STACKS",
    "MatrixCase",
    "case_answers",
    "full_cases",
    "is_legal",
    "legal_rows",
    "matrix_cases",
    "pairwise_cases",
    "registries_for",
]

FACTORS: Annotated[
    dict[str, tuple[Any, ...]],
    "Matrix factors and their values. The first value of each factor is its default.",
] = {
    "size": ("python", "general", "rust", "web", "polyglot"),
    "docs": (True, False),
    "oci": (True, False),
    "stack": (
        "none",
        "crates",
        "wasm-astro",
        "all",
        "rust-first",
        "rust-first-py",
        "web-first",
        "web-first-py",
    ),
    "web_framework": ("next", "astro"),
    "registries": ("none", "pypi", "ghcr", "both", "every"),
    "pypi_repository": ("pypi", "testpypi"),
    "python_versions": ("all", "newest", "edges"),
    "fuzzing": (False, True),
    "pages": (True, False),
    "github_discussions": (False, True),
    "providers": ("all", "claude", "copilot-gemini", "antigravity-codex"),
    "agent_review": ("on-request", "always", "never"),
    "dependency_updater": ("renovate", "dependabot", "none"),
}
STACKS: Annotated[
    dict[str, tuple[tuple[str, ...], str | None]],
    "The polyglot blocks and the web_framework answer for each value of the "
    "stack factor. The Python root is always on in the polyglot size.",
] = {
    "none": ((), None),
    "crates": (("rust", "cli", "python-ext"), None),
    "wasm-astro": (("rust", "wasm", "web"), "astro"),
    # Every block; the api needs the oci block for its image.
    "all": (
        (
            "rust",
            "cli",
            "python-ext",
            "wasm",
            "web",
            "api",
            "db",
            "contract",
            "notebooks",
            "desktop",
        ),
        "next",
    ),
    # Rooted on the core crate or on the web app (PRIMARIES).
    "rust-first": (("rust", "cli", "wasm", "web", "desktop"), "next"),
    "rust-first-py": (("rust", "python", "cli", "python-ext"), None),
    "web-first": (("web", "rust", "wasm"), "astro"),
    "web-first-py": (("web", "python", "api", "db", "contract"), "next"),
}
PRIMARIES: Annotated[
    dict[str, str],
    "The primary answer of the stacks that are not rooted on the Python package.",
] = {
    "rust-first": "rust",
    "rust-first-py": "rust",
    "web-first": "web",
    "web-first-py": "web",
}
REGISTRY_SETS: Annotated[
    dict[str, tuple[str, ...]],
    "The registries answer for each value of the registries factor.",
] = {
    "none": (),
    "pypi": ("pypi",),
    "ghcr": ("ghcr",),
    "both": ("pypi", "ghcr"),
    # Every registry the row's blocks can publish to (registries_for).
    "every": ("pypi", "crates", "npm", "ghcr"),
}
PROVIDER_SETS: Annotated[
    dict[str, tuple[tuple[str, ...], str]],
    "The providers answer and the agent_engine that goes with it, for each "
    "value of the providers factor.",
] = {
    "all": (
        ("antigravity", "claude", "codex", "copilot", "cursor", "gemini"),
        "claude",
    ),
    "claude": (("claude",), "claude"),
    "copilot-gemini": (("copilot", "gemini"), "copilot"),
    "antigravity-codex": (("antigravity", "codex"), "codex"),
}


def _blocks_of(row: Mapping[str, Any]) -> set[str]:
    """Return the blocks a row turns on, before the internal ones."""
    blocks = set(STACKS[row["stack"]][0])
    blocks |= {"docs"} if row["docs"] else set()
    blocks |= {"oci"} if row["oci"] else set()
    if row["size"] == "rust":
        blocks.add("rust")
    elif row["size"] == "web":
        blocks.add("web")
    elif row["size"] == "python" or (
        row["size"] == "polyglot" and row["stack"] not in PRIMARIES
    ):
        blocks.add("python")
    return blocks


_NEEDS: Annotated[
    dict[str, str],
    "The block each registry publishes from.",
] = {"pypi": "python", "ghcr": "oci", "crates": "rust", "npm": "wasm"}


def registries_for(row: Mapping[str, Any]) -> list[str]:
    """
    Return the registries answer for a row.

    ``every`` keeps only the registries the row's blocks publish to; the other
    values are taken as they are, and the rules reject a missing block.

    :param row: A row with at least the size, docs, oci, stack and registries factors.
    :returns: The registries, in the question's order.
    """
    registries = REGISTRY_SETS[row["registries"]]
    if row["registries"] == "every":
        blocks = _blocks_of(row)
        return [registry for registry in registries if _NEEDS[registry] in blocks]
    return list(registries)


_RULES: Annotated[
    dict[str, Callable[[Mapping[str, Any]], bool]],
    "Legality rule per factor, over a full row of factor values. A rule only "
    "reads its own factor and the factors before it in FACTORS.",
] = {
    "stack": lambda row: (
        (row["stack"] == "none" or row["size"] == "polyglot")
        and (row["oci"] or "api" not in STACKS[row["stack"]][0])
    ),
    "web_framework": lambda row: row["web_framework"] == "next" or row["size"] == "web",
    "registries": lambda row: (
        all(_NEEDS[registry] in _blocks_of(row) for registry in registries_for(row))
        and (row["registries"] != "every" or bool({"rust", "wasm"} & _blocks_of(row)))
    ),
    "pypi_repository": lambda row: (
        row["pypi_repository"] == "pypi" or "pypi" in registries_for(row)
    ),
    "python_versions": lambda row: (
        row["python_versions"] == "all" or "python" in _blocks_of(row)
    ),
    "fuzzing": lambda row: not row["fuzzing"] or row["size"] not in ("general", "web"),
    "pages": lambda row: row["pages"] or row["docs"],
}


@dataclass(frozen=True)
class MatrixCase:
    """
    One render of the matrix: a name, its factor values and copier answers.

    :param name: Unique, stable name, used for render folders and test ids.
    :param factors: The factor values this case was built from.
    :param answers: Copier answers, the example of the size plus the factors.
    """

    name: str
    factors: dict[str, Any] = field(compare=False)
    answers: dict[str, Any] = field(compare=False)

    @property
    def summary(self) -> str:
        """The factors that differ from their defaults, as ``key=value`` pairs."""
        changed = [
            f"{key}={value}"
            for key, value in self.factors.items()
            if value != FACTORS[key][0]
        ]
        return " ".join(changed) or "defaults"


def is_legal(row: Mapping[str, Any]) -> bool:
    """
    Check whether a row of factor values can be rendered.

    :param row: A value for every factor, keyed by factor name.
    :returns: True when no rule is broken.
    """
    return all(rule(row) for rule in _RULES.values())


def legal_rows() -> list[dict[str, Any]]:
    """
    Return every legal row of the full factor product, in a fixed order.

    The rows are built factor by factor and a rule is checked as soon as its
    factor has a value, so illegal branches are cut early.

    :returns: The rows, in ``itertools.product`` order over ``FACTORS``.
    """
    names = list(FACTORS)
    rows: list[dict[str, Any]] = []

    def extend(row: dict[str, Any], depth: int) -> None:
        if depth == len(names):
            rows.append(dict(row))
            return
        name = names[depth]
        rule = _RULES.get(name)
        for value in FACTORS[name]:
            row[name] = value
            if rule is None or rule(row):
                extend(row, depth + 1)
        del row[name]

    extend({}, 0)
    return rows


def _pairs(row: Mapping[str, Any]) -> frozenset[tuple[str, Any, str, Any]]:
    return frozenset(
        (first, row[first], second, row[second])
        for first, second in itertools.combinations(FACTORS, 2)
    )


def _blocks_for_case(
    factors: Mapping[str, Any], *, python: bool
) -> tuple[list[str], str | None]:
    """Compute the enabled blocks and optional web framework for one matrix row."""
    stack, framework = STACKS[factors["stack"]]
    if factors["size"] == "rust":
        extra: Sequence[str] = ("rust",)
    elif factors["size"] == "web":
        extra, framework = ("web",), factors["web_framework"]
    else:
        extra = stack
    blocks = [
        name
        for name, on in (
            ("docs", factors["docs"]),
            ("python", python),
            ("oci", factors["oci"]),
        )
        if on
    ] + [b for b in extra if b not in {"docs", "python", "oci"}]
    return blocks, framework


def case_answers(factors: Mapping[str, Any]) -> dict[str, Any]:
    """
    Turn factor values into copier answers, starting from the size's example.

    :param factors: A full, legal row of factor values.
    :returns: Answers ready for ``render_example``'s ``overrides``.
    :raises ValueError: If the row is not legal.
    """
    if not is_legal(factors):
        raise ValueError(f"illegal matrix row: {dict(factors)}")
    blocks_set = _blocks_of(factors)
    python, rust = "python" in blocks_set, "rust" in blocks_set
    base = "polyglot" if factors["size"] in ("rust", "web") else factors["size"]
    answers = example_answers(base)
    answers["size"] = factors["size"]
    answers.pop("primary", None)
    for key in (
        "python_versions",
        "pypi_repository",
        "web_framework",
        "crates_dry_run",
        "npm_dry_run",
        "benchmarks",
        "fuzzing",
        "node_lts",
    ):
        answers.pop(key, None)
    blocks, framework = _blocks_for_case(factors, python=python)
    providers, engine = PROVIDER_SETS[factors["providers"]]
    versions = {
        "all": list(PYTHON_VERSIONS),
        "newest": [PYTHON_VERSIONS[-1]],
        "edges": [PYTHON_VERSIONS[0], PYTHON_VERSIONS[-1]],
    }[factors["python_versions"]]
    answers |= {
        "blocks": blocks,
        "registries": registries_for(factors),
        "github_discussions": factors["github_discussions"],
        "providers": list(providers),
        "agent_engine": engine,
        "agent_review": factors["agent_review"],
        "dependency_updater": factors["dependency_updater"],
    }
    if "pypi" in answers["registries"]:
        answers["pypi_repository"] = factors["pypi_repository"]
    # Dry runs keep the matrix from needing registry environments.
    if "crates" in answers["registries"]:
        answers["crates_dry_run"] = True
    if "npm" in answers["registries"]:
        answers["npm_dry_run"] = True
    if factors["size"] == "polyglot":
        answers["primary"] = PRIMARIES.get(factors["stack"], "python")
    if framework:
        answers["web_framework"] = framework
    if python:
        answers["python_versions"] = versions
    if python or rust:
        answers["fuzzing"] = factors["fuzzing"]
    if rust:
        # Benchmarks ride on the fuzzing factor, so the matrix stays pairwise-small.
        answers["benchmarks"] = factors["fuzzing"]
    if factors["docs"]:
        answers["pages"] = factors["pages"]
    else:
        answers.pop("pages", None)
    return answers


def _cases(prefix: str, rows: Sequence[Mapping[str, Any]]) -> list[MatrixCase]:
    return [
        MatrixCase(
            name=f"{prefix}-{index:02d}",
            factors=dict(row),
            answers=case_answers(row),
        )
        for index, row in enumerate(rows, start=1)
    ]


def pairwise_cases() -> list[MatrixCase]:
    """
    Return answer sets that cover every legal pair of factor values.

    A pair is legal when some legal row holds it. Each step takes the legal
    row that covers the most uncovered pairs, the first such row on a tie, so
    the result and its names are the same on every run and machine.

    :returns: The pairwise cases, named ``pairwise-01`` onwards.
    """
    candidates = [(row, _pairs(row)) for row in legal_rows()]
    uncovered = set().union(*(pairs for _, pairs in candidates))
    rows = []
    while uncovered:
        row, pairs = max(candidates, key=lambda item: len(item[1] & uncovered))
        rows.append(row)
        uncovered -= pairs
    return _cases("pairwise", rows)


def full_cases() -> list[MatrixCase]:
    """
    Return every legal combination of size, blocks, stack and registries.

    Every other factor stays at its default, the first value in ``FACTORS``.

    :returns: The full cases, named ``full-01`` onwards.
    """
    shaping = ("size", "docs", "oci", "stack", "registries")
    defaults = {name: values[0] for name, values in FACTORS.items()}
    rows = []
    for values in itertools.product(*(FACTORS[name] for name in shaping)):
        row = defaults | dict(zip(shaping, values, strict=True))
        if is_legal(row):
            rows.append(row)
    return _cases("full", rows)


def matrix_cases(kind: str) -> list[MatrixCase]:
    """
    Return the cases of one matrix by name.

    :param kind: ``pairwise``, ``full`` or ``none``.
    :returns: The cases; empty for ``none``.
    :raises ValueError: For any other kind.
    """
    match kind:
        case "pairwise":
            return pairwise_cases()
        case "full":
            return full_cases()
        case "none":
            return []
    raise ValueError(f"unknown matrix {kind!r} (expected pairwise, full or none)")
