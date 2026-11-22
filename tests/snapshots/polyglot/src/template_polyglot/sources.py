# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
# template:demo-file: `mise run template:strip` removes this file.

"""
Read text from a local file or an http(s) URL.

URLs are fetched with httpx, so tests mock them with respx instead of using
the network.

Example:
    .. code-block:: python

        from pathlib import Path

        from template_polyglot.sources import read_source

        Path("note.txt").write_text("hello", encoding="utf-8")
        assert read_source("note.txt") == "hello"
"""

from __future__ import annotations

import logging
from pathlib import Path

import httpx

__all__ = ["SourceError", "read_source"]

logger = logging.getLogger(__name__)


class SourceError(RuntimeError):
    """A source could not be read."""


def read_source(
    source: str, *, client: httpx.Client | None = None, timeout: float = 10.0
) -> str:
    """
    Return the text of a file path or an http(s) URL.

    :param source: A path, or a URL starting with ``http://`` or ``https://``.
    :param client: The HTTP client to use; a short-lived one by default.
    :param timeout: Seconds to wait for a URL.
    :returns: The source's text.
    :raises SourceError: If the file is missing or not UTF-8, or the request fails.
    """
    if source.startswith(("http://", "https://")):
        logger.info("fetching %s", source)
        try:
            if client is not None:
                response = client.get(source, timeout=timeout)
            else:
                with httpx.Client(follow_redirects=True) as owned:
                    response = owned.get(source, timeout=timeout)
            response.raise_for_status()
        except httpx.HTTPError as error:
            raise SourceError(f"could not fetch {source}: {error}") from error
        return response.text
    path = Path(source)
    try:
        return path.read_text(encoding="utf-8")
    except OSError as error:
        raise SourceError(f"could not read {source}: {error.strerror}") from error
    except UnicodeDecodeError as error:
        raise SourceError(f"could not read {source}: not UTF-8 text") from error
