# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

"""Fixtures shared by every test tier."""

from __future__ import annotations

import os

import pytest
from hypothesis import settings
from typer.testing import CliRunner

# Hypothesis profiles: "dev" keeps local runs fast, "ci" searches harder.
# Choose one with HYPOTHESIS_PROFILE (CI sets it to ci).
settings.register_profile("dev", max_examples=50)
settings.register_profile("ci", max_examples=300, deadline=None, print_blob=True)
settings.load_profile(os.environ.get("HYPOTHESIS_PROFILE", "dev"))


@pytest.fixture
def cli_runner() -> CliRunner:
    """A typer test runner for invoking the CLI in-process."""
    return CliRunner()
