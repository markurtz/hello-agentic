# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project

"""
Apply every database migration (alembic upgrade head).

The ``hello-agentic-polyglot-service-api-migrate`` entry point runs where the API image
has no shell: compose's one-shot ``migrate`` service runs it before the API starts.
It reads ``alembic.ini`` from ALEMBIC_CONFIG, or the working directory
(``apps/api`` in the repo, ``/app`` in the image), and the database from
DATABASE_URL.
"""

from __future__ import annotations

import os
from typing import Annotated

from alembic import command
from alembic.config import Config

__all__ = ["CONFIG", "main"]

CONFIG: Annotated[str, "The Alembic config file when ALEMBIC_CONFIG is unset."] = (
    "alembic.ini"
)


def main() -> None:
    """Upgrade the database at DATABASE_URL to the newest migration."""
    command.upgrade(Config(os.environ.get("ALEMBIC_CONFIG") or CONFIG), "head")


if __name__ == "__main__":
    main()
