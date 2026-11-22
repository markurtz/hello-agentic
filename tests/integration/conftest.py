# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""
Fixtures for integration tests: one fresh render per example.

Renders run once per session from the working tree, with copier's post-render
tasks skipped, so these tests need copier but no other tools. Besides the
examples and variants, every pairwise matrix case renders here too, so each
structural test runs over every legal pair of answers.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from template_tools.matrix import pairwise_cases
from template_tools.render import EXAMPLES_DIR, render_example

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
    # Every agent intake channel and review on every PR: all seven agent jobs.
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
    # A Rust-first repo: the core crate is the root package, the CLI crate takes
    # <slug>-cli, and the web app and desktop shell sit under apps/.
    "polyglot-rust": (
        "polyglot",
        {
            "primary": "rust",
            "blocks": ["docs", "rust", "cli", "wasm", "web", "desktop"],
            "registries": ["crates", "npm"],
        },
    ),
    # A web-first repo: the web app is the root package (and the pnpm workspace
    # root), with the Rust crates under crates/; no fuzzing or benchmarks.
    "polyglot-web": (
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
    case.name: (case.factors["size"], case.answers) for case in pairwise_cases()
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
