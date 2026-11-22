<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
-->

# Contributing to template-polyglot

First off, thank you for considering contributing to `template-polyglot`! It's people like you that make this project great.

## Code of Conduct

By participating in this project, you are expected to uphold our [Code of Conduct](CODE_OF_CONDUCT.md). Please report any unacceptable behavior to the maintainers listed in [MAINTAINERS.md](MAINTAINERS.md).

## Security Vulnerabilities

> [!IMPORTANT]
> **Please do not report security vulnerabilities through public GitHub issues.**

If you discover a security issue, please refer to our [Security Policy](SECURITY.md) for instructions on how to safely report it.

## How Can I Contribute?

There are many ways to contribute to `template-polyglot`, and not all of them involve writing code:

- **Reporting Bugs:** Help us improve by submitting detailed bug reports via our [issue tracker](https://github.com/markurtz/template-polyglot/issues/new/choose).
- **Suggesting Features:** Propose new features or enhancements that could benefit the project.
- **Improving Documentation:** Fix typos, add examples, or write new guides.
- **Writing Code:** Fix bugs, implement features, or improve performance.
- **Helping Others:** Answer questions in [GitHub Issues](https://github.com/markurtz/template-polyglot/issues) or issue comments.

For general questions and help, please see [SUPPORT.md](SUPPORT.md).

## Contributing Code

If you are contributing code, please follow these structured steps:

### 1. Development Setup

Before you start coding, please refer to our [Development Guide](DEVELOPING.md) for detailed instructions on:

- Setting up your local environment with [mise](https://mise.jdx.dev) (`mise run setup`)
- The standard verbs (`mise run format`, `lint`, `types`, `test-unit`, ...)
- Running the full local gate, `mise run check`, before you push
- Code formatting and linting standards

### 2. Finding an Issue

- Look for issues tagged with `good first issue` or `help wanted` if you are a new contributor.
- If you plan to work on a major feature, please open an issue first to talk it over with the maintainers.

### 3. Making Changes

1. **Fork the Repository:** Fork the `template-polyglot` repository to your GitHub account.
1. **Create a Branch:** Create a new branch from `main` for your work (e.g., `git checkout -b feat/my-contribution`).
1. **Write Code:** Implement your changes, adhering to the project's coding standards and the instructions in [AGENTS.md](AGENTS.md), which apply to people and agents alike.
1. **Write Tests:** Add unit or integration tests for your changes to ensure stability.
1. **Run Checks:** Run `mise run check` and make sure it passes before committing. The git hooks installed by `mise run setup` run the fast subset on every commit.

### 4. Committing Your Changes

- Write clear, concise commit messages using [Conventional Commits](https://www.conventionalcommits.org/) (e.g., `feat(core): add config loader`, `fix(docs): correct install command`).
- Pull requests are squash merged, so the **PR title** becomes the commit on `main`. It must be a Conventional Commit with a known scope: one per block (core, oci, python, api, rust, cli, node, contract, db, web, desktop, docs, notebooks, python-ext, wasm), plus `deps`, `ci`, `docs` and `release`. The title drives the next version number and the changelog entry.
- Sign off every commit (see [Developer Certificate of Origin](#developer-certificate-of-origin)).

### 5. Submitting a Pull Request

1. **Push your branch:** `git push origin feat/my-contribution`.
1. **Open a Pull Request:** Open a PR against the `main` branch of the upstream repository.
1. **Fill out the PR Template:** Provide a clear description of your changes, link to any relevant issues (e.g., `Closes #42`), disclose any use of AI, and complete the checklist.
1. **Pass CI:** `ci-ok` and `pr / title` are the required checks. `ci-ok` passes when every job of the PR pipeline passes; `pr / title` re-runs by itself when you edit the title.
1. **Review:** Address any feedback from the maintainers. Once approved and checks pass, a maintainer will merge your PR.

## Developer Certificate of Origin

Every commit must carry a `Signed-off-by:` line certifying the [Developer Certificate of Origin](https://developercertificate.org/) (DCO): that you wrote the change or have the right to submit it under the project's license. A check in the PR pipeline verifies it.

```bash
git commit -s -m "feat(core): add config loader"
```

To fix commits that are missing the sign-off, run `git rebase --signoff main` and force-push your branch.

## Use of AI Tools

AI-assisted contributions are welcome under the rules in [AI_POLICY.md](AI_POLICY.md). In short: a person is responsible for every change, AI use is disclosed in the PR template and with an `Assisted-by:` commit trailer, and agent changes pass the same checks and review as any other change.

## Licensing

By contributing to `template-polyglot`, you agree that your contributions will be licensed under its [Apache 2.0 License](LICENSE). New files carry the two-line SPDX header used throughout the repository (or an entry in [REUSE.toml](REUSE.toml) when the format cannot hold comments); `mise run lint` checks this with [reuse](https://reuse.software).
