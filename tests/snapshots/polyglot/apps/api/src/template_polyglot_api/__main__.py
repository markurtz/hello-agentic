# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

"""
Run the API server.

Start it with ``template-polyglot-api`` or ``python -m template_polyglot_api``.
"""

from __future__ import annotations

import os

import uvicorn

__all__ = ["main"]


def main() -> None:
    """Serve the app on API_HOST and API_PORT (default 127.0.0.1:8000)."""
    uvicorn.run(
        "template_polyglot_api:app",
        host=os.environ.get("API_HOST", "127.0.0.1"),
        port=int(os.environ.get("API_PORT", "8000")),
        proxy_headers=True,
    )


if __name__ == "__main__":
    main()
