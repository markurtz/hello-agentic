# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
# template:demo-file: `mise run template:strip` removes this file.

"""Unit tests for reading sources (src/template_polyglot/sources.py)."""

from __future__ import annotations

import io
from pathlib import Path

import httpx2
import pytest

from template_polyglot import sources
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
    def test_stdin(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """'-' reads UTF-8 text from standard input."""
        monkeypatch.setattr("sys.stdin", io.StringIO("from stdin"))
        assert read_source("-") == "from stdin"

    @pytest.mark.smoke
    def test_url(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A URL is fetched over HTTP; MockTransport stands in for the network."""
        real_client = httpx2.Client
        transport = httpx2.MockTransport(
            lambda _request: httpx2.Response(200, text="remote")
        )
        monkeypatch.setattr(
            sources.httpx2,
            "Client",
            lambda **kwargs: real_client(transport=transport, **kwargs),
        )
        assert read_source(URL) == "remote"

    @pytest.mark.sanity
    def test_given_client(self) -> None:
        """A caller's client is used instead of opening a new one."""
        seen: list[str] = []

        def handler(request: httpx2.Request) -> httpx2.Response:
            seen.append(str(request.url))
            return httpx2.Response(200, text="x")

        with httpx2.Client(transport=httpx2.MockTransport(handler)) as client:
            assert read_source(URL, client=client) == "x"
        assert seen == [URL]

    @pytest.mark.regression
    def test_http_error(self) -> None:
        """An error status becomes a SourceError naming the URL."""
        transport = httpx2.MockTransport(lambda _request: httpx2.Response(404))
        with (
            httpx2.Client(transport=transport) as client,
            pytest.raises(SourceError, match=URL),
        ):
            read_source(URL, client=client)

    @pytest.mark.regression
    def test_redirect_blocked_by_default(self) -> None:
        """Redirects fail by default unless follow_redirects=True is passed."""

        def handler(request: httpx2.Request) -> httpx2.Response:
            if str(request.url) == URL:
                return httpx2.Response(
                    302, headers={"location": "https://example.com/final.txt"}
                )
            return httpx2.Response(200, text="redirected")

        with (
            httpx2.Client(transport=httpx2.MockTransport(handler)) as client,
            pytest.raises(SourceError, match="302"),
        ):
            read_source(URL, client=client)

    @pytest.mark.sanity
    def test_redirect_opt_in(self) -> None:
        """Passing follow_redirects=True follows redirects explicitly."""

        def handler(request: httpx2.Request) -> httpx2.Response:
            if str(request.url) == URL:
                return httpx2.Response(
                    302, headers={"location": "https://example.com/final.txt"}
                )
            return httpx2.Response(200, text="redirected")

        with httpx2.Client(transport=httpx2.MockTransport(handler)) as client:
            result = read_source(URL, client=client, follow_redirects=True)
        assert result == "redirected"

    @pytest.mark.regression
    def test_max_bytes_exceeded(self) -> None:
        """Responses larger than max_bytes stop streaming with SourceError."""
        transport = httpx2.MockTransport(
            lambda _request: httpx2.Response(200, text="0123456789abcdef")
        )
        with (
            httpx2.Client(transport=transport) as client,
            pytest.raises(SourceError, match="exceeds 8 bytes"),
        ):
            read_source(URL, client=client, max_bytes=8)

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
