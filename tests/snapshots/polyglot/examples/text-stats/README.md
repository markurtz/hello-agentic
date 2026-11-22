<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
-->
<!-- template:demo-file: `mise run template:strip` removes this file. -->

# Text statistics

Counts the words, characters and lines of a file and lists its most common words,
using the package's public API. The end-to-end tier runs this script, so it stays working.

```bash
uv run python examples/text-stats/report.py README.md --top 5
```

The CLI does the same thing:

```bash
uv run template-polyglot stats README.md --top 5
```
