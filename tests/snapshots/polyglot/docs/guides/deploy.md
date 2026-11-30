---
title: "Deploy"
description: "Run the template-polyglot API in production from its container image."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
-->

# Deploy

The API ships as a container image built from [`apps/api/Dockerfile`](https://github.com/markurtz/template-polyglot/blob/main/apps/api/Dockerfile) and published to GitHub Container Registry with every release.

## Run It With Compose

[`compose.deploy.yaml`](https://github.com/markurtz/template-polyglot/blob/main/compose.deploy.yaml) runs the released image with production settings:

```bash
docker compose -f compose.deploy.yaml up -d
```

## Configure It

The service reads its settings from environment variables; the [configuration reference](../reference/configuration.md) lists every key. Set secrets through your platform's secret store, never in the compose file.

## Check It

The service answers health checks at `/health`, and serves its interactive API docs at `/docs`. The [HTTP API reference](../reference/api.md) lists every endpoint.
