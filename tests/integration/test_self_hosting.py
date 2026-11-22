# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""Integration tests: the generator's shared tool configs match its own render."""

from __future__ import annotations

import pytest

from template_tools.selfhost import self_host

pytestmark = pytest.mark.integration


class TestSelfHost:
    """The generator lints itself with the configs its renders get."""

    @pytest.mark.smoke
    def test_current(self) -> None:
        """No self-hosted file or shared tool pin has drifted from the render."""
        assert self_host(check=True) == []
