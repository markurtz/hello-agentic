<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Security Policy for markurtz/template

The generator writes the workflows, hooks and release pipelines of every repo rendered from it, so a weakness here spreads to all of them. This page covers supported versions, how to report a vulnerability and what is in scope.

## Supported Versions

Security fixes land on `main` and ship in the next release. Rendered repos receive them through their weekly `copier update` pull request.

| Version | Supported |
| :-- | :-- |
| Latest release | :white_check_mark: |
| Older releases | :x: |

## Reporting a Vulnerability

> [!IMPORTANT]
> **Please do not report security vulnerabilities through public GitHub issues, discussions, or pull requests.**

1. **GitHub Security Advisories (preferred):** use "Report a vulnerability" on the [Security tab](https://github.com/markurtz/template/security/advisories/new). The report stays private until a fix ships.
1. **Private channel:** if you cannot use advisories, contact the maintainer through a contact on their [GitHub profile](https://github.com/markurtz) and ask for a private channel. Do not open an issue.

### What to Include

- The kind of issue (for example token exposure, script injection in a workflow, an unsafe trigger, path traversal in a task).
- Whether it affects the generator itself, rendered repos, or both, and which size and blocks.
- Steps to reproduce, ideally the copier answers and the command or workflow event.
- A proof of concept, if you have one.

## Triage and Resolution

1. **Acknowledgment:** a reply within a few business days.
1. **Triage:** we confirm the issue and its severity, and may ask for details.
1. **Fix:** the patch is developed in a private fork of the advisory, with a test that fails without it.
1. **Disclosure:** the advisory is published with the release, with credit if you want it. Rendered repos get the fix through `copier update`.

## How the Generator Stays Secure

- **Rendered workflows:** `permissions: {}` at the top of every workflow, actions pinned to full commit SHAs, `pull_request` (never `pull_request_target`) for untrusted code, and `workflow_run` jobs that run only default-branch code and read PR facts from the API. Every render is checked with [actionlint](https://github.com/rhysd/actionlint) and [zizmor](https://docs.zizmor.sh/) by the end-to-end tests, which run each render's own `lint` and `security` verbs.
- **Generator workflows:** the same rules, checked by `mise run lint` and `mise run security`.
- **Secrets:** rendered repos scan with [gitleaks](https://github.com/gitleaks/gitleaks) as a git hook, on every pull request and nightly over the full history. The end-to-end tests prove the hook blocks a commit that contains a token.
- **Dependencies:** pinned in `uv.lock` and `.config/mise/conf.d/`, and bumped by reviewable pull requests.

## Scope

**In scope:** the generator's code, its templates and the files it renders with their default answers.

**Out of scope:** theoretical issues without a reproduction, vulnerabilities in third-party tools that are not reachable through a render (report those upstream), and issues that need an attacker to already control the machine, the repository or a maintainer account.

> [!NOTE]
> There is no bug bounty program.
