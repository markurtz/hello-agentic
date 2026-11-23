---
title: "OSPS Baseline"
description: "How template-polyglot meets the OpenSSF OSPS Baseline, Levels 1 and 2, control by control."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
-->

# OSPS Baseline

template-polyglot aims for [OSPS Baseline](https://baseline.openssf.org/) Level 2. Each control below names the file or setting that meets it; [`.github/security-insights.yml`](https://github.com/markurtz/template-polyglot/blob/main/.github/security-insights.yml) publishes the same facts in machine-readable form. Settings in `.github/settings.toml` take effect when a maintainer runs `mise run repo:apply`.

## Access Control

| Control | What meets it |
| :------ | :------------ |
| OSPS-AC-01.01 MFA for sensitive actions | Every maintainer account uses two-factor authentication (an account setting; checked at the yearly policy review) |
| OSPS-AC-02.01 Least privilege for new collaborators | Collaborators start with the lowest role; elevated access is listed in [MAINTAINERS.md](https://github.com/markurtz/template-polyglot/blob/main/MAINTAINERS.md) |
| OSPS-AC-03.01 No direct commits to `main` | The `main` ruleset in `.github/settings.toml` requires a pull request and the `ci-ok` check |
| OSPS-AC-03.02 `main` cannot be deleted | The `main` ruleset blocks deletion and force pushes |
| OSPS-AC-04.01 CI tasks default to least privilege | Every workflow starts from `permissions: {}`, and the repository's default token is read-only |

## Build and Release

| Control | What meets it |
| :------ | :------------ |
| OSPS-BR-01.01 Untrusted metadata is sanitized | Workflows pass event data through environment variables, never into scripts; zizmor checks every workflow |
| OSPS-BR-01.03 Untrusted code never reaches credentials | Fork pull request jobs get no secrets; same-repo pull requests reach only the read-only `dhi` image pull credential; publishing and bot secrets live in environments that only `main`, tags or an owner's approval reach |
| OSPS-BR-02.01 Unique version per release | Releases are `vX.Y.Z` tags, which the `release-tags` ruleset protects |
| OSPS-BR-03.01 Official channels use encryption | Every project URL is HTTPS (GitHub, GitHub Pages and the package registries) |
| OSPS-BR-03.02 Distribution channels resist tampering | Registries are reached over HTTPS, and every asset has a build provenance attestation |
| OSPS-BR-04.01 Change log with each release | [CHANGELOG.md](https://github.com/markurtz/template-polyglot/blob/main/CHANGELOG.md); `release:verify` fails a tag without its section |
| OSPS-BR-05.01 Standard dependency tools | Lockfiles from the ecosystem's own tools (uv) (cargo) (pnpm), and mise for every tool |
| OSPS-BR-06.01 Signed or hashed release assets | Each release carries `SHA256SUMS`, SBOMs and build provenance attestations ([verifying releases](../guides/verifying-releases.md)) |
| OSPS-BR-07.01 No secrets in the repository | gitleaks as a git hook, on every pull request and nightly over the full history, plus push protection |

## Documentation

| Control | What meets it |
| :------ | :------------ |
| OSPS-DO-01.01 User guides | This site: [Getting started](../getting-started/index.md) and [Guides](../guides/index.md) |
| OSPS-DO-02.01 How to report defects | [SUPPORT.md](https://github.com/markurtz/template-polyglot/blob/main/SUPPORT.md) and the issue forms in `.github/ISSUE_TEMPLATE/` |
| OSPS-DO-06.01 Dependency management policy | The Dependency Policy section of [DEVELOPING.md](https://github.com/markurtz/template-polyglot/blob/main/DEVELOPING.md) |
| OSPS-DO-07.01 Build from source | The Setup section of [DEVELOPING.md](https://github.com/markurtz/template-polyglot/blob/main/DEVELOPING.md): `mise run setup` installs every pinned tool |

## Governance

| Control | What meets it |
| :------ | :------------ |
| OSPS-GV-01.01 Members with sensitive access | [MAINTAINERS.md](https://github.com/markurtz/template-polyglot/blob/main/MAINTAINERS.md), generated from `.config/community.toml` |
| OSPS-GV-01.02 Roles and responsibilities | [GOVERNANCE.md](https://github.com/markurtz/template-polyglot/blob/main/GOVERNANCE.md): the model and the contributor ladder |
| OSPS-GV-02.01 Public discussion | GitHub Issues and pull requests |
| OSPS-GV-03.01 Contribution process | [CONTRIBUTING.md](https://github.com/markurtz/template-polyglot/blob/main/CONTRIBUTING.md) |
| OSPS-GV-03.02 Requirements for contributions | CONTRIBUTING.md and the pull request template; `mise run check` must pass |

## Legal

| Control | What meets it |
| :------ | :------------ |
| OSPS-LE-01.01 Contributors assert their right to commit | The Developer Certificate of Origin: the `pr / dco` check requires a `Signed-off-by` line from a person |
| OSPS-LE-02.01 Open source license for the code | Apache-2.0 |
| OSPS-LE-02.02 Open source license for released assets | Apache-2.0, carried in every package with NOTICE |
| OSPS-LE-03.01 License in a well-known place | [LICENSE](https://github.com/markurtz/template-polyglot/blob/main/LICENSE), `LICENSES/` and REUSE headers on every file |
| OSPS-LE-03.02 License shipped with releases | Every package and the source archive include LICENSE and NOTICE |

## Quality

| Control | What meets it |
| :------ | :------------ |
| OSPS-QA-01.01 Public source at a static URL | <https://github.com/markurtz/template-polyglot> |
| OSPS-QA-01.02 Public change history | git history on `main`, linear and squash-merged |
| OSPS-QA-02.01 Dependency list | The lockfiles, and the Third-party components section of NOTICE |
| OSPS-QA-03.01 Checks pass before merge | The `main` ruleset requires `ci-ok`, which passes only when every stage job, `pr / title` included, passes |
| OSPS-QA-04.01 List of codebases | This repository is the whole project; its packages are listed in the README |
| OSPS-QA-05.01 No generated executables committed | Build output is gitignored; `check-added-large-files` and REUSE run on every commit |
| OSPS-QA-05.02 No unreviewable binaries | Binary files are limited to images and icons with REUSE entries |
| OSPS-QA-06.01 Automated tests before merge | `mise run check` and the integration tier run on every pull request |

## Security Assessment

| Control | What meets it |
| :------ | :------------ |
| OSPS-SA-01.01 Design of actors and actions | [Architecture](../community/architecture.md) |
| OSPS-SA-02.01 External interfaces | The [Reference](../reference/index.md) section |
| OSPS-SA-03.01 Security assessment | The Threat Model section of [SECURITY.md](https://github.com/markurtz/template-polyglot/blob/main/SECURITY.md#threat-model) |

## Vulnerability Management

| Control | What meets it |
| :------ | :------------ |
| OSPS-VM-01.01 Coordinated disclosure policy | [SECURITY.md](https://github.com/markurtz/template-polyglot/blob/main/SECURITY.md): timelines and safe harbour |
| OSPS-VM-02.01 Security contacts | SECURITY.md and `.github/security-insights.yml` |
| OSPS-VM-03.01 Private reporting | [GitHub private vulnerability reporting](https://github.com/markurtz/template-polyglot/security/advisories/new) |
| OSPS-VM-04.01 Published vulnerabilities | GitHub security advisories, with a CVE for each fixed issue |
