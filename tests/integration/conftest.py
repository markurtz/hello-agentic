# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
Fixtures for integration tests: one fresh render per example.

Renders run once per session from the working tree, with copier's post-render
tasks skipped, so these tests need copier but no other tools. Besides the
examples and variants, every pairwise matrix case renders here too, so each
structural test runs over every legal pair of answers.
"""

from __future__ import annotations

import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from hello_agentic.matrix import pairwise_cases
from hello_agentic.render import EXAMPLES_DIR, render_example


@pytest.fixture(autouse=True, scope="session")
def _no_bytecode() -> Iterator[None]:
    """Keep integration module loads from writing .pyc files into renders."""
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        yield
    finally:
        sys.dont_write_bytecode = previous


EXAMPLES = sorted(path.parent.name for path in EXAMPLES_DIR.glob("*/answers.yml"))
# Extra renders over template branches the examples do not take: name, base
# example and the answers changed. Variants have no snapshot.
VARIANTS: dict[str, tuple[str, dict[str, Any]]] = {
    "docs-no-pages": ("general", {"pages": False, "github_discussions": True}),
    "python-fuzzing": ("python", {"fuzzing": True}),
    "general-oci": ("general", {"blocks": ["docs", "oci"], "registries": ["ghcr"]}),
    # A one-word slug, where slug, repo, package and dist names all coincide.
    "python-one-word": (
        "python",
        {
            "project_name": "wordy",
            "slug": "wordy",
            "repo_name": "wordy",
            "package_name": "wordy",
        },
    ),
    # Every agent intake channel and review on every PR: all nine agent jobs.
    "python-agents": (
        "python",
        {
            "agent_intake": [
                "local",
                "form",
                "mention",
                "label",
                "ci_failure",
                "bot_prs",
                "changelog",
                "docs_sync",
                "triage",
                "health_report",
            ],
            "agent_review": "always",
        },
    ),
    # The polyglot size with only its Python root, before other languages are added.
    "polyglot-python": ("python", {"size": "polyglot", "primary": "python"}),
    # The rust block alone (no CLI or binding, no fuzzing or benchmarks),
    # publishing to crates.io for real.
    "polyglot-crates": (
        "polyglot",
        {
            "blocks": ["docs", "python", "rust"],
            "registries": ["pypi", "crates"],
            "crates_dry_run": False,
            "fuzzing": False,
            "benchmarks": False,
        },
    ),
    # The wasm binding without the docs, CLI or Python binding, publishing to npm
    # for real and supporting one Node line.
    "polyglot-wasm": (
        "polyglot",
        {
            "blocks": ["python", "rust", "wasm"],
            "registries": ["npm"],
            "npm_dry_run": False,
            "npm_scope": "@acme",
            "node_lts": ["24"],
        },
    ),
    # The Astro web app without the docs site (so no Pages deploy) or the wasm package.
    "polyglot-astro": (
        "polyglot",
        {
            "blocks": ["python", "web"],
            "web_framework": "astro",
            "registries": [],
        },
    ),
    # Single-package Rust and web repos sit at the root, with no workspaces.
    "rust-only": (
        "polyglot",
        {
            "size": "rust",
            "blocks": ["docs", "rust", "oci"],
            "registries": ["crates", "ghcr"],
            "crates_dry_run": True,
        },
    ),
    "web-only": (
        "polyglot",
        {
            "size": "web",
            "blocks": ["docs", "web", "oci"],
            "registries": ["ghcr"],
        },
    ),
    # A Rust-primary polyglot repo with CLI/WASM/Web/Desktop (no python block):
    # Rust sits at root (.), crates/apps in workspaces.
    "polyglot-rust-wasm-web": (
        "polyglot",
        {
            "primary": "rust",
            "blocks": ["docs", "rust", "cli", "wasm", "web", "desktop"],
            "registries": ["crates", "npm"],
        },
    ),
    # Rust-primary polyglot with Python: Rust at root (.), Python in packages/python.
    "polyglot-rust-python": (
        "polyglot",
        {
            "primary": "rust",
            "blocks": ["docs", "rust", "python", "oci"],
            "registries": ["crates", "pypi"],
        },
    ),
    # A web-first repo with Rust + WASM only (no api/db/desktop):
    # the web app sits at root (.), with Rust crates under crates/; no fuzz/bench.
    "polyglot-web-wasm": (
        "polyglot",
        {
            "primary": "web",
            "blocks": ["docs", "web", "rust", "wasm"],
            "registries": ["npm"],
            "fuzzing": False,
            "benchmarks": False,
        },
    ),
    # An organization's repo with its own identity: a team maintainer, a one-word
    # author with an email, non-ASCII text, PyPI publishing and a quote in the name.
    "python-org": (
        "python",
        {
            "project_name": 'Acme "Rocket" Tools',
            "slug": "acme-rocket",
            "repo_name": "acme-rocket",
            "package_name": "acme_rocket",
            "description": "Launch tools 🚀 for Zürich",
            "owner": "acme-org",
            "maintainer": "acme-org/core",
            "author_name": "Acme",
            "author_email": "dev@acme.example",
            "registries": ["pypi"],
            "pypi_repository": "pypi",
        },
    ),
}


# Pairwise matrix cases: name, base example and answers, like a variant.
MATRIX: dict[str, tuple[str, dict[str, Any]]] = {
    case.name: (
        "polyglot" if case.factors["size"] in ("rust", "web") else case.factors["size"],
        case.answers,
    )
    for case in pairwise_cases()
}


@pytest.fixture(scope="session", params=[*EXAMPLES, *VARIANTS, *MATRIX])
def rendered(
    request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory
) -> Path:
    """A fresh render of each example, variant and pairwise matrix case."""
    destination = tmp_path_factory.mktemp("render") / request.param
    base, overrides = (VARIANTS | MATRIX).get(request.param, (request.param, {}))
    return render_example(
        base,
        destination=destination,
        skip_tasks=True,
        overrides=overrides,
        exact=request.param in MATRIX,
    )
