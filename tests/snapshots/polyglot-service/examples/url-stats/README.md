<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
-->
<!-- hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file. -->

# Statistics of a Web Page

Fetch a page over HTTPS and count its words. It needs the network, so the end-to-end tier skips it and the weekly run checks it.

| Level | Surfaces | Services | Env |
| :---- | :------- | :------- | :-- |
| beginner | python | - | - (network) |

## Run

```bash
mise run example url-stats
```

## Expected Output

```text
RFC 2119: ... words, "must" among the top 10
```

## How It Works

1. `main.py`: `read_source` fetches the page with `httpx2`; `analyze` counts it.

## Next

- [Read from a running service](../served-text/)
