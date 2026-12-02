# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project

"""Print the API's OpenAPI schema as stable JSON (``mise run api:openapi``)."""

from __future__ import annotations

import json
import sys
from typing import Any

from hello_agentic_polyglot_service_api import app

__all__ = ["main", "schema_json"]


def _json_layout(value: Any, indent: int = 0, lead: int = 0, width: int = 100) -> str:
    """Format JSON using the same layout rules as oxfmt (printWidth: 100)."""
    pad = " " * (indent + 2)
    if isinstance(value, dict):
        if not value:
            return "{}"
        items = []
        for key, item in value.items():
            head = f"{pad}{json.dumps(str(key), ensure_ascii=False)}: "
            items.append(head + _json_layout(item, indent + 2, len(head), width))
        return "{\n" + ",\n".join(items) + "\n" + " " * indent + "}"
    if isinstance(value, (list, tuple)):
        if not value:
            return "[]"
        if not any(isinstance(item, (dict, list, tuple)) for item in value):
            flat = (
                "["
                + ", ".join(json.dumps(item, ensure_ascii=False) for item in value)
                + "]"
            )
            if lead + len(flat) + 1 <= width:
                return flat
        items = [_json_layout(item, indent + 2, len(pad), width) for item in value]
        return (
            "[\n" + ",\n".join(pad + item for item in items) + "\n" + " " * indent + "]"
        )
    return json.dumps(value, ensure_ascii=False)


def schema_json() -> str:
    """
    Render the schema the app serves.

    :returns: The schema as indented JSON, keys in FastAPI's order, matching oxfmt.
    """
    return _json_layout(app.openapi(), 0, 0, 100)


def main() -> None:
    """Write the schema to standard output."""
    sys.stdout.write(schema_json() + "\n")


if __name__ == "__main__":
    main()
