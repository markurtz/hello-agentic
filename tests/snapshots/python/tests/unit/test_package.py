# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-python project

"""Unit tests for the package root (src/template_python/__init__.py)."""

from __future__ import annotations

import logging

import pytest

import template_python

pytestmark = pytest.mark.unit


class TestPackage:
    """Test suite for the package root."""

    @pytest.mark.smoke
    def test_version(self) -> None:
        """The version is a non-empty string stamped at build time."""
        assert len(template_python.__version__) > 0

    @pytest.mark.sanity
    def test_library_logging_is_silent(self) -> None:
        """Importing the package attaches only a NullHandler."""
        handlers = logging.getLogger("template_python").handlers
        assert any(isinstance(handler, logging.NullHandler) for handler in handlers)
