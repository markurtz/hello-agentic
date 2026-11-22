# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

"""Unit tests for settings (src/template_polyglot/settings.py)."""

from __future__ import annotations

import os

import pytest

from template_polyglot.settings import ENV_PREFIX, LogLevel, Settings

pytestmark = pytest.mark.unit


class TestSettings:
    """Test suite for Settings."""

    @pytest.mark.smoke
    def test_defaults(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """With no environment, every field has its default."""
        for key in [key for key in os.environ if key.startswith(ENV_PREFIX)]:
            monkeypatch.delenv(key)
        settings = Settings(_env_file=None)
        assert settings.log_level is LogLevel.WARNING
        assert settings.opentelemetry is False

    @pytest.mark.sanity
    def test_environment(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Fields read their prefixed environment variables."""
        monkeypatch.setenv(f"{ENV_PREFIX}LOG_LEVEL", "debug")
        assert Settings(_env_file=None).log_level is LogLevel.DEBUG

    @pytest.mark.regression
    def test_level_any_case(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Log levels match in any case, as people often write them in capitals."""
        monkeypatch.setenv(f"{ENV_PREFIX}LOG_LEVEL", "DEBUG")
        assert Settings(_env_file=None).log_level is LogLevel.DEBUG

    @pytest.mark.regression
    def test_bad_value_is_refused(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """An unknown log level fails validation instead of being ignored."""
        monkeypatch.setenv(f"{ENV_PREFIX}LOG_LEVEL", "loud")
        with pytest.raises(ValueError, match="log_level"):
            Settings(_env_file=None)
