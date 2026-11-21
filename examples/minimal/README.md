<!--
Copyright 2026 markurtz

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
-->

# Minimal Example

The core block on its own, with no docs site. It is not published; it exists so the test suite catches any core file that quietly depends on another block.

## Execution Blueprint

```bash
mise run render minimal
cd .renders/minimal && mise run setup && mise run check
```

## Expected Results

The render has no `docs/` folder and no `zensical.toml`, and `mise run check` passes.
