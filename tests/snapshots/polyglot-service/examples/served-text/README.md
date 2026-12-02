<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
-->
<!-- hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file. -->

# Read from a Running Service

Start a file server from the project's own image with Compose, then analyze the text it serves over HTTP.

| Level | Surfaces | Services | Env |
| :---- | :------- | :------- | :-- |
| intermediate | python | `files` | - |

## Run

```bash
mise run oci:build              # the image the service runs
mise run example served-text    # starts the service, runs main.py, stops it
```

Without Docker, or before the image is built, the runner skips this example with a note.

## Expected Output

```text
served: 9 words
```

## How It Works

1. `../compose.yaml`: the `files` service serves `data/` read-only on `127.0.0.1:8765`.
1. `main.py`: `read_source` fetches `poem.txt` from it and `analyze` counts it.

## Next

- [Explore statistics in a notebook](../explore-stats/)
