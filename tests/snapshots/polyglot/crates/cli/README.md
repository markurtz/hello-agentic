<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
-->

# template-polyglot

The command line of [template-polyglot](https://github.com/markurtz/template-polyglot), a thin layer over the [core crate](../core/README.md).

```bash
cargo install template-polyglot
template-polyglot stats README.md --top 5
echo "the cat and the hat" | template-polyglot stats - --json
```

Each GitHub release also carries archives for Linux, macOS and Windows, plus shell and PowerShell installers.

```bash
mise run cli:test-e2e   # run the release binary on a sample text
mise run cli:build      # this platform's release archive, into target/distrib/
```
