---
title: "OSPS Baseline"
description: "How template-polyglot meets OpenSSF OSPS Baseline v2026.08.28 across Levels 1, 2 and 3, control by control."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
-->

# OSPS Baseline

template-polyglot aims for [OSPS Baseline `v2026.08.28`](https://baseline.openssf.org/versions/2026-08-28) Level 2 (applicable to code projects with at least two maintainers; rows marked `L3` go beyond Level 2). Each control below names the file or setting that meets it; [`.github/security-insights.yml`](https://github.com/markurtz/template-polyglot/blob/main/.github/security-insights.yml) publishes the same facts in machine-readable form. Settings in `.github/settings.toml` take effect when a maintainer runs `mise run repo:apply`.

## Access Control

| Control | Level | What meets it |
| :------ | :---- | :------------ |
| OSPS-AC-01.01 MFA for sensitive actions | L1 | Every maintainer account uses two-factor authentication (an account setting; checked at the yearly policy review) |
| OSPS-AC-02.01 Least privilege for new collaborators | L1 | Collaborators start with the lowest role; elevated access is listed in [MAINTAINERS.md](https://github.com/markurtz/template-polyglot/blob/main/MAINTAINERS.md) |
| OSPS-AC-03.01 No direct commits to `main` | L1 | The `main` ruleset in `.github/settings.toml` requires a pull request plus the `ci-ok` and `pr | hygiene` checks |
| OSPS-AC-03.02 `main` cannot be deleted | L1 | The `main` ruleset blocks deletion and force pushes |
| OSPS-AC-04.01 CI tasks default to least privilege | L2 | Every workflow starts from `permissions: {}`, and the repository's default token is read-only |

## Build and Release

| Control | Level | What meets it |
| :------ | :---- | :------------ |
| OSPS-BR-01.01 Untrusted metadata is sanitized | L1 | Workflows pass event data through environment variables, never into scripts; zizmor checks every workflow |
| OSPS-BR-01.03 Untrusted code never reaches credentials | L1 | Fork pull request jobs get no secrets; same-repo pull requests reach only the read-only `dhi` image pull credential; publishing and bot secrets live in environments that only `main`, tags or an owner's approval reach |
| OSPS-BR-02.01 Unique version per release | L2 | Releases are `vX.Y.Z` tags, which the `release-tags` ruleset protects |
| OSPS-BR-03.01 Official channels use encryption | L1 | Every project URL is HTTPS (GitHub, GitHub Pages and the package registries) |
| OSPS-BR-03.02 Distribution channels resist tampering | L1 | Registries are reached over HTTPS, and every asset has a build provenance attestation |
| OSPS-BR-04.01 Change log with each release | L2 | [CHANGELOG.md](https://github.com/markurtz/template-polyglot/blob/main/CHANGELOG.md); `release:verify` fails a tag without its section |
| OSPS-BR-05.01 Standard dependency tools | L2 | Lockfiles from the ecosystem's own tools (uv) (cargo) (pnpm), and mise for every tool |
| OSPS-BR-06.01 Signed or hashed release assets | L2 | Each release carries `SHA256SUMS`, SBOMs and build provenance attestations ([verifying releases](../guides/verifying-releases.md)) |
| OSPS-BR-07.01 No secrets in the repository | L1 | gitleaks as a git hook, on every pull request and daily over the full history (`security.yml`), plus push protection |

## Documentation

| Control | Level | What meets it |
| :------ | :---- | :------------ |
| OSPS-DO-01.01 User guides | L1 | This site: [Getting started](../getting-started/index.md) and [Guides](../guides/index.md) |
| OSPS-DO-02.01 How to report defects | L1 | [SUPPORT.md](https://github.com/markurtz/template-polyglot/blob/main/.github/SUPPORT.md) and the issue forms in `.github/ISSUE_TEMPLATE/` |
| OSPS-DO-06.01 Dependency management policy | L2 | The Dependency Policy section of [DEVELOPING.md](https://github.com/markurtz/template-polyglot/blob/main/DEVELOPING.md#dependency-policy) |
| OSPS-DO-07.01 Build from source | L2 | The Setup section of [DEVELOPING.md](https://github.com/markurtz/template-polyglot/blob/main/DEVELOPING.md#setup): `mise run setup` installs every pinned tool and `mise run build` builds from source |

## Governance

| Control | Level | What meets it |
| :------ | :---- | :------------ |
| OSPS-GV-01.01 Members with sensitive access | L2 | [MAINTAINERS.md](https://github.com/markurtz/template-polyglot/blob/main/MAINTAINERS.md), generated from `.config/community.toml` |
| OSPS-GV-01.02 Roles and responsibilities | L2 | [GOVERNANCE.md](https://github.com/markurtz/template-polyglot/blob/main/GOVERNANCE.md): the model and the contributor ladder |
| OSPS-GV-02.01 Public discussion | L1 | GitHub Issues and pull requests |
| OSPS-GV-03.01 Contribution process | L1 | [CONTRIBUTING.md](https://github.com/markurtz/template-polyglot/blob/main/.github/CONTRIBUTING.md) |
| OSPS-GV-03.02 Requirements for contributions | L2 | `.github/CONTRIBUTING.md` and the pull request template; `mise run check` must pass |
| OSPS-GV-04.01 Formal review of permission grants | L3 | [GOVERNANCE.md](https://github.com/markurtz/template-polyglot/blob/main/GOVERNANCE.md) requires reviewing a collaborator's project history before granting sensitive access, recorded in MAINTAINERS.md via pull request |

## Legal

| Control | Level | What meets it |
| :------ | :---- | :------------ |
| OSPS-LE-01.01 Contributors assert their right to commit | L2 | The Developer Certificate of Origin: the `pr | dco` check requires a `Signed-off-by` line from a person |
| OSPS-LE-02.01 Open source license for the code | L1 | Apache-2.0 |
| OSPS-LE-02.02 Open source license for released assets | L1 | Apache-2.0, carried in every package with NOTICE |
| OSPS-LE-03.01 License in a well-known place | L1 | [LICENSE](https://github.com/markurtz/template-polyglot/blob/main/LICENSE), `LICENSES/` and REUSE headers on every file |
| OSPS-LE-03.02 License shipped with releases | L1 | Every package and the source archive include LICENSE and NOTICE |

## Quality

| Control | Level | What meets it |
| :------ | :---- | :------------ |
| OSPS-QA-01.01 Public source at a static URL | L1 | <https://github.com/markurtz/template-polyglot> |
| OSPS-QA-01.02 Public change history | L1 | git history on `main`, linear and squash-merged |
| OSPS-QA-02.01 Dependency list | L1 | The lockfiles, THIRD_PARTY_LICENSES.txt and the release SPDX SBOMs |
| OSPS-QA-03.01 Checks pass before merge | L1 | `ci-ok` and `pr | hygiene` are required by the `main` ruleset |
| OSPS-QA-04.01 List of codebases | L1 | This repository is the whole project; its packages are listed in the README |
| OSPS-QA-05.01 No generated executables committed | L1 | Build output is gitignored; `check-added-large-files` and REUSE run on every commit |
| OSPS-QA-05.02 No unreviewable binaries | L1 | Binary files are limited to images and icons with REUSE entries |
| OSPS-QA-06.01 Automated tests before merge | L1 | `mise run check` and the integration tier run on every pull request |

## Security Assessment

| Control | Level | What meets it |
| :------ | :---- | :------------ |
| OSPS-SA-01.01 Design of actors and actions | L2 | [Architecture](architecture.md) |
| OSPS-SA-02.01 External interfaces | L2 | The [Reference](../reference/index.md) section |
| OSPS-SA-03.01 Security assessment | L2 | The Threat Model section of [SECURITY.md](https://github.com/markurtz/template-polyglot/blob/main/.github/SECURITY.md#threat-model) |

## Vulnerability Management

| Control | Level | What meets it |
| :------ | :---- | :------------ |
| OSPS-VM-01.01 Coordinated disclosure policy | L2 | [SECURITY.md](https://github.com/markurtz/template-polyglot/blob/main/.github/SECURITY.md): timelines and safe harbour |
| OSPS-VM-02.01 Security contacts | L1 | `.github/SECURITY.md` and `.github/security-insights.yml` |
| OSPS-VM-03.01 Private reporting | L2 | [GitHub private vulnerability reporting](https://github.com/markurtz/template-polyglot/security/advisories/new) |
| OSPS-VM-04.01 Published vulnerabilities | L3 | GitHub security advisories, with a CVE for each fixed issue |
| OSPS-VM-05.03 Automated dependency review | L3 | `pr | dependency review` on pull requests (`public` or `DEPENDENCY_REVIEW_ENABLED`), plus daily `osv-scanner` (`security.yml`) |
| OSPS-VM-06.02 Automated static analysis (SAST) | L3 | `security.yml` runs a CodeQL matrix (`actions` and enabled languages, `build-mode: none`) on pull requests, `main`, and weekly |
