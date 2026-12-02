<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Testing Guide

This directory holds the generator's test suite. Tests run with `pytest` through the mise verbs; uv manages the environment.

## Test Tiers

Each tier has its own folder and marker (A4.10).

| Tier | Location | Marker | What it covers |
| :-- | :-- | :-- | :-- |
| **Unit** | `tests/unit/` | `unit` | Extensions and tooling in isolation. No copier renders, no network |
| **Integration** | `tests/integration/` | `integration` | Renders every example, variant and pairwise matrix case with copier and checks the rendered tree: parsing, block wiring, snapshots and `copier update` |
| **End-to-End** | `tests/e2e/` | `e2e` | The installed `hello-agentic` command; CI installs the built wheel first (`PYTHON_WHEEL`) |
| **Renders** | `tests/renders/` | `renders` | Renders every example and runs the render's own verbs: `setup`, `check`, builds, hooks and `copier update` (needs network for tool downloads) |
| **Matrix** | `tests/matrix/` | `matrix` | Renders each matrix case (`MATRIX=pairwise`, `full` or `none`) and runs its own `mise run setup` and `mise run check` |

## Pytest Markers and Cadence

Every test carries one intent marker, matching the generated repos, and may optionally add one cadence override marker (`on_pr`, `on_main`, `on_nightly`, `on_weekly`).

| Marker | Purpose | Runs automatically |
| :-- | :-- | :-- |
| `@pytest.mark.smoke` | Critical-path checks on essential flows | Every PR (`unit`, `int`, `e2e`) and up |
| `@pytest.mark.sanity` | Core behavior and expected edge cases (default when untagged) | `unit`/`int` on PR and up; `e2e` on `main` and up |
| `@pytest.mark.regression` | Deep checks, matrix permutations, and bug-fix guards | `main` and up (`unit`/`int`); `nightly` (`e2e`) |
| `@pytest.mark.on_pr` | Promote an expensive or targeted check onto every PR | `pr`, `main`, `nightly`, `weekly` |
| `@pytest.mark.on_main` | Defer a check until `main` (never `pr`) | `main`, `nightly`, `weekly` |
| `@pytest.mark.on_nightly` | Defer a check until `nightly` or `weekly` | `nightly`, `weekly` |
| `@pytest.mark.on_weekly` | Run only in the weekly schedule (`TEST_CADENCE=weekly`) | `weekly` only |

> [!NOTE]
> Markers are strict: an unregistered marker fails the run. Register new ones under `[tool.pytest]` in [pyproject.toml](../pyproject.toml).

## Running Tests

```bash
# Unit tests (part of mise run check)
mise run test-unit

# Filter by CI cadence locally
TEST_CADENCE=pr mise run python:test-unit
TEST_CADENCE=weekly mise run python:test-unit

# Integration tests: render every example and check the trees
mise run test-int

# End-to-end tests: the installed hello-agentic command
mise run test-e2e

# Render tests: each render's own verbs, one flavour at a time (they fill a small disk)
mise run test-renders -k "python and not lifecycle"
mise run test-renders -k lifecycle

# Matrix tests: setup and check in every pairwise render, or every block combination
mise run test-matrix
MATRIX=full mise run test-matrix

# One file, or one marker
uv run pytest tests/unit/test_blocks.py
uv run pytest -m smoke
```

## Coverage

```bash
mise run cov
```

Coverage covers `extensions/` and `src/hello_agentic/` with branch coverage, and fails under 80%.

## Adding Tests

Put each test in the folder for its tier, group tests for one function or class in a `Test<Name>` class, give every test a one-line docstring, and add one intent marker. The module sets the tier marker with `pytestmark`.

<!-- skip: next -->
```python
"""Unit tests for the example module (extensions/example.py)."""

import pytest

from extensions import example

pytestmark = pytest.mark.unit


class TestShout:
    """Test suite for shout."""

    @pytest.mark.smoke
    def test_uppercases(self) -> None:
        """Text is upper-cased."""
        assert example.shout("hi") == "HI"
```
