# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot-service project

"""
Run the API server.

Start it with ``template-polyglot-service-api`` or
``python -m template_polyglot_service_api``.
"""

from __future__ import annotations

import uvicorn

from template_polyglot_service_api.settings import ApiSettings

__all__ = ["main"]


def main() -> None:
    """Serve the app on API_HOST and API_PORT (default 127.0.0.1:8000)."""
    settings = ApiSettings()
    uvicorn.run(
        "template_polyglot_service_api:app",
        host=settings.host,
        port=settings.port,
        workers=settings.workers,
        proxy_headers=True,
        server_header=False,
        timeout_graceful_shutdown=30,
    )


if __name__ == "__main__":
    main()
