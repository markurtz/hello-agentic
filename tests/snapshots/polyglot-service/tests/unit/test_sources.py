# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
# hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file.

"""Unit tests for reading sources (src/hello_agentic_polyglot_service/sources.py)."""

from __future__ import annotations

import io
from pathlib import Path

import httpx2
import pytest

from hello_agentic_polyglot_service import sources
from hello_agentic_polyglot_service.sources import SourceError, read_source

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

    @pytest.mark.regression
    def test_network_error(self) -> None:
        """A connection error becomes a SourceError naming the URL."""

        def handler(request: httpx2.Request) -> httpx2.Response:
            raise httpx2.ConnectError("connection refused", request=request)

        with (
            httpx2.Client(transport=httpx2.MockTransport(handler)) as client,
            pytest.raises(SourceError, match=URL),
        ):
            read_source(URL, client=client)

    @pytest.mark.regression
    def test_timeout_error(self) -> None:
        """A read timeout becomes a SourceError naming the URL."""

        def handler(request: httpx2.Request) -> httpx2.Response:
            raise httpx2.ReadTimeout("timed out", request=request)

        with (
            httpx2.Client(transport=httpx2.MockTransport(handler)) as client,
            pytest.raises(SourceError, match=URL),
        ):
            read_source(URL, client=client)

    @pytest.mark.regression
    def test_invalid_url(self) -> None:
        """A malformed URL becomes a SourceError rather than leaking InvalidURL."""
        with pytest.raises(SourceError, match="could not fetch"):
            read_source("https://[::1")

    @pytest.mark.regression
    def test_invalid_charset(self) -> None:
        """An unknown HTTP charset becomes a SourceError, not a LookupError."""
        transport = httpx2.MockTransport(
            lambda _request: httpx2.Response(
                200,
                content=b"hello",
                headers={"content-type": "text/plain; charset=invalid-charset"},
            )
        )
        with (
            httpx2.Client(transport=transport) as client,
            pytest.raises(SourceError, match="not valid text"),
        ):
            read_source(URL, client=client)

    @pytest.mark.regression
    def test_stdin_max_bytes_exceeded(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Standard input larger than max_bytes fails with SourceError."""
        monkeypatch.setattr("sys.stdin", io.StringIO("0123456789"))
        with pytest.raises(SourceError, match="exceeds 4 bytes"):
            read_source("-", max_bytes=4)

    @pytest.mark.regression
    def test_file_max_bytes_exceeded(self, tmp_path: Path) -> None:
        """A file larger than max_bytes fails with SourceError."""
        path = tmp_path / "large.txt"
        path.write_text("0123456789", encoding="utf-8")
        with pytest.raises(SourceError, match="exceeds 4 bytes"):
            read_source(str(path), max_bytes=4)

    @pytest.mark.regression
    def test_negative_max_bytes(self) -> None:
        """A negative max_bytes fails early with ValueError."""
        with pytest.raises(ValueError, match="max_bytes"):
            read_source("-", max_bytes=-1)
