<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Testing Guide

This directory holds the generator's test suite. Tests run with `pytest` through the mise verbs; uv manages the environment.

## Test Tiers

Each tier has its own folder and marker (A4.10).

| Tier | Location | Marker | What it covers |
| :-- | :-- | :-- | :-- |
| **Unit** | `tests/unit/` | `unit` | Extensions and tooling in isolation. No copier renders, no network |
| **Integration** | `tests/integration/` | `integration` | Renders every example, variant and pairwise matrix case with copier and checks the rendered tree: parsing, block wiring, snapshots and `copier update` |
| **End-to-End** | `tests/e2e/` | `e2e` | The installed `template-tools` command; CI installs the built wheel first (`PYTHON_WHEEL`) |
| **Renders** | `tests/renders/` | `renders` | Renders every example and runs the render's own verbs: `setup`, `check`, builds, hooks and `copier update` (needs network for tool downloads) |
| **Matrix** | `tests/matrix/` | `matrix` | Renders each matrix case (`MATRIX=pairwise`, `full` or `none`) and runs its own `mise run setup` and `mise run check` |

## Pytest Markers

Every test also carries one intent marker, matching the other repos of the standard.

| Marker | Purpose | Example use |
| :-- | :-- | :-- |
| `@pytest.mark.smoke` | Quick checks of basic functionality | A filter returns the expected value for typical input |
| `@pytest.mark.sanity` | Detailed checks that major functions work correctly | Validators reject each kind of bad input |
| `@pytest.mark.regression` | Guards against known bugs returning | Stale files from an earlier render never survive |

> [!NOTE]
> Markers are strict: an unregistered marker fails the run. Register new ones in `pyproject.toml`.

## Running Tests

```bash
# Unit tests (part of mise run check)
mise run test-unit

# Integration tests: render every example and check the trees
mise run test-int

# End-to-end tests: the installed template-tools command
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

Coverage covers `extensions/` and `src/template_tools/` with branch coverage, and fails under 80%.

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
