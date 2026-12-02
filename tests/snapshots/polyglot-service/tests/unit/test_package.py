# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot-service project

"""Unit tests for the package root (src/template_polyglot_service/__init__.py)."""

from __future__ import annotations

import logging

import pytest

import template_polyglot_service

pytestmark = pytest.mark.unit


class TestPackage:
    """Test suite for the package root."""

    @pytest.mark.smoke
    def test_version(self) -> None:
        """The version is a non-empty string stamped at build time."""
        assert len(template_polyglot_service.__version__) > 0

    @pytest.mark.sanity
    def test_library_logging_is_silent(self) -> None:
        """Importing the package attaches only a NullHandler."""
        handlers = logging.getLogger("template_polyglot_service").handlers
        assert [type(handler) for handler in handlers] == [logging.NullHandler]
