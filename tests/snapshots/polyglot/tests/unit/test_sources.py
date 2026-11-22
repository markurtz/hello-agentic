# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
# template:demo-file: `mise run template:strip` removes this file.

"""Unit tests for reading sources (src/template_polyglot/sources.py)."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest
import respx

from template_polyglot.sources import SourceError, read_source

pytestmark = pytest.mark.unit

URL = "https://example.com/text.txt"


class TestReadSource:
    """Test suite for read_source."""

    @pytest.mark.smoke
    def test_file(self, tmp_path: Path) -> None:
        """A path is read as UTF-8 text."""
        path = tmp_path / "note.txt"
        path.write_text("héllo", encoding="utf-8")
        assert read_source(str(path)) == "héllo"

    @pytest.mark.smoke
    @respx.mock
    def test_url(self) -> None:
        """A URL is fetched over HTTP; respx stands in for the network."""
        respx.get(URL).mock(return_value=httpx.Response(200, text="remote"))
        assert read_source(URL) == "remote"

    @pytest.mark.sanity
    @respx.mock
    def test_given_client(self) -> None:
        """A caller's client is used instead of a new one."""
        route = respx.get(URL).mock(return_value=httpx.Response(200, text="x"))
        with httpx.Client() as client:
            assert read_source(URL, client=client) == "x"
        assert route.called

    @pytest.mark.regression
    @respx.mock
    def test_http_error(self) -> None:
        """An error status becomes a SourceError naming the URL."""
        respx.get(URL).mock(return_value=httpx.Response(404))
        with pytest.raises(SourceError, match=URL):
            read_source(URL)

    @pytest.mark.regression
    def test_missing_file(self, tmp_path: Path) -> None:
        """A missing file becomes a SourceError, not an OSError."""
        with pytest.raises(SourceError, match="could not read"):
            read_source(str(tmp_path / "missing.txt"))

    @pytest.mark.regression
    def test_binary_file(self, tmp_path: Path) -> None:
        """A file that is not UTF-8 becomes a SourceError, not a UnicodeDecodeError."""
        path = tmp_path / "image.bin"
        path.write_bytes(b"\xff\xfe\x00binary")
        with pytest.raises(SourceError, match="not UTF-8"):
            read_source(str(path))
