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

# Installation

Renders need copier with the extension loader; working in a rendered repo needs mise.

## copier

```bash
uv tool install copier --with copier-template-extensions
```

!!! note "Why the extension loader"
    The template loads its own Jinja extensions from `extensions/` by file path. copier does not do that on its own, so [copier-template-extensions](https://github.com/copier-org/copier-template-extensions) is installed alongside it.

## mise

```bash
curl https://mise.run | sh
```

See the [mise docs](https://mise.jdx.dev/getting-started.html) for shell activation and other installers. Every other tool (uv, prek, rumdl, taplo, gitleaks and so on) is pinned per repo and installed by `mise run setup`.

## Trusting the template

The template runs code (extensions and post-render tasks), so copier asks for trust. Pass `--trust` on each command, or trust the template once in copier's settings file:

```yaml
trust:
  - gh:markurtz/template
```

## Verifying

```bash
copier --version
mise --version
```
