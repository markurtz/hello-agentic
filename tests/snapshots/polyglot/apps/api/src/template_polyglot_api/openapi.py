# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

"""Print the API's OpenAPI schema as stable JSON (``mise run api:openapi``)."""

from __future__ import annotations

import json
import sys

from template_polyglot_api import app

__all__ = ["main", "schema_json"]


def schema_json() -> str:
    """
    Render the schema the app serves.

    :returns: The schema as indented JSON, keys in FastAPI's order.
    """
    return json.dumps(app.openapi(), indent=2, ensure_ascii=False)


def main() -> None:
    """Write the schema to standard output."""
    sys.stdout.write(schema_json() + "\n")


if __name__ == "__main__":
    main()
