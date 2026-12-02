# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project

"""
Run the API server.

Start it with ``hello-agentic-polyglot-service-api`` or
``python -m hello_agentic_polyglot_service_api``.
"""

from __future__ import annotations

import uvicorn

from hello_agentic_polyglot_service_api.settings import ApiSettings

__all__ = ["main"]


def main() -> None:
    """Serve the app on API_HOST and API_PORT (default 127.0.0.1:8000)."""
    settings = ApiSettings()
    uvicorn.run(
        "hello_agentic_polyglot_service_api:app",
        host=settings.host,
        port=settings.port,
        workers=settings.workers,
        proxy_headers=True,
        server_header=False,
        timeout_graceful_shutdown=30,
    )


if __name__ == "__main__":
    main()
