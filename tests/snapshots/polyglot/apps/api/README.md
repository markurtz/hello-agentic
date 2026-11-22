<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
-->

# template-polyglot API

The HTTP API of template-polyglot: a FastAPI app over the `template_polyglot` package, shipped as the `ghcr.io/markurtz/template-polyglot-api` image.

| Task | What it does |
| :-- | :-- |
| `mise run api:serve` | Serve with reload on <http://127.0.0.1:8000> (interactive docs at `/docs`) |
| `mise run api:test-unit` | Test the routes in process |
| `mise run api:openapi` | Write `openapi.json` after a route or model changes |
| `mise run api:build` | Build the wheel and the image |
| `mise run api:test-e2e` | Start the image and check `/health` and the schema it serves |

`openapi.json` is committed, and `mise run check` fails when it no longer matches the app. `API_VERSION` in `src/template_polyglot_api/__init__.py` is the contract's version: bump its major for a breaking change.
