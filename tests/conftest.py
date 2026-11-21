# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""
Shared fixtures for the generator's test suite.

Registry availability checks are disabled for every test so the suite never
touches the network; tests that exercise the check patch it explicitly.
"""

from __future__ import annotations

import os

os.environ.setdefault("TEMPLATE_OFFLINE", "1")
