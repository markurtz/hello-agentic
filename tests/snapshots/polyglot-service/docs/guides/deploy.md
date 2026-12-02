---
title: "Deploy"
description: "Run the hello-agentic-polyglot-service API in production from its container image."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
-->

# Deploy

The API ships as a container image built from [`apps/api/Dockerfile`](https://github.com/markurtz/hello-agentic-polyglot-service/blob/main/apps/api/Dockerfile) and published to GitHub Container Registry with every release.

## Run It With Compose

[`compose.deploy.yaml`](https://github.com/markurtz/hello-agentic-polyglot-service/blob/main/compose.deploy.yaml) layers production restart and pull policies on top of [`compose.yaml`](https://github.com/markurtz/hello-agentic-polyglot-service/blob/main/compose.yaml). Pin `IMAGE_TAG` to a release version (or `@sha256:` digest) because `compose.yaml` defaults `IMAGE_TAG` to the mutable `:dev` tag:

```bash
IMAGE_TAG=X.Y.Z docker compose -f compose.yaml -f compose.deploy.yaml up -d
```

## Configure It

The service reads its settings from environment variables; the [configuration reference](../reference/configuration.md) lists every key. Set `POSTGRES_PASSWORD` in your environment before deploying so Postgres and the API fail closed rather than falling back to a local password. Set secrets through your platform's secret store, never in the compose file.

## Check It

The service answers shallow liveness checks at `/health`, database readiness checks at `/ready`, and interactive API docs at `/docs` (set `API_DOCS_ENABLED=false` to disable `/docs`, `/redoc`, and `/openapi.json` in production). The [HTTP API reference](../reference/api.md) lists every endpoint.
