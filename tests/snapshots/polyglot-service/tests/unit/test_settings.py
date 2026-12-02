# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project

"""Unit tests for settings (src/hello_agentic_polyglot_service/settings.py)."""

from __future__ import annotations

import os
import re
from pathlib import Path

import pytest
from pydantic import ValidationError

from hello_agentic_polyglot_service.settings import ENV_PREFIX, LogLevel, Settings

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

    @pytest.mark.regression
    def test_frozen(self) -> None:
        """Settings instances are immutable after construction."""
        settings = Settings(_env_file=None)
        field_name = "log_level"
        with pytest.raises(ValidationError):
            setattr(settings, field_name, LogLevel.DEBUG)

    @pytest.mark.sanity
    def test_env_example_documents_all_fields(self) -> None:
        """Every Settings field has a matching entry in the repository .env.example."""
        root = next(
            (
                parent
                for parent in Path(__file__).resolve().parents
                if (parent / ".env.example").is_file()
            ),
            None,
        )
        if root is None:
            pytest.skip(".env.example is not present outside a repository checkout")
        documented = set(
            re.findall(
                r"^#?\s*([A-Z][A-Z0-9_]*)=",
                (root / ".env.example").read_text(encoding="utf-8"),
                re.MULTILINE,
            )
        )
        expected = {f"{ENV_PREFIX}{name.upper()}" for name in Settings.model_fields}
        missing = sorted(expected - documented)
        assert not missing, f".env.example is missing settings keys: {missing}"
