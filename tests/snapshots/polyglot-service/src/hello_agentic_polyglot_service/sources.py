# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
# hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file.

"""
Read text from standard input, a local file, or an http(s) URL.

URLs are fetched with ``httpx2``, so tests mock them with
``httpx2.MockTransport`` instead of using the network.

Example:
    .. code-block:: python

        from pathlib import Path

        from hello_agentic_polyglot_service.sources import read_source

        Path("note.txt").write_text("hello", encoding="utf-8")
        assert read_source("note.txt") == "hello"
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Annotated

import httpx2

__all__ = ["DEFAULT_MAX_BYTES", "SourceError", "read_source"]

DEFAULT_MAX_BYTES: Annotated[int, "Maximum HTTP response size in bytes (1 MB)."] = (
    1_000_000
)

logger = logging.getLogger(__name__)


class SourceError(RuntimeError):
    """A source could not be read."""


def read_source(
    source: str,
    *,
    client: httpx2.Client | None = None,
    timeout: float = 10.0,
    follow_redirects: bool = False,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> str:
    """
    Return the text of ``-`` (stdin), a file path, or an http(s) URL.

    :param source: A path, ``-`` for standard input, or an ``http(s)://`` URL.
    :param client: The HTTP client to use; a short-lived one by default.
    :param timeout: Seconds to wait for a URL.
    :param follow_redirects: Follow HTTP redirects (default ``False``).
    :param max_bytes: Maximum decoded response body size in bytes.
    :returns: The source's text.
    :raises ValueError: If ``max_bytes`` is negative.
    :raises SourceError: If reading fails, text is not UTF-8, or ``max_bytes`` is
        exceeded.
    """
    if max_bytes < 0:
        raise ValueError(f"max_bytes must be zero or more, got {max_bytes}")
    if source == "-":
        return _read_stdin(max_bytes)
    if source.startswith(("http://", "https://")):
        return _read_url(
            source,
            client=client,
            timeout=timeout,
            follow_redirects=follow_redirects,
            max_bytes=max_bytes,
        )
    return _read_file(source, max_bytes)


def _read_stdin(max_bytes: int) -> str:
    """Read standard input up to ``max_bytes`` UTF-8 bytes."""
    total = 0
    parts: list[str] = []
    chunk_size = min(65_536, max_bytes + 1)
    try:
        while chunk := sys.stdin.read(chunk_size):
            total += len(chunk.encode("utf-8"))
            if total > max_bytes:
                raise SourceError(
                    f"could not read stdin: input exceeds {max_bytes} bytes"
                )
            parts.append(chunk)
    except (OSError, UnicodeDecodeError) as error:
        raise SourceError(f"could not read stdin: {error}") from error
    return "".join(parts)


def _read_file(source: str, max_bytes: int) -> str:
    """Read a local UTF-8 file up to ``max_bytes`` bytes."""
    path = Path(source)
    try:
        if path.stat().st_size > max_bytes:
            raise SourceError(
                f"could not read {source}: file exceeds {max_bytes} bytes"
            )
        chunks = bytearray()
        with path.open("rb") as stream:
            while chunk := stream.read(65_536):
                if len(chunks) + len(chunk) > max_bytes:
                    raise SourceError(
                        f"could not read {source}: file exceeds {max_bytes} bytes"
                    )
                chunks.extend(chunk)
        return bytes(chunks).decode("utf-8")
    except OSError as error:
        raise SourceError(f"could not read {source}: {error.strerror}") from error
    except UnicodeDecodeError as error:
        raise SourceError(f"could not read {source}: not UTF-8 text") from error


def _read_url(
    source: str,
    *,
    client: httpx2.Client | None,
    timeout: float,
    follow_redirects: bool,
    max_bytes: int,
) -> str:
    """Fetch an http(s) URL up to ``max_bytes`` bytes."""
    logger.info("fetching %s", source)
    try:
        if client is not None:
            with client.stream(
                "GET", source, timeout=timeout, follow_redirects=follow_redirects
            ) as response:
                return _read_response(response, source, max_bytes)
        with (
            httpx2.Client(follow_redirects=follow_redirects) as owned,
            owned.stream(
                "GET", source, timeout=timeout, follow_redirects=follow_redirects
            ) as response,
        ):
            return _read_response(response, source, max_bytes)
    except (httpx2.HTTPError, httpx2.InvalidURL) as error:
        raise SourceError(f"could not fetch {source}: {error}") from error


def _read_response(response: httpx2.Response, source: str, max_bytes: int) -> str:
    """Validate, stream up to ``max_bytes``, and decode an HTTP response."""
    chunks = bytearray()
    exceeded = False
    try:
        response.raise_for_status()
        encoding = response.charset_encoding or response.encoding or "utf-8"
        for chunk in response.iter_bytes():
            if len(chunks) + len(chunk) > max_bytes:
                exceeded = True
                break
            chunks.extend(chunk)
    except httpx2.HTTPError as error:
        raise SourceError(f"could not fetch {source}: {error}") from error
    if exceeded:
        raise SourceError(
            f"could not fetch {source}: response exceeds {max_bytes} bytes"
        )
    try:
        return bytes(chunks).decode(encoding)
    except (UnicodeDecodeError, LookupError) as error:
        raise SourceError(f"could not fetch {source}: not valid text") from error
