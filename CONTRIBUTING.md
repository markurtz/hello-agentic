<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Contributing to markurtz/template

Thank you for considering a contribution. A change here lands in every repo rendered from the generator, so the bar is the one those repos hold themselves to: the same verbs, the same checks and the same review.

## Code of Conduct

By participating, you agree to uphold the [Code of Conduct](CODE_OF_CONDUCT.md).

## Security Vulnerabilities

> [!IMPORTANT]
> **Please do not report security vulnerabilities through public GitHub issues.**

Follow the [Security Policy](SECURITY.md) instead.

## How Can I Contribute?

- **Reporting bugs:** a render that fails, a question that misbehaves, a rendered file that is wrong, or a `copier update` that conflicts. See [SUPPORT.md](SUPPORT.md) for what to include.
- **Proposing blocks or features:** open an issue first, naming the size the change belongs to (general, python or polyglot) and the block that would own it.
- **Improving documentation:** the site under `docs/` and the rendered community files under `template/`.
- **Writing code:** extensions, templates, the `template-tools` CLI and tests.

## Contributing Code

### 1. Development Setup

Read the [Development Guide](DEVELOPING.md) for the tools, the verbs and how renders are tested. In short:

```bash
mise trust && mise run setup
mise run check      # before every commit
mise run test-int   # after any change under template/, blocks/, includes/ or extensions/
```

### 2. Making Changes

1. **Fork and branch:** branch from `main` (for example `git checkout -b feat/web-block`).
1. **Follow the standards:** the code, docs and test rules in [AGENTS.md](AGENTS.md) apply to people and agents alike.
1. **Keep renders honest:** a change to rendered output shows up as a diff under `tests/snapshots/`. Run `mise run snapshots` and commit the refreshed files with your change, so reviewers see exactly what every rendered repo will receive.
1. **Write tests:** unit tests for extensions and tooling, integration tests for rendered trees, and end-to-end tests when a rendered verb changes behavior.
1. **Record the change:** add a line under `## [Unreleased]` in [CHANGELOG.md](CHANGELOG.md). Changes that rendered repos must act on, such as a moved file, also need a copier migration.

### 3. Committing

- Use [Conventional Commits](https://www.conventionalcommits.org/) with a scope naming the area: a block (`core`, `docs`), or `generator`, `extensions`, `tests`, `deps`, `ci` and `release`. For example `fix(core): quote empty arrays for bash 3.2`.
- Pull requests are squash merged, so the PR title becomes the commit on `main`.
- Sign off every commit (see [Developer Certificate of Origin](#developer-certificate-of-origin)).

### 4. Submitting a Pull Request

1. Open the PR against `main`, link the issue it closes, and say whether AI tools helped.
1. The `ci-ok` check must pass. It covers the local gate, security lint, the docs build and the integration tier; `main` and the nightly run add the end-to-end tier on Linux and macOS.
1. Address review feedback; the maintainer merges once checks pass.

## Developer Certificate of Origin

Every commit carries a `Signed-off-by:` line certifying the [Developer Certificate of Origin](https://developercertificate.org/): that you wrote the change or have the right to submit it under the project's license.

```bash
git commit -s -m "feat(docs): add a versioned docs option"
```

To add a missing sign-off, run `git rebase --signoff main` and force-push your branch.

## Use of AI Tools

AI-assisted contributions are welcome. A person is responsible for every change, AI use is disclosed in the PR and with an `Assisted-by:` commit trailer, and agent changes pass the same checks and review as any other. The rendered repos carry the full policy in their `AI_POLICY.md`.

## Licensing

Contributions are licensed under the [Apache 2.0 License](LICENSE). New files carry the two-line SPDX header used throughout the repository (or an entry in [REUSE.toml](REUSE.toml) when the format cannot hold comments); `mise run lint` checks this with [reuse](https://reuse.software).
