<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T21` — `SECURITY.md`, Security Insights & OSPS Baseline L2

- **Task ID:** `T21` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/tooling/security-and-osps-baseline.md`
- **Priority / Scope:** `P2` · `R+O`
- **Current Stage:** `Done` *(Stage C + patch + snapshots + Stage D complete & verified)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** Approved (`2026-11-29` via `DECISIONS: T21`)

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Open-source repository security rests on two interlocking layers: **transparent governance and disclosure interfaces** for reporters and downstream evaluators (`SECURITY.md`, private vulnerability reporting forms, Security Insights metadata, and OSPS Baseline mappings), backed by **automated enforcement and scanning** (`gitleaks`, `osv-scanner`, `trivy`, `zizmor`, CodeQL, and phishing-resistant maintainer authentication).

- **Coordinated Vulnerability Disclosure (CVD) with Safe Harbor and predictable SLAs:** Maintainers publish a `SECURITY.md` in the repository root, `.github/`, or `docs/` (or an org/account `.github` default repository) per [GitHub's security policy documentation](https://docs.github.com/en/code-security/getting-started/adding-a-security-policy-to-your-repository). Modern CVD aligns with the [OpenSSF Vulnerability Disclosure Guide for Maintainers](https://github.com/ossf/oss-vulnerability-guide) (90-day disclosure norm), [ISO/IEC 29147](https://www.iso.org/standard/72311.html) / ISO/IEC 30111 disclosure and handling processes, and standardized good-faith Safe Harbor clauses such as [disclose.io](https://github.com/disclose/policymaker) (`dioterms`).
- **Structured private vulnerability reporting forms against AI-slop reports:** Following the 2025–2026 wave of LLM-generated invalid vulnerability submissions—which forced `curl` to shut down its HackerOne bug bounty on `2026-01-31` after valid submission rates fell from ~15% to below 5% ([Daniel Stenberg](https://daniel.haxx.se/blog/2026/01/26/the-end-of-the-curl-bug-bounty/)) and led projects such as `fastapi/fastapi`, `pydantic/pydantic`, and `zizmorcore/zizmor` to add explicit AI-verification requirements—GitHub launched [structured private vulnerability reporting forms](https://github.blog/changelog/2026-10-01-structured-forms-for-private-vulnerability-reports/) on `2026-10-01`. Maintainers define `.github/VULNERABILITY_REPORT.yml` (repo-level or org/account `.github` default) using issue-form YAML including `min_length` validation; GitHub's built-in default enforces `min_length: 150` on Proof of Concept, plus AI-assistance disclosure and optional CWE enforcement, and custom forms are enforced on REST API submissions as well.
- **Machine-readable security posture (`security-insights.yml`):** Prose `SECURITY.md` files cannot be reliably parsed by ecosystem evaluators. The [OpenSSF Security Insights](https://github.com/ossf/security-insights) specification (`v2.2.0`, released `2026-01-31`, validated via CUE `cue vet -d '#SecurityInsights' schema.cue security-insights.yml`) captures structured `header`, `project`, and `repository` metadata—including contacts, `vulnerability-reporting.policy` (renamed from `SecurityPolicy` in `v2.2.0`), `project.documentation.design` (added in `v2.2.0` to map `OSPS-SA-01`), security assessments, tools (`SAST`, `SCA`, `secret`, `container`, `fuzzing`, `other`), and release distribution points.
- **Point-in-time OpenSSF OSPS Baseline compliance (`v2026.08.28`):** The [OpenSSF OSPS Baseline](https://baseline.openssf.org/versions/2026-08-28) (`v2026.08.28`, released `2026-08-28`, migrated to Gemara v1 schema) defines MUST-only controls across 8 families (`AC`, `BR`, `DO`, `GV`, `LE`, `QA`, `SA`, `VM`) and 3 cumulative maturity levels: Level 1 (any project), Level 2 (code projects with >=2 maintainers and small consistent users), and Level 3 (high-adoption code projects, adding `OSPS-QA-07.01` non-author review, `OSPS-QA-02.02` SBOMs, `OSPS-VM-04.02` VEX, `OSPS-BR-07.02` secrets policy, `OSPS-SA-03.02` critical-path threat modeling, and `OSPS-DO-03.01` verification instructions). Projects are advised to pin compliance assessments to a specific date-version identifier.
- **Layered local-to-CI scanning with expiry-dated exceptions:** Defense-in-depth combines secret scanning (`gitleaks git` + `gitleaks dir` + GitHub Secret Scanning with push protection), lockfile SCA (`osv-scanner` with expiry-dated `[[IgnoredVulns]]` via `effectiveUntil`—replacing deprecated `ignoreUntil` in `v2.7.1`), IaC/Dockerfile misconfiguration scanning (`trivy config` paired with `hadolint`/`dclint` for Compose, as Trivy lacks a native Compose misconfiguration scanner per [`aquasecurity/trivy#6179`](https://github.com/aquasecurity/trivy/issues/6179)), and GitHub Actions static analysis (`zizmor` + `actionlint` + CodeQL `actions`).
- **Phishing-resistant maintainer authentication and tokenless publishing:** Modern registry security pairs WebAuthn passkeys / hardware security keys on human accounts with OIDC Trusted Publishing in CI. On `2025-12-09`, npm permanently revoked all classic tokens, capped granular write tokens (default 7 days, max 90 days), restricted `Bypass 2FA` tokens, and shifted new 2FA setups to WebAuthn/passkeys ([GitHub Blog](https://github.blog/changelog/2025-12-09-npm-classic-tokens-revoked-session-based-auth-and-cli-token-management-now-available/)). PyPI enforces 2FA (WebAuthn/TOTP) and promotes OIDC Trusted Publishers ([PyPI Docs](https://docs.pypi.org/trusted-publishers/)). `crates.io` authenticates maintainers through GitHub OAuth (inheriting GitHub 2FA/passkeys rather than having standalone registry passkeys) and added OIDC Trusted Publishing plus "Trusted Publishing Only Mode" in January 2026 while blocking `pull_request_target` and `workflow_run` ([Rust Blog](https://blog.rust-lang.org/2026/01/21/crates-io-development-update/)).

### Authoritative Specifications, Standards & Frameworks

- **[OpenSSF OSPS Baseline `v2026.08.28`](https://baseline.openssf.org/versions/2026-08-28) (`2026-08-28`):** Defines cumulative Level 1–3 MUST requirements across `AC`, `BR`, `DO`, `GV`, `LE`, `QA`, `SA`, and `VM`. In `v2026.08.28`, `0` controls were added or removed, content migrated to Gemara v1, `OSPS-LE-03.01` accepted `LICENSES/`, `OSPS-GV-03.01` accepted explicit non-acceptance of public contributions, and `"While active"` phrasing was removed; `OSPS-BR-01.02` had been retired earlier (`ossf/security-baseline` PR `#443`).
- **[OpenSSF Security Insights `v2.2.0`](https://github.com/ossf/security-insights) (`2026-01-31`):** CUE-defined schema (`schema.cue`) for `.github/security-insights.yml` (or root `security-insights.yml`). Version `2.2.0` added `project.documentation.design` for `OSPS-SA-01` and renamed `VulnerabilityReporting.SecurityPolicy` to `policy`.
- **[GitHub Docs: Adding a security policy](https://docs.github.com/en/code-security/getting-started/adding-a-security-policy-to-your-repository) & [GitHub Changelog: Structured PVR forms](https://github.blog/changelog/2026-10-01-structured-forms-for-private-vulnerability-reports/) (`2026-10-01`):** Specifies `SECURITY.md` discovery paths (root, `.github/`, `docs/`, org `.github`) and `.github/VULNERABILITY_REPORT.yml` (issue-form YAML, `min_length`, 150-char default PoC floor, REST API enforcement when custom form exists).
- **[OpenSSF Vulnerability Disclosure Guide](https://github.com/ossf/oss-vulnerability-guide) & [disclose.io Policymaker](https://github.com/disclose/policymaker):** Canonical OSS CVD guidance (90-day norm) and lawyer-reviewed good-faith Safe Harbor wording (`dioterms`).
- **[IETF RFC 9116 (`security.txt`)](https://www.rfc-editor.org/info/rfc9116) (`April 2022`):** Defines `/.well-known/security.txt` with mandatory `Contact:` and `Expires:` fields for web origins and APIs.
- **[Google Project Zero "Full X" Policy](https://googleprojectzero.blogspot.com/) (`2026-11-13`):** Eliminated the 2021 `90 + 30` soak policy in favor of strict disclosure deadlines (90 days from `2026-11-13`, dropping to 60 days on `2027-02-02` and 30 days on `2028-01-03`) due to AI-assisted vulnerability discovery and rapid patch reverse-engineering.

#### Current State of Repository Tooling (Versions, Deprecations & Replacements)

| Tool / Standard | Repo Pin / Version | Latest Verified (`2026-11-24`) | Status, Deprecations & Caveats | Primary Source |
| :--- | :--- | :--- | :--- | :--- |
| `gitleaks` | `8.30.1` | `v8.30.1` (Mar 2026) | `detect`/`protect` deprecated since `v8.19.0` (repo uses `git`/`dir` + `[[allowlists]]`). Caveat: in `v8.30.1`, global `[[allowlists]]` `paths` skip whole files in `gitleaks dir` (`shouldSkipPath`), unlike `gitleaks git`. `CVE-2026-124039` affects `--report-path` file permissions (unused here). | [`gitleaks/gitleaks` releases](https://github.com/gitleaks/gitleaks/releases) |
| `osv-scanner` | `2.7.1` | `v2.7.1` (2026-11-09) | **Deprecation:** `ignoreUntil` deprecated in `v2.7.1` (Feature `#3184`) in favor of `effectiveUntil`; repo comment template still shows `ignoreUntil`. | [`google/osv-scanner` `v2.7.1`](https://github.com/google/osv-scanner/releases/tag/v2.7.1) |
| `trivy` | `0.76.2` | `v0.76.2` (2026) | Current; well past compromised `v0.69.4` (`CVE-2026-33634`, Mar 2026) and patches Alpine/musl/curl/`x/net`/`go-jose` CVEs. Has no native Docker Compose misconfig scanner ([`trivy#6179`](https://github.com/aquasecurity/trivy/issues/6179)). | [`aquasecurity/trivy` `v0.76.2`](https://github.com/aquasecurity/trivy/releases/tag/v0.76.2) |
| `zizmor` | `1.32.0` | `v1.33.1` (2026-11-22) | `v1.33.1` fixes `v1.32.0` empty `workflow_dispatch.inputs` crash and `undocumented-permissions` bug; well past `v1.27.0` token log leak (`CVE-2026-102289`). | [`zizmorcore/zizmor` `v1.33.1`](https://github.com/zizmorcore/zizmor/releases/tag/v1.33.1) |
| `actionlint` / `jactionlint` | `jactionlint 2.6.0` (replaced `actionlint 1.7.12` post-Nov 24) | `actionlint v1.7.12` | Upstream `actionlint v1.7.12` rejects GitHub's `$/` self-repository syntax (tracked in `rhysd/actionlint#711`); the repo migrated to `jactionlint 2.6.0`, allowing `zizmor.yml` to re-enable `self-repository`. | [`rhysd/actionlint` `v1.7.12`](https://github.com/rhysd/actionlint/releases/tag/v1.7.12) |
| Security Insights | `2.2.0` | `v2.2.0` (2026-01-31) | Schema version is current, but `_metadata.py.jinja` omits `v2.2.0`'s new `project.documentation.design` field for `OSPS-SA-01`. | [`ossf/security-insights` releases](https://github.com/ossf/security-insights/releases) |
| OSPS Baseline | Unversioned | `v2026.08.28` (2026-08-28) | `security-baseline.md.jinja` does not cite a pinned date-version or distinguish L1 vs. L2 controls. | [OSPS Baseline `v2026.08.28`](https://baseline.openssf.org/versions/2026-08-28) |

### Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths (Strongest Case For It) | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **`gitleaks` (repo choice) vs. TruffleHog / GitHub Secret Scanning only** | Single fast binary running identically on staged commits, PRs, and nightly history offline without leaking secrets to verification endpoints. | Pattern/entropy matching produces more false positives than `trufflehog` (`v3.100.x`) live credential verification; `gitleaks dir` skips entire files on global path allowlists. GitHub-only misses pre-commit catches and gates private repos behind GHAS. | Offline-capable local-to-CI pre-commit and history scanning. |
| **`osv-scanner` (repo choice) vs. Grype / ecosystem native (`uv audit`, `cargo-audit`)** | One tool scans `uv.lock`, `Cargo.lock`, and `pnpm-lock.yaml` uniformly with expiry-dated `[[IgnoredVulns]]` (`effectiveUntil`) and aliases. | Ecosystem-native tools (`uv audit`, `cargo-deny`) need no extra binary and understand workspace features; `grype` (schema v6) adds container OS packages and CSAF VEX output. | Polyglot lockfile repos wanting unified policy and local/CI parity. |
| **`trivy config` + `hadolint`/`dclint` (repo choice) vs. Checkov / KICS** | Fast single binary (`trivy`) covers Dockerfiles, Kubernetes, Terraform, and Helm, while `hadolint`/`dclint` cover Dockerfile/Compose rules Trivy lacks. | `checkov` and `kics` cover broader IaC policies (including custom Compose checks) out of the box, at the cost of heavier Python/container runtime footprints. | Repos pairing container/IaC checks with dedicated Dockerfile and Compose linters. |
| **`zizmor` + `actionlint` + CodeQL (repo choice) vs. Poutine / CodeQL-only** | `zizmor` gives sub-second local feedback on workflow injection, permissions, and pinning; `actionlint` validates syntax/types; CodeQL covers multi-language SAST + SARIF alerts. | `poutine` (`v1.1.3`–`v1.1.4`) excels at org-wide batch repo audits using in-memory `go-git v6`, whereas CodeQL-only lacks local pre-commit/pre-push feedback. | Repo-level workflow hardening with local developer parity. |
| **GitHub Private Vulnerability Reporting + `VULNERABILITY_REPORT.yml` vs. HackerOne / Bugcrowd VDP** | Native GitHub integration turns reports straight into private advisories and GHSA CVEs with zero third-party onboarding, enforcing structured PoC/impact fields via YAML. | Managed platforms (used by `nodejs/node` and `curl`) offload triage and CNA coordination for massive projects, though paid bounties attract heavy AI-slop spam. | Maintainer-run OSS projects using GitHub as CNA. |
| **`.github/security-insights.yml` + `SECURITY.md` vs. `RFC 9116 security.txt` / OpenSSF Badge** | Git-versioned, generated from `.config/community.toml` and lockfiles so contacts, policies, and tools stay synchronized with CI and OSPS Baseline evaluators. | `RFC 9116` `/.well-known/security.txt` is standard for root web origins and APIs, but awkward on subpath GitHub Pages sites and requires periodic `Expires:` bumps; Best Practices Badge lives off-repo in a web form. | Source repositories and multi-ecosystem packages distributed via GitHub and registries. |
| **Terminal-only `core:security` vs. SARIF upload to Code Scanning** | Works on fork PRs with `contents: read`, needs no paid GHAS on private repos, and shows identical output locally and in CI. | Findings live in workflow logs rather than the GitHub Security Code Scanning tab with inline PR diff annotations (which `security.yml` already gets for `codeql` and `scorecard`). | Public/private template renders maximizing fork safety and local parity. |

### Open-Source Repository Benchmarks (Read Directly from Live Repo Files on `2026-11-24`)

| Repository | Reporting Channel(s) | Timelines & Scope | AI-Report / Anti-Slop & Hygiene Rules | Link |
| :--- | :--- | :--- | :--- | :--- |
| **`sigstore/cosign`** | Email `security@sigstore.dev` (GPG option) | 24h ack by Security Response Committee; temporary private forks/advisories | Structured intake (repro steps, affected versions, supporting files) | [`sigstore/cosign` `SECURITY.md`](https://github.com/sigstore/cosign/security) |
| **`astral-sh/uv`** | Private GitHub reporting | Scopes out expected interpreter / PEP 517 metadata execution | Runs `zizmor` in CI, `uv audit` (OSV.dev), PyPI OIDC Trusted Publishing | [`astral-sh/uv` `SECURITY.md`](https://github.com/astral-sh/uv/blob/main/SECURITY.md) |
| **`curl/curl`** | VDP (ended HackerOne paid bounty `2026-01-31`) | Strict advisory process (`docs/SECURITY-ADVISORY.md`) | Dropped financial bounties after AI slop pushed valid rate from ~15% to <5% | [`curl/curl` `SECURITY.md`](https://github.com/curl/curl/blob/master/SECURITY.md) |
| **`zizmorcore/zizmor`** | Org-wide GitHub PVR across `zizmorcore/*` | 90-day good-faith triage; excludes crashes/hangs and non-exploitable deps | Permits AI-found reports only if reporter understands threat model and explains in own words | [`zizmorcore/zizmor` `SECURITY.md`](https://github.com/zizmorcore/zizmor/security) |
| **`nodejs/node`** | HackerOne VDP (`hackerone.com/nodejs`, no bounty) | 5d ack, 10d detailed response; escalate to `security@lists.openjsf.org` after 6 business days / 14d | Local embargoed fixes across supported release lines; blog advisory within 6h of disclosure | [`nodejs/node` `SECURITY.md`](https://github.com/nodejs/node/blob/main/SECURITY.md) |
| **`pydantic/pydantic`** | GitHub PVR only | Fixes only on latest Pydantic V2 minor release | Requires Minimal Reproducible Example + threat-model mapping; AI reports allowed only if human-verified | [`pydantic/pydantic` `SECURITY.md`](https://github.com/pydantic/pydantic/blob/main/SECURITY.md) |
| **`fastapi/fastapi`** | GitHub PVR | Scopes out undocumented usage | Requires AI tool disclosure + manual verification; treats unverified AI reports as "Human Effort DoS" | [`fastapi/fastapi` `SECURITY.md`](https://github.com/fastapi/fastapi/security) |
| **`openbao/openbao`** & **`kubernetes/kubernetes`** | `openbao-security@lists.openssf.org` / GitHub advisories; `.github/SECURITY.md` + PSC | Structured embargo + version-skew support policy (`kubernetes`) | `openbao` explicitly maps branch protections and CI/CD controls to OSPS Baseline | [`openbao/openbao`](https://github.com/openbao/openbao) · [`kubernetes` `SECURITY.md`](https://github.com/kubernetes/kubernetes/blob/master/.github/SECURITY.md) |

### Failure Modes, Incidents & Empirical Evidence

- **Trivy Supply-Chain Compromise (`CVE-2026-33634` / `GHSA-69fq-xp46-6x23`, March 2026):** Compromised credentials led attackers to publish malicious `trivy v0.69.4` and force-push tags on `aquasecurity/trivy-action` and `aquasecurity/setup-trivy` to exfiltrate CI secrets ([`GHSA-69fq-xp46-6x23`](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23)). Running a pinned `mise` binary (`v0.76.2`) instead of mutable third-party scanner actions directly mitigates this failure mode.
- **Zizmor Token Log Leak (`CVE-2026-102289`, `v1.27.0` fixed in `v1.28.0`):** `Debug` logging in `v1.27.0` printed `GH_TOKEN`/`GITHUB_TOKEN` in cleartext to `stderr` when `-v` or `RUST_LOG` was enabled ([NVD `CVE-2026-102289`](https://nvd.nist.gov/vuln/detail/CVE-2026-102289)). Even security scanners can leak credentials if unpatched or invoked with verbose debug logging.
- **Gitleaks Report-File Permissions (`CVE-2026-124039`, `<= v8.30.1`):** `--report-path` creates world-readable report files by default; invoking `gitleaks` with `--redact` to stdout (without `--report-path`) avoids persisting findings to disk.
- **AI-Slop Flood Breaking Bug Bounties (`curl`, Jul 2025 – Jan 2026):** Daniel Stenberg documented valid report rates dropping from ~15% to below 5%, forcing termination of `curl`'s HackerOne bug bounty on `2026-01-31` ([`haxx.se`](https://daniel.haxx.se/blog/2026/01/26/the-end-of-the-curl-bug-bounty/)). This motivated structured `VULNERABILITY_REPORT.yml` forms (`min_length`) and explicit AI-verification policies across OSS projects.
- **Accelerating Secrets Sprawl ([GitGuardian State of Secrets Sprawl 2025 & 2026](https://www.gitguardian.com/state-of-secrets-sprawl-report-2026)):** Hardcoded secrets leaked in public GitHub commits climbed from 23.8M (2024 data, +25% YoY) to 28.65M (2025 data, +34% YoY), with AI-service secrets jumping +81% (over 1.27M) and private repos ~6x more likely to contain secrets—justifying staged hooks + PR scans + nightly full-history scans + push protection.
- **npm Token-Theft Campaigns ("Mini Shai-Hulud") & Dec 2025 Token Revocation:** Automated token-theft worms drove npm to permanently revoke all classic tokens on `2025-12-09`, cap granular write tokens at 7 days default / 90 days max, and restrict `Bypass 2FA` tokens in favor of WebAuthn passkeys and OIDC Trusted Publishing.
- **Compressed Disclosure Windows ([Project Zero "Full X", `2026-11-13`](https://googleprojectzero.blogspot.com/)):** AI-accelerated bug finding and zero-day-speed patch reverse-engineering pushed Project Zero to end its 90+30 policy for strict 90d (`2026-11-13`), 60d (`2027-02-02`), and 30d (`2028-01-03`) deadlines.

### What Changed in the Last 12 Months (`Nov 2025 – Nov 2026`)

1. **`2025-12-09`:** npm permanently revoked all classic tokens, shifted to 2-hour session-based auth, capped granular write tokens (7d default / 90d max), and moved new 2FA toward WebAuthn/passkeys.
2. **`2026-01-20` / `2026-01-31`:** `curl` ended its HackerOne bug bounty due to AI-generated report spam; OpenSSF Security Insights released `v2.2.0` (`2026-01-31`) adding `project.documentation.design` (`OSPS-SA-01`) and renaming `SecurityPolicy` to `policy`.
3. **`2026-01-20`:** `crates.io` added GitLab OIDC Trusted Publishing, "Trusted Publishing Only Mode" (disabling static API tokens), and blocked `pull_request_target`/`workflow_run` triggers.
4. **`2026-03`:** Trivy supply-chain compromise (`CVE-2026-33634`) hit `v0.69.4` and `trivy-action`/`setup-trivy`; `gitleaks` shipped `v8.30.1`.
5. **`2026-08-28`:** OpenSSF OSPS Baseline shipped `v2026.08.28` on Gemara v1 schema, clarifying `LICENSES/` acceptance (`OSPS-LE-03.01`) and removing `"While active"` wording.
6. **`2026-10-01`:** GitHub shipped structured Private Vulnerability Reporting forms (`.github/VULNERABILITY_REPORT.yml`, `min_length`, default 150-char PoC floor, AI disclosure, CWE option).
7. **`2026-11-09` to `2026-11-22`:** `osv-scanner v2.7.1` (`2026-11-09`) introduced `effectiveUntil` and deprecated `ignoreUntil`; Project Zero launched "Full X" (`2026-11-13`); `trivy` reached `v0.76.2` and `zizmor` reached `v1.33.1` (`2026-11-22`).

### Verified Primary Sources & General References

Every source below was retrieved and checked in this session on `2026-11-24`.

| Source / Spec | Type | Version / Release Date | Accessed On | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| OpenSSF OSPS Baseline `v2026.08.28` | Spec | `v2026.08.28` (2026-08-28) | 2026-11-24 | <https://baseline.openssf.org/versions/2026-08-28> | L1–L3 controls, 8 families, `v2026.08.28` Gemara migration, `LICENSES/` acceptance, point-in-time pinning |
| `ossf/security-baseline` Repo & Releases | Spec Repo | `v2026.08.28` | 2026-11-24 | <https://github.com/ossf/security-baseline> | `OSPS-QA-07.01` L3 assignment, `OSPS-BR-01.02` retirement (`#443`), `OSPS-LE-03.01` & `OSPS-GV-03.01` updates |
| OpenSSF Security Insights `v2.2.0` | Spec | `v2.2.0` (2026-01-31) | 2026-11-24 | <https://github.com/ossf/security-insights/releases> | `schema.cue`, `project.documentation.design` (`OSPS-SA-01`), `policy` rename, tool `type` enum |
| GitHub Docs: Security Policies | Official Docs | Living | 2026-11-24 | <https://docs.github.com/en/code-security/getting-started/adding-a-security-policy-to-your-repository> | `SECURITY.md` locations (root, `.github/`, `docs/`, org `.github`) |
| GitHub Changelog: Structured PVR Forms | Official Changelog | 2026-10-01 | 2026-11-24 | <https://github.blog/changelog/2026-10-01-structured-forms-for-private-vulnerability-reports/> | `.github/VULNERABILITY_REPORT.yml`, org `.github` fallback, `min_length`, 150-char PoC default, API enforcement |
| OpenSSF Vulnerability Disclosure Guide | Spec / Guide | Living | 2026-11-24 | <https://github.com/ossf/oss-vulnerability-guide> | Coordinated vulnerability disclosure 90-day norm and maintainer process |
| `disclose/policymaker` (`dioterms`) | Standard / Tool | Living | 2026-11-24 | <https://github.com/disclose/policymaker> | Good-faith Safe Harbor clause conventions |
| IETF RFC 9116 (`security.txt`) | Standard (RFC) | April 2022 | 2026-11-24 | <https://www.rfc-editor.org/info/rfc9116> | `/.well-known/security.txt` format, `Contact:` and `Expires:` requirements |
| Google Project Zero ("Full X") | Policy / Blog | 2026-11-13 | 2026-11-24 | <https://googleprojectzero.blogspot.com/> | Full 90 (`2026-11-13`), Full 60 (`2027-02-02`), Full 30 (`2028-01-03`) deadlines |
| GitHub Changelog: npm Classic Tokens Revoked | Official Changelog | 2025-12-09 | 2026-11-24 | <https://github.blog/changelog/2025-12-09-npm-classic-tokens-revoked-session-based-auth-and-cli-token-management-now-available/> | Permanent npm classic token revocation, 2h session tokens, granular token TTL caps, WebAuthn 2FA |
| PyPI Trusted Publishers & 2FA Docs | Official Docs | Living | 2026-11-24 | <https://docs.pypi.org/trusted-publishers/> | PyPI mandatory 2FA (WebAuthn/TOTP) and OIDC Trusted Publishers |
| Rust Blog: `crates.io` Development Update | Official Blog | 2026-01-20 | 2026-11-24 | <https://blog.rust-lang.org/2026/01/21/crates-io-development-update/> | `crates.io` GitHub OAuth, OIDC Trusted Publishing Only Mode, blocked `pull_request_target`/`workflow_run` |
| `google/osv-scanner` `v2.7.1` & Config Docs | Release / Docs | `v2.7.1` (2026-11-09) | 2026-11-24 | <https://github.com/google/osv-scanner/releases/tag/v2.7.1> | `effectiveUntil` replaces deprecated `ignoreUntil` (`#3184`) in `osv-scanner.toml` |
| `gitleaks/gitleaks` Releases (`v8.30.1`) | Release / Repo | `v8.30.1` (Mar 2026) | 2026-11-24 | <https://github.com/gitleaks/gitleaks/releases> | `detect`/`protect` deprecation (`v8.19.0`), `[[allowlists]]`, `dir` vs. `git` `shouldSkipPath` behavior |
| `aquasecurity/trivy` `v0.76.2`, `GHSA-69fq-xp46-6x23` & `#6179` | Release / Advisory / Issue | `v0.76.2` (2026); Mar 2026 | 2026-11-24 | <https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23> | `CVE-2026-33634` Trivy supply-chain attack; lack of native Compose misconfig scanner (`#6179`); `v0.76.2` fixes |
| `zizmorcore/zizmor` `v1.33.1` & NVD `CVE-2026-102289` | Release / CVE | `v1.33.1` (2026-11-22) | 2026-11-24 | <https://github.com/zizmorcore/zizmor/releases/tag/v1.33.1> | `v1.32.0` (`2026-11-02`) vs. `v1.33.1` fixes; `v1.27.0` token log leak `CVE-2026-102289` |
| `rhysd/actionlint` `v1.7.12` | Release / Repo | `v1.7.12` | 2026-11-24 | <https://github.com/rhysd/actionlint/releases/tag/v1.7.12> | Lack of `$/` self-repository syntax support in `v1.7.12` (`#711`) |
| Daniel Stenberg: Ending Bug Bounties | General Reference (Maintainer Blog) | 2026-01-20 | 2026-11-24 | <https://daniel.haxx.se/blog/2026/01/26/the-end-of-the-curl-bug-bounty/> | `curl` valid report rate dropping ~15% -> <5% and ending HackerOne bounty on `2026-01-31` |
| GitGuardian State of Secrets Sprawl 2026 | General Reference (Industry Report) | 2026 | 2026-11-24 | <https://www.gitguardian.com/state-of-secrets-sprawl-report-2026> | 23.8M (2024) -> 28.65M (2025) leaked secrets on GitHub (+34% YoY), +81% AI secrets, 6x private repo risk |
| OSS Repo `SECURITY.md` Files (`cosign`, `uv`, `curl`, `zizmor`, `node`, `pydantic`, `fastapi`, `openbao`, `kubernetes`) | Primary Repo Files | Inspected live | 2026-11-24 | <https://github.com/fastapi/fastapi/security> | Concrete reporting channels, SLAs, threat models, and AI-report policies across 9 OSS projects |

### Unverified Leads

1. **GitHub PVR UI AI-disclosure checkbox alongside custom `VULNERABILITY_REPORT.yml`:** GitHub's `2026-10-01` changelog confirms both `.github/VULNERABILITY_REPORT.yml` and an AI-assistance disclosure option exist, but retrieved documentation did not confirm whether GitHub's native AI checkbox still renders when a custom `VULNERABILITY_REPORT.yml` overrides the default form.
2. **Live `cue vet` check against `ossf/security-insights v2.2.0` `schema.cue`:** Neither the `cue` CLI nor outbound network access is available in the sandboxed workspace, so `.github/security-insights.yml` was audited by schema inspection rather than executed against `cue vet`.
3. **Exact day-of-month release dates for `gitleaks v8.30.1` and `trivy v0.76.2`:** Release months/years (`March 2026` for `gitleaks v8.30.1`; `2026` for `trivy v0.76.2`) and exact changelogs were verified, while exact day-of-month dates were not printed in the retrieved search results.
4. **Total numeric count of Level 1 and Level 2 controls in OSPS Baseline `v2026.08.28`:** Individual control maturity assignments (including `OSPS-QA-07.01` at Level 3, `OSPS-BR-01.02` retirement, and `0` added/removed controls in `v2026.08.28`) were verified, but the raw Gemara YAML files were not counted locally to produce an exact aggregate integer.

## Stage B — Current Repository Audit & Gap Analysis

> [!NOTE]
> **Re-verified `2026-11-28` (`T01`–`T17` complete; `T18`–`T20` in progress; zero-SaaS CI/CD refactor landed):**
>
> - `step-security/harden-runner` was replaced repo-wide with open-source [`bullfrogsec/bullfrog`](https://github.com/bullfrogsec/bullfrog) (`v0.11.1`, zero external SaaS tokens, `$GITHUB_STEP_SUMMARY` reporting; already reflected in `.github/SECURITY.md.jinja:82`).
> - `pr-hygiene.yml` (`pr | hygiene` on `ubuntu-slim`, `cache-mode: none`) replaced `pr | title`, `dependencies.yml` replaced `renovate.yml` (with `automated_security_fixes` toggled for `dependabot`), and `nightly.yml` dropped `history` because full-history `core:security` now runs **daily in `security.yml`** (`cron: "41 5 * * *"`).
> - `core:security` (`core/security.jinja:39-86`) now wraps `mise audit --json` in `mise_audit_check` (failing only on fixable or high/critical advisories), `DEVELOPING.md` is back at root `DEVELOPING.md` (`_metadata.py.jinja:235`), and `T19` already landed `ai_assistance` + `reproducer_verified` in `.github/VULNERABILITY_REPORT.yml.jinja:69-87` plus `.github/AI_POLICY.md` in `maintenance.yml.jinja` `policy-review`.
> - **New `2026-11-28` drift detected:** `template/.github/SECURITY.md.jinja:79,96` still say `gitleaks` runs over full history **"nightly"** (now daily in `security.yml`), line `80` mentions **"Renovate security updates"** unconditionally across `dependency_updater` choices, and root `docs/project/security-baseline.md:30` drifted from `template/.../security-baseline.md.jinja:34` on `OSPS-BR-01.03`.

### Audited Repository Artifacts

- `template/.github/SECURITY.md.jinja`, `.github/SECURITY.md`, `defaults/SECURITY.md.jinja`
- `template/.github/VULNERABILITY_REPORT.yml.jinja`, `.github/VULNERABILITY_REPORT.yml`, `defaults/.github/`
- `template/.config/mise/tasks/repo/_metadata.py.jinja`, `.config/mise/tasks/repo/_metadata.py`, `.github/security-insights.yml`
- `template/.config/mise/tasks/repo/_community.py.jinja`, `.config/mise/tasks/repo/_community.py`, `template/.config/community.toml.jinja`, `.config/community.toml`
- `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/security-baseline.md.jinja`, `docs/project/security-baseline.md`, `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/security.md.jinja`, `docs/project/security.md`
- `template/.config/gitleaks.toml.jinja`, `.config/gitleaks.toml`
- `template/.config/osv-scanner.toml.jinja`, `.config/osv-scanner.toml`
- `template/.config/trivy.yaml.jinja`, `.config/trivy.yaml`
- `template/.config/zizmor.yml.jinja`, `.config/zizmor.yml`
- `template/.config/mise/tasks/core/security.jinja`, `template/.config/mise/tasks/core/lint.jinja`, `template/.config/.pre-commit-config.yaml.jinja`
- `template/.github/workflows/security.yml.jinja`, `template/.github/workflows/nightly.yml.jinja`, `template/.github/workflows/dependencies.yml.jinja`, `template/.github/workflows/maintenance.yml.jinja`
- `template/.github/settings.toml.jinja`, `template/.config/mise/tasks/repo/apply.jinja`, `template/.config/agents.toml.jinja`
- `blocks/core/tools.toml.jinja`, `.config/mise/conf.d/core.toml`, `blocks/core/ci/quality.yml.jinja`, `blocks/oci/mise.toml.jinja`
- `copier.yml`, `src/template_tools/selfhost.py`
- `tests/integration/test_root_files.py`, `tests/integration/test_github_files.py`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **CVD Policy (`.github/SECURITY.md`)** | Root/`.github` `SECURITY.md` with private reporting, SLAs, scope, Safe Harbor, threat model, AI report verification, yearly review. | `template/.github/SECURITY.md.jinja:15-105` + `repo:gen` regions in `_community.py.jinja:253-341` + `defaults/SECURITY.md.jinja:10-32` + yearly review issue in `maintenance.yml.jinja`. Line `34` welcomes AI-assisted reports if human-checked; line `82` covers `$/` self-repository refs and `bullfrogsec/bullfrog`; lines `79`/`96` say `nightly`; line `80` names Renovate unconditionally; line `84` claims maintainers sign into `(npm, PyPI, crates.io)` with passkeys/hardware keys. | **Minor:** `crates.io` uses GitHub OAuth (no standalone passkey), registries are listed even when no package blocks are active (`.github/SECURITY.md.jinja:84`), and lines `79`/`80`/`96` have `2026-11-28` CI/CD drift (`nightly` -> `daily`; unconditional Renovate). | Accuracy across block variants and `dependency_updater` modes vs. terse static prose. |
| **Private Vulnerability Reporting Form** | `.github/VULNERABILITY_REPORT.yml` (repo and org `.github`) with issue-form schema, `min_length` against AI slop (GitHub default PoC = 150 chars). | `template/.github/VULNERABILITY_REPORT.yml.jinja:9-87` validates required fields plus `T19`'s `ai_assistance` dropdown and `reproducer_verified` checkbox (`L69-87`), and `settings.toml.jinja:50` enables `private_vulnerability_reporting = true`. | **Minor:** `details` (`L44-50`) still lacks `min_length`, and `defaults/.github/` has no org-wide `VULNERABILITY_REPORT.yml.jinja`. | Lower reporter friction vs. filtering low-effort AI-slop reports. |
| **Security Insights (`v2.2.0`)** | `.github/security-insights.yml` conforming to `ossf/security-insights` `v2.2.0`, including `project.documentation.design` (`OSPS-SA-01`) and accurate `tools` list. | `template/.config/mise/tasks/repo/_metadata.py.jinja:50-53,111-290` generates `schema-version: "2.2.0"`, stamping `last-updated` from `CHANGELOG.md`, referencing root `DEVELOPING.md#releasing` (`L235`), and keeping `last-reviewed` from existing file. | **Minor:** `_project_docs` (`_metadata.py.jinja:222-239`) omits `project.documentation.design` (`docs/project/architecture.md`), `_tools` (`265-290`) omits `mise audit`, `trivy-container` (`oci:security`), and `cargo-fuzz`, and `test_security_insights` (`test_root_files.py:173-195`) checks only a subset of keys. | Minimal generator complexity vs. complete `v2.2.0` + `OSPS-SA-01` fidelity. |
| **OSPS Baseline Mapping** | Pin assessment to a specific OSPS Baseline version (`v2026.08.28`), separate L1/L2/L3 controls, and ensure doc stays synced with `.github/settings.toml`. | `template/.../security-baseline.md.jinja:17-102` and root `docs/project/security-baseline.md:13-98` map `AC`–`VM` (now updated on root for `pr \| hygiene` and daily `security.yml` scans). `docs/**` sits in `PROJECT_OWNED` (`selfhost.py:90`), and `docs/project/security-baseline.md:30` already drifted from template on `OSPS-BR-01.03`. | **Minor (missing pin & tier labels + active root drift):** No `v2026.08.28` pin or `L1`/`L2`/`L3` labels (`security-baseline.md.jinja:17-102`), no Level 2 `>= 2 maintainers` note, and `PROJECT_OWNED` (`selfhost.py:90`) allowed `OSPS-BR-01.03` drift on root. | Keeping `docs/**` project-owned vs. preventing drift on a control-mapping table via `ALWAYS_MANAGED`. |
| **Secret Scanning (`gitleaks`)** | `gitleaks git` + `gitleaks dir` + push protection; avoid path-based global `[[allowlists]]` that silently skip whole files in `gitleaks dir`. | `core:security` runs `gitleaks git` + `gitleaks dir` (`.config/mise/tasks/core/security.jinja:25-37`), `.config/.pre-commit-config.yaml.jinja` runs staged hook, `settings.toml.jinja` enables GitHub secret scanning + push protection, `gitleaks.toml.jinja:14-16` allowlists `.env.example` and lockfiles. | **Minor:** `gitleaks.toml.jinja:7,14-16` lacks guidance warning that global `[[allowlists]]` with `paths` cause `gitleaks dir` to skip entire files across all rules in `v8.30.1`. | Simple default allowlist for `.env.example`/lockfiles vs. risk of maintainers adding broad path exclusions. |
| **Dependency & Tool SCA (`osv-scanner`, `mise audit`)** | Scan every lockfile (`uv.lock`, `Cargo.lock`, `pnpm-lock.yaml`) with expiry-dated ignores using `effectiveUntil`. | `core:security` (`.config/mise/tasks/core/security.jinja:39-89`) runs `mise_audit_check` (`mise audit --json` filtered to fail on fixable or high/critical advisories) and `osv-scanner scan source --recursive --allow-no-lockfiles --config .config/osv-scanner.toml .`; `osv-scanner.toml.jinja:12` shows `# ignoreUntil = 2026-12-31`. | **Upstream Deprecation:** `ignoreUntil` was deprecated in `osv-scanner v2.7.1` (`#3184`) in favor of `effectiveUntil`. | Zero runtime impact until removed vs. violating standing rule to drop upstream deprecations. |
| **IaC / Container Config (`trivy`)** | Accurate scope docs (`trivy config` covers Dockerfiles/K8s/Terraform/Helm; Compose checked by `dclint` + `docker compose config`). | `trivy.yaml.jinja:6,11-16` limits scanners to `[dockerfile, kubernetes, terraform, helm]`; `.github/SECURITY.md.jinja:81`, `trivy.yaml.jinja:6`, and `core/security.jinja:10-11` all state Trivy scans "compose files". `blocks/oci/mise.toml.jinja:15-17` runs `dclint` and `docker compose config`. | **Minor (inaccurate docs):** Three files claim `trivy config` scans Compose files, which Trivy does not natively support (`trivy#6179`). | Documenting actual Compose coverage accurately vs. misleading security documentation. |
| **Workflow SAST & Zero-SaaS CI/CD (`zizmor`, `jactionlint`, CodeQL, `bullfrog`)** | Pin `zizmor`, enforce `unpinned-uses` SHA pinning and `self-repository`, use open-source egress firewalling without external SaaS tokens, and run CodeQL `actions` + language queries. | `tools.toml.jinja:15-16` pins `jactionlint = "2.6.0"` and `zizmor = "1.32.0"`; `zizmor.yml.jinja:8-32` enforces `hash-pin`; Linux VM workflow jobs run `bullfrogsec/bullfrog` with zero SaaS tokens; `security.yml.jinja` runs CodeQL (`build-mode: none`), Scorecard (`cache-mode: none`), and daily `core:security`. | **None (Keep):** Zero-SaaS CI/CD simplification is live; `zizmor` `v1.33.1` is a minor patch bump managed by Renovate. | Renovate patch cadence vs. manual pin bumps. |
| **SARIF Visibility vs. Fork Safety** | Upload SARIF to Code Scanning where permissions allow (`upload: never` on fork PRs), and isolate secret-bearing or write jobs from fork PRs. | `security.yml.jinja:58,80-82` uploads CodeQL (non-fork only) and Scorecard (`main`/weekly) SARIF; `blocks/core/ci/quality.yml.jinja` and `security.yml.jinja:84-106` run `core:security` terminal-only with `contents: read`. | **Intentional (Keep):** Local parity, fork safety, and zero GHAS dependency on private repos. | Security tab aggregation vs. uniform local/CI output and private-repo compatibility. |
| **Disclosure Window vs. Project Zero "Full X"** | OpenSSF CVD Guide recommends 90-day disclosure; Project Zero moved to 90d (`2026-11-13`) -> 60d (`2027-02-02`) -> 30d (`2028-01-03`). | `community.toml.jinja:25-28` defaults to `ack_days = 7`, `triage_days = 14`, `disclosure_days = 90`; `_community.py.jinja:335-337` sets 30d fix target for Critical/High; `copier.yml:390-395` allows >=30d. | **Intentional (Confirm `D1.2`):** 90d default suits OSS volunteer teams while 30d Critical/High fix target already applies. | Maintainer sustainability vs. aggressive AI-era disclosure pressure. |
| **Web `security.txt` (`RFC 9116`)** | `/.well-known/security.txt` at domain root with mandatory `Expires:` timestamp. | Omitted across `template/` and `blocks/docs/`. | **Intentional (Keep):** Subpath GitHub Pages sites do not control domain root `/.well-known/`, and mandatory `Expires:` creates annual drift. | Web-origin discoverability vs. repo/Pages practicality. |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

In the ideal state for a template-rendered repository, every security artifact forms a single drift-checked contract: human-facing CVD rules, structured anti-slop intake forms, machine-readable OpenSSF metadata, pinned OSPS Baseline mappings, and layered local-to-CI scanners make only verifiable claims and match actual tool behavior across all enabled blocks.

- **Anti-slop CVD & structured intake:** [`.github/SECURITY.md`](https://docs.github.com/en/code-security/getting-started/adding-a-security-policy-to-your-repository) aligns with the [OpenSSF CVD Guide](https://github.com/ossf/oss-vulnerability-guide) (90-day disclosure norm, explicit scope, Safe Harbor) and pairs with `.github/VULNERABILITY_REPORT.yml` enforcing a 150-character Proof of Concept minimum ([GitHub Changelog `2026-10-01`](https://github.blog/changelog/2026-10-01-structured-forms-for-private-vulnerability-reports/)) plus an org-level fallback in `defaults/.github/`.
- **Complete Security Insights `v2.2.0` metadata:** `.github/security-insights.yml` populates `project.documentation.design` for `OSPS-SA-01` ([`ossf/security-insights` `v2.2.0`](https://github.com/ossf/security-insights/releases)) and accurately inventories every active scanner (`gitleaks`, `mise audit`, `osv-scanner`, `trivy`, `zizmor`, CodeQL, Scorecard, `cargo-deny`, `cargo-fuzz`) without hand maintenance.
- **Version-pinned, tier-labeled OSPS Baseline mapping:** `docs/project/security-baseline.md` pins [OSPS Baseline `v2026.08.28`](https://baseline.openssf.org/versions/2026-08-28), labels each control by maturity tier (`L1` / `L2` / `L3`) with the Level 2 `>= 2 maintainers` scope note, and stays drift-free against `.github/settings.toml`.
- **Non-deprecated, truthfully scoped local-to-CI scanners:** `.config/osv-scanner.toml` uses `effectiveUntil` rather than deprecated `ignoreUntil` ([`osv-scanner v2.7.1`](https://github.com/google/osv-scanner/releases/tag/v2.7.1)); `.config/gitleaks.toml` warns that global path allowlists skip whole files in `gitleaks dir` ([`gitleaks v8.30.1`](https://github.com/gitleaks/gitleaks/releases)); and `trivy.yaml`, `core:security`, and `.github/SECURITY.md` distinguish `trivy config` (Dockerfiles/K8s/Terraform/Helm) from `dclint` + `docker compose config` ([`trivy#6179`](https://github.com/aquasecurity/trivy/issues/6179)).
- **Accurate passkey and tokenless publishing claims:** `.github/SECURITY.md` reflects real registry authentication—GitHub passkeys/hardware keys (inherited by `crates.io` via GitHub OAuth) plus active registries—paired with OIDC Trusted Publishing ([GitHub npm changelog](https://github.blog/changelog/2025-12-09-npm-classic-tokens-revoked-session-based-auth-and-cli-token-management-now-available/), [Rust Blog](https://blog.rust-lang.org/2026/01/21/crates-io-development-update/), [PyPI Docs](https://docs.pypi.org/trusted-publishers/)).
- **Zero-secret fork trust boundaries & zero-SaaS CI/CD:** Pull requests from forks run with `contents: read`, zero secrets, terminal `core:security` output, `upload: never` on CodeQL, and open-source [`bullfrogsec/bullfrog`](https://github.com/bullfrogsec/bullfrog) egress firewalls reporting to `$GITHUB_STEP_SUMMARY` with zero external SaaS tokens, isolating SARIF writes, Scorecard, and publishing credentials to `main`, `v*` tags, or gated environments.

#### 2. Directory & File Structure: Current vs. Ideal

```text
Current Repo Setup (T21 Scope · Re-verified 2026-11-28)
├── template/
│   ├── .config/
│   │   ├── community.toml.jinja                         [keep - D1.2 Confirm]
│   │   ├── gitleaks.toml.jinja                          [change - G7/D3.3 Decided]
│   │   ├── osv-scanner.toml.jinja                       [change - G1/D3.1 Decided]
│   │   ├── trivy.yaml.jinja                             [change - G2/D3.2 Decided]
│   │   ├── zizmor.yml.jinja                             [keep]
│   │   ├── .pre-commit-config.yaml.jinja                [keep]
│   │   └── mise/tasks/
│   │       ├── core/lint.jinja                          [change - D3.1: B guard Decided]
│   │       ├── core/security.jinja                      [change - G2/D3.2; mise_audit_check live]
│   │       └── repo/
│   │           ├── _community.py.jinja                  [keep]
│   │           ├── _metadata.py.jinja                   [change - G3/D2.2 Decided]
│   │           └── apply.jinja                          [keep]
│   ├── .github/
│   │   ├── SECURITY.md.jinja                            [change - G2, G6, D4.3 Confirm]
│   │   ├── VULNERABILITY_REPORT.yml.jinja               [change - G4/D2.1; T19 AI fields live]
│   │   ├── settings.toml.jinja                          [keep - pr | hygiene & dependabot toggle]
│   │   └── workflows/
│   │       ├── security.yml.jinja                       [keep - G8/D3.4, daily scans + bullfrog]
│   │       ├── nightly.yml.jinja                        [keep - history moved to security.yml]
│   │       ├── dependencies.yml.jinja                   [keep - replaced renovate.yml]
│   │       └── maintenance.yml.jinja                    [keep - T19 AI_POLICY review live]
│   └── {% if 'docs' in enabled_blocks %}docs{% endif %}/  (when docs block enabled)
│       └── project/
│           ├── security.md.jinja                        [keep]
│           └── security-baseline.md.jinja               [change - G5/D1.1 Decided]
├── blocks/
│   ├── core/tools.toml.jinja                            [question - D2.3 Confirm cue vs. lean]
│   ├── core/ci/quality.yml.jinja                        [keep - G8]
│   └── oci/mise.toml.jinja                              [keep - dclint + trivy image]
├── defaults/
│   ├── SECURITY.md.jinja                                [keep]
│   └── .github/                                         [change - G4/D2.1: no PVR form]
├── docs/project/security-baseline.md                    [change - G5/D1.1; OSPS-BR-01.03 drifted]
├── docs/concepts/tooling/security-and-osps-baseline.md  [add - D4.4 Confirm]
├── src/template_tools/selfhost.py                       [change - Q3/D1.1 Decided]
└── tests/integration/
    ├── test_root_files.py                               [change - G3, G4, G5, D2.3 Confirm]
    └── test_github_files.py                             [keep]
```

```text
Ideal Target Setup (T21 Scope)
├── template/
│   ├── .config/
│   │   ├── community.toml.jinja                         [keep - D1.2]
│   │   ├── gitleaks.toml.jinja                          [change - G7: warn global paths skip dir files]
│   │   ├── osv-scanner.toml.jinja                       [change - G1: example uses effectiveUntil]
│   │   ├── trivy.yaml.jinja                             [change - G2: accurate Dockerfile/K8s/TF/Helm scope]
│   │   ├── zizmor.yml.jinja                             [keep]
│   │   ├── .pre-commit-config.yaml.jinja                [keep]
│   │   └── mise/tasks/
│   │       ├── core/lint.jinja                          [change - D3.1: B guard on active ignoreUntil]
│   │       ├── core/security.jinja                      [change - G2: accurate trivy config scope]
│   │       └── repo/
│   │           ├── _community.py.jinja                  [keep]
│   │           ├── _metadata.py.jinja                   [change - G3: emit design + optional tools]
│   │           └── apply.jinja                          [keep]
│   ├── .github/
│   │   ├── SECURITY.md.jinja                            [change - G2, G6, D4.3: OAuth, daily, updater]
│   │   ├── VULNERABILITY_REPORT.yml.jinja               [change - G4: details min_length 150 + T19 AI]
│   │   ├── settings.toml.jinja                          [keep]
│   │   └── workflows/
│   │       ├── security.yml.jinja                       [keep - daily scans + bullfrog]
│   │       ├── nightly.yml.jinja                        [keep]
│   │       ├── dependencies.yml.jinja                   [keep]
│   │       └── maintenance.yml.jinja                    [keep]
│   └── {% if 'docs' in enabled_blocks %}docs{% endif %}/  (when docs block enabled)
│       └── project/
│           ├── security.md.jinja                        [keep]
│           └── security-baseline.md.jinja               [change - G5: pinned v2026.08.28 + L1/L2/L3 column]
├── blocks/
│   ├── core/tools.toml.jinja                            [confirm - D2.3: cue vs. zero-external-dep]
│   ├── core/ci/quality.yml.jinja                        [keep - G8]
│   └── oci/mise.toml.jinja                              [keep]
├── defaults/
│   ├── SECURITY.md.jinja                                [keep]
│   └── .github/VULNERABILITY_REPORT.yml.jinja           [add - G4: org-level default PVR form]
├── docs/project/security-baseline.md                    [change - G5, Q3: ALWAYS_MANAGED sync]
├── docs/concepts/tooling/security-and-osps-baseline.md  [add - D4.4 newcomer general-approach overview]
├── src/template_tools/selfhost.py                       [change - D1.1: add ALWAYS_MANAGED entry]
└── tests/integration/
    ├── test_root_files.py                               [change - G3, G4, G5, Q2/D2.3]
    └── test_github_files.py                             [keep]
```

*(Note on `size` and optional blocks: `docs/project/security*.md` render only when `docs` is enabled; `oci` adds `hadolint`, `dclint` Compose linting, and `trivy image` via `blocks/oci/mise.toml.jinja`; `rust` adds `.config/deny.toml` and optional `cargo-fuzz`.)*

#### 3. Architecture & Execution Flows: Current vs. Ideal

**Flow 1 — Vulnerability Disclosure, Metadata & OSPS Control Flow (Current vs. Ideal):**

```mermaid
flowchart LR
    comm["community.toml and CHANGELOG"] --> repogen["mise run repo:gen"]
    repogen --> secmd["SECURITY.md with Compose, crates.io, nightly and Renovate drift"]
    repogen --> insights["security-insights.yml missing design and optional tools"]
    pvr["VULNERABILITY_REPORT.yml with T19 AI fields but no min_length"] --> ghsec["GitHub Private Reporting"]
    base["security-baseline.md unversioned and BR-01.03 root drift"] --> evals["OSPS Evaluators"]
```

```mermaid
flowchart LR
    comm["community.toml, CHANGELOG and architecture.md"] --> repogen["mise run repo:gen"]
    repogen --> secmd["SECURITY.md accurate Compose, OAuth, daily and updater prose G2 G6 D4.3"]
    repogen --> insights["security-insights.yml v2.2.0 with design and tools G3"]
    pvr["VULNERABILITY_REPORT.yml 150-char PoC, T19 AI and defaults G4"] --> ghsec["GitHub Private Reporting"]
    base["security-baseline.md pinned v2026.08.28 with L1 L2 L3 G5 Q3"] --> evals["OSPS Evaluators"]
```

**Flow 2 — Trust Boundaries & Layered Security Scanning Flow (Current vs. Ideal):**

```mermaid
flowchart LR
    pr["Local Commit or Fork PR bullfrog read-only no secrets"] --> precommit["prek gitleaks staged"]
    pr --> coresec["core:security gitleaks dir, mise_audit_check, osv ignoreUntil, trivy, zizmor"]
    pr --> codeql["CodeQL matrix upload never on forks"]
    sched["Main or Daily security.yml"] --> coresec
    sched --> sarif["CodeQL and Scorecard SARIF cache-mode none"]
    oci["oci block mise run oci:lint"] --> compose["dclint and docker compose config"]
```

```mermaid
flowchart LR
    pr["Local Commit or Fork PR bullfrog zero SaaS read-only G8"] --> precommit["prek gitleaks staged"]
    pr --> coresec["core:security gitleaks G7, mise_audit_check, effectiveUntil G1, trivy G2, zizmor"]
    pr --> lintg["core:lint Bash 3.2 ignoreUntil guard D3.1:B"]
    pr --> codeql["CodeQL matrix upload never on forks"]
    sched["Main or Daily security.yml"] --> coresec
    sched --> sarif["CodeQL and Scorecard SARIF cache-mode none"]
    oci["oci block mise run oci:lint"] --> compose["dclint and docker compose config documented G2"]
    tests["tests/integration G3 G4 G5 D2.3"] --> coresec
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Q |
| :--- | :--- | :--- | :--- | :--- |
| `.github/SECURITY.md` | `Template-managed` prose (`template/.github/SECURITY.md.jinja` -> `mise run self`) + `Derived` regions (`_community.py`) | Flow 1: CVD policy, Safe Harbor, threat model, OSPS-VM-01/02, OSPS-SA-03; `bullfrog` already updated | Fix Trivy Compose & `crates.io` passkey claims; fix `nightly` -> `daily` and conditional `dependency_updater` | **G2**, **G6**, **D4.3** |
| `.github/VULNERABILITY_REPORT.yml` | `Template-managed` (`template/.github/VULNERABILITY_REPORT.yml.jinja` -> `mise run self`) | Flow 1: GitHub Private Vulnerability Reporting form; `T19` AI fields already landed (`L69-87`) | Preserve `T19` AI fields; add `min_length: 150` on `details` PoC field | **G4**, **Q1**, **D2.1** |
| `defaults/SECURITY.md.jinja` & `defaults/.github/VULNERABILITY_REPORT.yml.jinja` | `Generator-only` (`defaults/` -> `mise run defaults`) | Flow 1: Owner `.github` org-wide default policy & PVR form; verified by `TestGithubDefaults` | Keep `SECURITY.md.jinja`; add `defaults/.github/VULNERABILITY_REPORT.yml.jinja` | **G4**, **D2.1** |
| `.github/security-insights.yml` | `Derived` (`mise run repo:gen` via `_metadata.py`) | Flow 1: OpenSSF Security Insights `v2.2.0` feed, OSPS-VM-02, OSPS-SA-01; uses root `DEVELOPING.md` (`L235`) | Emit `project.documentation.design` + `mise audit`, `trivy-container`, `cargo-fuzz` tools; confirm validation | **G3**, **Q2**, **D2.2**, **D2.3** |
| `.config/community.toml` | `Project-owned` (`Seed-once` at copy, `PROJECT_OWNED` in `selfhost.py:94`) | Flow 1: Source of contacts, `ack_days` (7), `triage_days` (14), `disclosure_days` (90), `reviewed` year | Confirm keeping 90d default (`D1.2`) and yearly review flow | **G9**, **D1.2** |
| `docs/project/security-baseline.md` & `src/template_tools/selfhost.py` | `Project-owned` currently (`docs/**`); `D1.1=A` adds page to `ALWAYS_MANAGED` | Flow 1: OSPS Baseline control mapping; currently shows `OSPS-BR-01.03` root drift | Pin `v2026.08.28`, add `Level` column (`L1`/`L2`/`L3`), sync root, add to `ALWAYS_MANAGED` | **G5**, **Q3**, **D1.1** |
| `.config/osv-scanner.toml` & `.config/mise/tasks/core/lint` | `Template-managed` (`template/.config/*.jinja` -> `mise run self`) | Flow 2: `core:security` lockfile SCA (`osv-scanner v2.7.1`) and `core:lint` static checks | Replace deprecated `ignoreUntil` example comment with `effectiveUntil` + Bash 3.2 `core:lint` guard | **G1**, **D3.1** |
| `.config/trivy.yaml` | `Template-managed` (`template/.config/trivy.yaml.jinja` -> `mise run self`) | Flow 2: `core:security` (`trivy config`) & `oci:security` (`trivy image`) | Remove inaccurate "compose files" comment; state Dockerfile/K8s/TF/Helm scope | **G2**, **D3.2** |
| `.config/gitleaks.toml` | `Template-managed` (`template/.config/gitleaks.toml.jinja` -> `mise run self`) | Flow 2: `prek` staged hook + `core:security` (`gitleaks git` + `dir`) | Add warning on global `[[allowlists]]` `paths` skipping whole files in `gitleaks dir` | **G7**, **D3.3** |
| `.config/zizmor.yml` & `.config/.pre-commit-config.yaml` | `Template-managed` (`template/.config/*.jinja` -> `mise run self`) | Flow 2: `core:security` workflow SAST (`zizmor`) and staged `prek` hooks | Keep as-is (`self-repository` already active under `jactionlint`) | **G10**, **D4.2** |
| `.config/mise/tasks/core/security` & `repo/_{community,metadata}.py`, `repo/apply` | `Template-managed` (`template/.config/mise/tasks/**` -> `mise run self`) | Flows 1 & 2: Local/CI unified security verb (`mise_audit_check` live), metadata/community generators | Update `core/security` header scope (`G2`) and `_metadata.py` (`G3`) | **G2**, **G3**, **D2.2**, **D3.2** |
| `.github/workflows/{security,nightly,dependencies,maintenance}.yml` & `blocks/core/ci/quality.yml.jinja` | `Template-managed` / `Block-fragment` | Flows 1 & 2: PR/main/weekly CodeQL, Scorecard, daily `core:security`, `bullfrog` egress firewall, `pr \| hygiene` | Keep terminal-only `core:security` and zero-SaaS CI/CD structure | **G8**, **Q4**, **D3.4** |
| `.github/settings.toml` & `.config/mise/conf.d/core.toml` | `Project-owned` (`settings.toml`) / `Seed-once` (`_skip_if_exists`, `blocks/core/tools.toml.jinja`) | Flows 1 & 2: `["ci-ok", "pr \| hygiene"]` rulesets, PVR toggle; pinned tool versions (Renovate-managed) | Keep Renovate cadence; confirm `D2.3` (`cue` vs. lean `core.toml`) | **G10**, **D2.3**, **D4.2** |
| `docs/concepts/tooling/security-and-osps-baseline.md` & `tests/integration/test_root_files.py` | `Project-owned` (Stage D concept doc) / `Generator-only` (tests) | Stage D high-level overview + CI assertions | Author newcomer-focused general-approach essay (`D4.4`); expand integration tests (`D2.3`) | **G3**–**G5**, **D2.3**, **D4.4** |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Quick wins / low-risk alignments:** Update `.config/osv-scanner.toml.jinja` + `core/lint.jinja` (`G1` / `D3.1:B`), `.config/trivy.yaml.jinja` + `core/security.jinja` + `.github/SECURITY.md.jinja` (`G2`: accurate `trivy config` vs. `dclint` Compose boundary), `.github/SECURITY.md.jinja` (`G6` & `D4.3`: GitHub OAuth for `crates.io`, gated registries, `nightly` -> `daily in security.yml`, conditional `dependency_updater`), and `.config/gitleaks.toml.jinja` (`G7`: `gitleaks dir` allowlist caveat).
- **Structural / template changes:** Extend `.config/mise/tasks/repo/_metadata.py.jinja` (`G3`: `project.documentation.design` + optional `mise audit`/`trivy-container`/`cargo-fuzz` tools), harden `.github/VULNERABILITY_REPORT.yml.jinja` (`min_length: 150` while keeping `T19` AI fields) + add `defaults/.github/VULNERABILITY_REPORT.yml.jinja` (`G4`), pin `v2026.08.28` + add `Level` tiers in `docs/project/security-baseline.md{.jinja,}` + `ALWAYS_MANAGED` (`G5` / `D1.1=A`), update `tests/integration/test_root_files.py`, and propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`.
- **Backwards compatibility & migration impact:** Zero breaking changes and no `_migrations` script needed in `copier.yml`. None of the changed files sit in `_skip_if_exists`: `copier update` updates template-managed configs/tasks directly, preserves project-authored prose outside `<!-- >>> template:... -->` markers in `.github/SECURITY.md`, and `mise run repo:gen` regenerates `.github/security-insights.yml` cleanly. Add one `CHANGELOG.md` upgrade note reminding downstream maintainers who already have `[[IgnoredVulns]]` entries to rename `ignoreUntil` to `effectiveUntil`.
- **Cross-topic dependencies & boundaries:** Aligned with completed `T01`–`T17` (`T03` `selfhost.py`, `T09`/`T15` zero-SaaS `bullfrog` + daily `security.yml` + `pr-hygiene.yml`, `T14` `dependencies.yml`, `T16` `settings.toml` `pr | hygiene` + `dependabot` toggle) and in-progress `T18`–`T20` (`T19` AI fields already landed in `VULNERABILITY_REPORT.yml.jinja` and `maintenance.yml.jinja`); leave release attestation details to `T22`, `community.toml`/`defaults/` alignment to `T24` & `T25`, and `oci` scanning tasks to `T35`.
- **What we intentionally keep as-is:** Zero-SaaS CI/CD architecture (`bullfrogsec/bullfrog`, `pr | hygiene`, daily `security.yml` scans with `mise_audit_check`); terminal-only `core:security` output (`G8` / `D3.4`); Renovate-managed `zizmor` patch updates (`G10` / `D4.2`); and omitting `RFC 9116` `/.well-known/security.txt` (`D1.3`).

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until the remaining confirmation points below are locked.

> [!NOTE]
> **Interactive Decision Studio:** Open `.renders/decision-21-security-and-osps-baseline.html` (gitignored, updated `2026-11-28`, `t21_decision_studio_v2`) to review the aligned One-Pager, Settled Defaults (`S1`–`S5`), and all 14 visual decision cards (`D1.1`–`D4.4`).

### Final Decision Status (`DECISIONS: T21` Approved `2026-11-29`)

| Decision | Topic / Artifact | Approved Pick | Status | Execution Summary |
| :--- | :--- | :--- | :--- | :--- |
| **`D1.1`** | OSPS Baseline `v2026.08.28`, `L1`/`L2`/`L3` column & `ALWAYS_MANAGED` (`G5`, `Q3`) | **`A`** | `Approved` | Applied in `security-baseline.md.jinja`, `docs/project/security-baseline.md`, `selfhost.py`, `test_root_files.py` |
| **`D1.2`** | Coordinated Disclosure SLA Window (`90d` default + `30d` Critical/High) (`G9`) | **`A`** | `Approved` | Kept `90d` default + `30d` Critical/High fix target |
| **`D1.3`** | Web Discovery `RFC 9116 /.well-known/security.txt` (`G10`) | **`A`** | `Approved` | Kept omitted; rationale documented in Stage D |
| **`D2.1`** | `VULNERABILITY_REPORT.yml` `min_length: 150` (keep `T19` AI fields) + `defaults/.github/` (`G4`) | **`A`** | `Approved` | Applied in `template/.github/VULNERABILITY_REPORT.yml.jinja`, `defaults/.github/VULNERABILITY_REPORT.yml.jinja`, tests |
| **`D2.2`** | Security Insights `v2.2.0` (`design` + `mise audit`/`trivy-container`/`cargo-fuzz`) (`G3`) | **`A`** | `Approved` | Applied via `.renders/t21-protected-patches.patch` (`_metadata.py.jinja`), regenerated `.github/security-insights.yml`, and verified in `test_root_files.py` |
| **`D2.3`** | Security Insights schema validation (`tests/` Python assertions, zero extra `cue` binary) (`G3`, `Q2`) | **`A`** | `Approved` | Applied expanded stdlib Python structural assertions in `test_root_files.py` |
| **`D3.1`** | `osv-scanner.toml` `effectiveUntil` + Bash 3.2 `core:lint` guard (`G1`) | **`B`** | `Approved` | Applied `effectiveUntil`, `CHANGELOG.md` note, and `core/lint.jinja` Bash 3.2 guard (via `.renders/t21-protected-patches.patch`) |
| **`D3.2`** | Fix Trivy Compose claims + credit `dclint`/`docker compose config` (`G2`) | **`A`** | `Approved` | Applied in `trivy.yaml.jinja`, `SECURITY.md.jinja`, and `core/security.jinja` (via `.renders/t21-protected-patches.patch`) |
| **`D3.3`** | `gitleaks.toml` `gitleaks dir` global `paths` warning comment (`G7`) | **`A`** | `Approved` | Applied in `template/.config/gitleaks.toml.jinja` |
| **`D3.4`** | Keep `core:security` terminal-only across workflows (`G8`, `Q4`) | **`A`** | `Approved` | Kept terminal-only; rationale documented in Stage D |
| **`D4.1`** | `.github/SECURITY.md` GitHub OAuth for `crates.io` + conditional registry prose (`G6`) | **`A`** | `Approved` | Applied in `template/.github/SECURITY.md.jinja` + `test_github_files.py` |
| **`D4.2`** | Keep `zizmor` Renovate-managed + Authorize `[Protected]` Stage C edits (`G10`) | **`A`** | `Approved` | Applied non-`mise/**` edits directly and applied 3 `**/.config/mise/**` hunks via `.renders/t21-protected-patches.patch` |
| **`D4.3`** | `.github/SECURITY.md` CI/CD drift (`nightly` -> `daily (security.yml)`, conditional `dependency_updater`) | **`A`** | `Approved` | Applied in `template/.github/SECURITY.md.jinja` + `test_github_files.py` |
| **`D4.4`** | Stage D Concept Doc framing (`docs/concepts/tooling/security-and-osps-baseline.md`) | **`A`** | `Approved` | Authored newcomer-first general-approach overview & cross-linked `T07`–`T20` |

### Disposition per Gap

| Gap | What Differs (Blueprint Target & Flow) | Disposition | Supporting Stage A Source | Cost to Change | Cost to Leave |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **G1** | `template/.config/osv-scanner.toml.jinja:12` uses deprecated `ignoreUntil` instead of `effectiveUntil` (Flow 2) | `Adopt (Change System)` | [`google/osv-scanner` `v2.7.1`](https://github.com/google/osv-scanner/releases/tag/v2.7.1) (`#3184`) | 1 template file (**[Protected]** `.config/osv-scanner.toml`), `mise run self` + `snapshots` (4 snapshots); zero downstream migration unless a user copied the comment | Violates standing rule to drop upstream-deprecated syntax; breaks when `osv-scanner` drops `ignoreUntil` |
| **G2** | `.github/SECURITY.md.jinja:81`, `.config/trivy.yaml.jinja:6`, and `.config/mise/tasks/core/security.jinja:10-11` claim Trivy scans Docker Compose files (Flows 1 & 2) | `Adopt (Change System)` | [`aquasecurity/trivy#6179`](https://github.com/aquasecurity/trivy/issues/6179) | 3 template files (**[Protected]** `.github/SECURITY.md`, `.config/trivy.yaml`, `.config/mise/**`), `mise run self` + `snapshots`; no downstream migration | Security policy and config comments overstate Trivy's Compose coverage |
| **G3** | `.config/mise/tasks/repo/_metadata.py.jinja:222-290` omits Security Insights `v2.2.0` `project.documentation.design` (`OSPS-SA-01`) and `mise audit` / `oci:security` / `cargo-fuzz` tool entries; tests check only basic keys (Flow 1) | `Adopt (Change System)` | [`ossf/security-insights` `v2.2.0`](https://github.com/ossf/security-insights/releases) | 1 template task (**[Protected]** `.config/mise/**`) + `tests/integration/test_root_files.py` + `mise run self` + `gen` + `snapshots`; `repo:gen` auto-updates downstream repos | Generated `security-insights.yml` misses `v2.2.0`'s explicit `OSPS-SA-01` field and active tools |
| **G4** | `.github/VULNERABILITY_REPORT.yml.jinja:44-50` lacks `min_length` on `details` (PoC), and `defaults/.github/` omits `VULNERABILITY_REPORT.yml.jinja` (Flow 1) | `Adopt (Change System)` | [GitHub Changelog `2026-10-01`](https://github.blog/changelog/2026-10-01-structured-forms-for-private-vulnerability-reports/) | 1 template file (**[Protected]** `.github/VULNERABILITY_REPORT.yml`), 1 new file in `defaults/.github/`, `tests/integration/test_root_files.py`, `mise run self` + `snapshots` | Custom form accepts empty/1-char PoCs (weaker than GitHub's 150-char default) and org defaults lack the form |
| **G5** | `docs/project/security-baseline.md{.jinja,}:17-102` omits OSPS Baseline `v2026.08.28` pin & `L1`/`L2`/`L3` labels, and `docs/**` sits in `PROJECT_OWNED` allowing drift (Flow 1) | `Adopt (Change System)` | [OSPS Baseline `v2026.08.28`](https://baseline.openssf.org/versions/2026-08-28) | 1 template doc, root `docs/project/security-baseline.md` (optional `ALWAYS_MANAGED` in `src/template_tools/selfhost.py`), `tests/integration/test_root_files.py`, `snapshots`; no downstream migration | Unversioned OSPS claims, ambiguous L2 vs. L3 controls (`OSPS-VM-05.03`/`06.02`), and drift risk |
| **G6** | `.github/SECURITY.md.jinja:84` asserts passkey/hardware-key login on `crates.io` (uses GitHub OAuth) and names registries even when no package blocks are enabled (Flow 1) | `Adopt (Change System)` | [Rust Blog `2026-01-20`](https://blog.rust-lang.org/2026/01/21/crates-io-development-update/); [GitHub npm `2025-12-09`](https://github.blog/changelog/2025-12-09-npm-classic-tokens-revoked-session-based-auth-and-cli-token-management-now-available/) | 1 template file (**[Protected]** `.github/SECURITY.md`), `mise run self` + `snapshots` (4 snapshots); no downstream migration | Factual inaccuracy about `crates.io` auth and irrelevant registry claims on `minimal`/`general` renders |
| **G7** | `.config/gitleaks.toml.jinja:7,14-16` lacks warning that global `[[allowlists]]` `paths` blind `gitleaks dir` completely across all rules in `v8.30.1` (Flow 2) | `Adopt (Change System)` | [`gitleaks/gitleaks` `v8.30.1`](https://github.com/gitleaks/gitleaks/releases) | 1 template file (**[Protected]** `.config/gitleaks.toml`), `mise run self` + `snapshots` | Downstream maintainers adding a path exemption may silently disable `gitleaks dir` on those files |
| **G8** | `core:security` prints terminal output instead of uploading SARIF to Code Scanning in `quality.yml.jinja` / `security.yml.jinja:84-106` (Flow 2) | `Keep (Document Rationale)` | Audited `quality.yml.jinja`, `security.yml.jinja:84-106` | None | None; preserves fork PR `contents: read`, private-repo parity without GHAS, and 1:1 local output |
| **G9** | Default `disclosure_days = 90` in `.config/community.toml.jinja:28` vs. Project Zero "Full X" (`90 -> 60 -> 30`) (Flow 1) | `Keep (Document Rationale)` | [OpenSSF CVD Guide](https://github.com/ossf/oss-vulnerability-guide); [Project Zero](https://googleprojectzero.blogspot.com/) | None | None; 30d Critical/High fix target already applies and `disclosure_days` is configurable (`>= 30`) |
| **G10** | `zizmor = "1.32.0"` (`v1.33.1` latest, Renovate-managed in `blocks/core/tools.toml.jinja:16`) and omitting `RFC 9116` `/.well-known/security.txt` (Flows 1 & 2) | `Keep (Document Rationale)` | [`zizmorcore/zizmor` `v1.33.1`](https://github.com/zizmorcore/zizmor/releases/tag/v1.33.1); [RFC 9116](https://www.rfc-editor.org/info/rfc9116) | None | None; Renovate updates `zizmor`, and `security.txt` fits web origins |

### Planned Stage C System Changes *(Completed)*

- [x] **G1 / D3.1:B (Flow 2)** `template/.config/osv-scanner.toml.jinja`, `CHANGELOG.md`, and `template/.config/mise/tasks/core/lint.jinja`: replaced deprecated `ignoreUntil` with `effectiveUntil`, added `CHANGELOG.md` migration note, and landed the Bash 3.2 `ignoreUntil =` lint guard via `.renders/t21-protected-patches.patch`.
- [x] **G2 / D3.2 (Flows 1 & 2)** `template/.config/trivy.yaml.jinja`, `template/.github/SECURITY.md.jinja`, and `template/.config/mise/tasks/core/security.jinja`: scoped Trivy docs to Dockerfiles/K8s/Terraform/Helm + credited `dclint` and `docker compose config`.
- [x] **G3 / D2.2 / D2.3 (Flow 1)** `template/.config/mise/tasks/repo/_metadata.py.jinja` and `tests/integration/test_root_files.py`: added `project.documentation.design` + `mise audit`/`trivy-container`/`cargo-fuzz` to `_metadata.py.jinja`, regenerated `.github/security-insights.yml`, and verified all fields in `TestGeneratedMetadata.test_security_insights`.
- [x] **G4 / D2.1 (Flow 1)** `template/.github/VULNERABILITY_REPORT.yml.jinja` and `defaults/.github/VULNERABILITY_REPORT.yml.jinja`: preserved `T19` AI fields, added `min_length: 150` on `details`, and created org default PVR form in `defaults/.github/`, verified in `TestGithubDefaults.test_render` and `test_vulnerability_report_form`.
- [x] **G5 / D1.1 (Flow 1)** `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/security-baseline.md.jinja`, `docs/project/security-baseline.md`, and `src/template_tools/selfhost.py`: pinned `OSPS Baseline v2026.08.28`, added `Level` (`L1`/`L2`/`L3`), added page to `ALWAYS_MANAGED`, updated `TestBaselinePage.test_page`.
- [x] **G6 & D4.3 (Flow 1)** `template/.github/SECURITY.md.jinja`: fixed `crates.io` GitHub OAuth + registry conditionals, `nightly` -> `daily over the full history (security.yml)`, and `dependency_updater` conditionals, verified in `test_security_policy` and `test_dependency_updater_variants`.
- [x] **G7 / D3.3 (Flow 2)** `template/.config/gitleaks.toml.jinja`: added `gitleaks dir` global `[[allowlists]]` `paths` warning comment.
- [x] Propagated via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`.

### Sign-Off Record

- **Decision Status:** `Approved`
- **Approved By:** `Mark Kurtz (DECISIONS: T21)`
- **Date:** `2026-11-29`
- **Notes:** Confirmed all 14 decisions (`D1.1=A`, `D1.2=A`, `D1.3=A`, `D2.1=A`, `D2.2=A`, `D2.3=A`, `D3.1=B`, `D3.2=A`, `D3.3=A`, `D3.4=A`, `D4.1=A`, `D4.2=A`, `D4.3=A`, `D4.4=A`; `SETTLED_OVERRIDES: none`). `.agents/hooks/guard.py` (`**/.config/mise/**`) protected the 3 `template/.config/mise/tasks/**` edits, which the maintainer applied via `.renders/t21-protected-patches.patch` followed by `mise run self && mise run gen && mise run snapshots`.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied Directly (`2026-11-29`):**
  - `template/.config/osv-scanner.toml.jinja` (`effectiveUntil` comment) & `CHANGELOG.md` (`[Unreleased]` `### Migrations` note)
  - `template/.config/trivy.yaml.jinja` (`Dockerfiles, Kubernetes, Terraform and Helm`) & `template/.config/gitleaks.toml.jinja` (`gitleaks dir` global `[[allowlists]]` `paths` warning)
  - `template/.github/SECURITY.md.jinja` (`daily over the full history (\`security.yml\`)`, conditional `dependency_updater`, `trivy` + conditional `oci` Compose tools, `crates.io` GitHub OAuth + gated registry auth)
  - `template/.github/VULNERABILITY_REPORT.yml.jinja` (`min_length: 150` on `details`, preserving `T19` AI fields) & `defaults/.github/VULNERABILITY_REPORT.yml.jinja`
  - `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/security-baseline.md.jinja` (pinned `OSPS Baseline v2026.08.28`, `>= 2 maintainers` Level `2` scope, `L1`/`L2`/`L3` column) & `src/template_tools/selfhost.py` (`docs/project/security-baseline.md` added to `ALWAYS_MANAGED`)
  - `tests/integration/test_root_files.py` (`test_security_insights` including `design`, `mise audit`, `trivy-container`, `cargo-fuzz`; `TestBaselinePage`; `TestGithubDefaults`) & `tests/integration/test_github_files.py` (`test_vulnerability_report_form`, `test_security_policy`, `test_dependency_updater_variants`)
- **Applied by Maintainer via `.renders/t21-protected-patches.patch` (`guard.py` `**/.config/mise/**`):**
  - `template/.config/mise/tasks/core/lint.jinja` (Bash 3.2 guard failing on uncommented `ignoreUntil =` in `.config/osv-scanner.toml`)
  - `template/.config/mise/tasks/core/security.jinja` (`Dockerfiles, Kubernetes, Terraform, Helm` header scope)
  - `template/.config/mise/tasks/repo/_metadata.py.jinja` (`project.documentation.design` + `mise audit`, `trivy-container`, `cargo-fuzz` tools)
  - Propagated via `mise run self && mise run gen && mise run snapshots` (`general`, `minimal`, `polyglot`, `python`)
- **Checks Run:**
  - `.venv/bin/pytest tests/integration/test_root_files.py tests/integration/test_github_files.py -k "not full and not pairwise"` -> `1015 passed, 21 skipped` in `281.25s`
  - `mise run format --check && mise run self --check && mise run check` -> exit `0` (`self-hosted files are current`, `ruff` & `ty` passed, `249` unit tests passed, `core:lint` `0` errors / `0` warnings / `agents:verify: agent-ready`, `lychee --offline` `816 OK, 0 Errors`)

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/tooling/security-and-osps-baseline.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile; newcomer-first general approach & rationale per `D4.4=A`)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, `.config/vale/styles/config/vocabularies/Project/accept.txt` (`Bugcrowd`), [PRD](../docs-deep-dives-prd.md) (`T21` -> `Done`, `21 / 44`)
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [x] `mise run format --check && mise run check`
  - [x] `mise run docs:build` (`0` errors; updated `llms.txt` and `llms-full.txt`)
  - [x] `mise run docs:links && mise run docs:prose` (`10693 OK, 0 Errors`; `✔ 0 errors, 0 warnings and 0 suggestions in 67 files`)
  - [x] `mise run self --check` (`self-hosted files are current`)

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
