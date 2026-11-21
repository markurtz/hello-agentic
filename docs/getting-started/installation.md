<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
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
