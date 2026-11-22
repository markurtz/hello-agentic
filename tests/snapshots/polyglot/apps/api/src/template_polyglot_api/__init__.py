# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

"""
HTTP API of template-polyglot.

``create_app`` builds the FastAPI application and ``app`` is the instance the
server runs (``uvicorn template_polyglot_api:app``). The schema it serves is
committed as ``apps/api/openapi.json``, which ``mise run api:lint`` keeps current.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import FastAPI
from pydantic import BaseModel, Field

from template_polyglot import __version__
from template_polyglot.stats import Stats, analyze  # template:demo

__all__ = ["API_VERSION", "Health", "app", "create_app"]

API_VERSION: Annotated[
    str,
    "The API contract's version: bump the major for a breaking change.",
] = "1.0.0"


class Health(BaseModel):
    """The service's health and the package version it runs."""

    status: Annotated[str, Field(description="Always ok while the service answers.")]
    version: Annotated[str, Field(description="The version of the package it runs.")]


# >>> template:demo
class AnalyzeRequest(BaseModel):
    """A text to analyze."""

    text: Annotated[str, Field(description="The text to analyze.")]
    top: Annotated[
        int, Field(ge=0, le=1000, description="How many top words to return.")
    ] = 10


# <<< template:demo


def create_app() -> FastAPI:
    """
    Build the API application.

    :returns: The FastAPI app with every route.
    """
    api = FastAPI(
        title="template-polyglot API",
        version=API_VERSION,
        description="HTTP API of template-polyglot.",
    )

    @api.get("/health", tags=["service"])
    def health() -> Health:
        """Report that the service is up."""
        return Health(status="ok", version=__version__)

    # >>> template:demo
    @api.post("/stats", tags=["stats"])
    def stats(request: AnalyzeRequest) -> Stats:
        """Count a text's words, characters and lines, and rank its top words."""
        return analyze(request.text, request.top)

    # <<< template:demo
    return api


app = create_app()
