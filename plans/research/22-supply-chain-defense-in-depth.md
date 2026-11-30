<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T22` — End-to-End Supply-Chain Defense & SLSA

- **Task ID:** `T22` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/tooling/supply-chain-defense-in-depth.md`
- **Priority / Scope:** `P2` · `R+O`
- **Current Stage:** `Done` *(Stages A–D complete and verified `2026-11-29`; `.renders/t22-protected-patches.patch` applied by maintainer)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** `Approved (DECISIONS: T22-R2)`

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Modern software supply-chain security is no longer treated as a single check at release time (such as running an SCA scanner or signing a tarball at the end). Because attackers actively target the earliest, lowest-privilege steps of the lifecycle—malicious upstream releases in the first hours after publication, `preinstall`/`postinstall` hooks, poisoned CI caches, mutable Git tags, and long-lived CI publishing tokens—industry consensus structures defense as **five sequential containment layers** across ingest, locking, CI execution, publishing, and consumer verification:

- **Layer 1 — Ingest & Resolution Controls (Cooldowns, Script Lockdown, Source Lockdown):**
  - **Dependency cooldowns at both the updater and native package-manager layers:** Most malicious package releases (account takeovers, credential-stealing worms) are detected and yanked within hours to a few days ([pnpm Supply-Chain Security](https://pnpm.io/supply-chain-security); [Rust `1.100.0` Blog](https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/)). Relying solely on Renovate/Dependabot cooldowns leaves human developers and unpinned local installs unprotected; modern practice enforces cooldowns natively in the package managers too (`uv` relative `exclude-newer`, `pnpm` `minimumReleaseAge`, Cargo `global-min-publish-age`, `mise` `minimum_release_age`), paired with fast-path security overrides (`vulnerabilityAlerts` / `exclude-newer-package` / `minimumReleaseAgeExclude`) when a patched CVE must bypass the wait.
  - **Install-script and non-registry source lockdown:** Arbitrary lifecycle scripts (`preinstall`/`postinstall`) and exotic dependency sources (Git URLs, raw remote tarballs, unknown registries) are disabled by default and restricted via explicit allowlists (`pnpm` `strictDepBuilds: true` + `allowBuilds`, `blockExoticSubdeps: true`, `trustPolicy: no-downgrade`; `.npmrc` / npm CLI `--allow-git` / `--allow-remote` / `--allow-file` / `--allow-directory`; `cargo-deny` `unknown-registry = "deny"` and `unknown-git = "deny"`).
- **Layer 2 — Reproducible Locking Across Code, Toolchains, and CI Actions:**
  - **Strict lockfile enforcement across every ecosystem and tool runner:** Every dependency graph—runtime packages (`uv.lock` or PEP 751 `pylock.toml`, `Cargo.lock`, `pnpm-lock.yaml`), developer/CI binaries (`mise.lock` with multi-platform SHA-256 checksums and Sigstore/GitHub attestation provenance), and CI workflow dependencies (`.github/workflows/actions.lock` via [`gh-actions-lock`](https://github.com/github/gh-actions-lock))—is committed and enforced in strict locked mode (`--locked` / `--frozen-lockfile` / `MISE_LOCKED`).
- **Layer 3 — CI Execution & Cache Isolation:**
  - **Untrusted code isolation, SHA pinning, and token-enforced cache boundaries:** Workflows start with `permissions: {}`, pin every third-party action to a full 40-hex commit SHA (`sha_pinning_required = true`), restrict outbound network egress with eBPF auditing/blocking (`step-security/harden-runner`), and separate cache trust tiers using GitHub Actions' token-enforced [`cache-mode`](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax) (`read` on PRs, `write` on `main`, and `none` on release/publish/updater jobs so a poisoned cache can never reach a release artifact).
- **Layer 4 — Zero-Static-Secret Publishing, Provenance, and Immutability:**
  - **OIDC Trusted Publishing and human staging/approval gates:** Long-lived static publishing tokens (`PYPI_*`, `NPM_TOKEN`, `CARGO_REGISTRY_TOKEN`) are eliminated in favor of OIDC Trusted Publishing across [PyPI](https://peps.python.org/pep-0740/), [crates.io](https://blog.rust-lang.org/2025/07/11/crates-io-development-update-2025-07/), [npm Staged Publishing](https://github.blog/changelog/2026-05-22-staged-publishing-and-new-install-time-controls-for-npm/), and GHCR, backed by protected GitHub `environment` reviewers and registry-enforced 2FA staging queues.
  - **SLSA Build L2 provenance, SBOMs, and Immutable Releases:** Hosted CI emits Sigstore-keyless in-toto provenance and SBOM attestations via [`actions/attest@v4`](https://github.com/actions/attest/releases/tag/v4.2.2), publishes `SHA256SUMS`, and enables [GitHub Immutable Releases](https://github.blog/changelog/2025-10-28-immutable-releases-are-now-generally-available/) (`draft -> upload -> publish`) so neither assets nor release tags can be modified or repointed after release.
- **Layer 5 — Strict Consumer Verification:**
  - **Policy-pinned verification, not bare signature checks:** Downstream consumers and release guides verify not just that *some* workflow in a repo signed an artifact, but which exact signer workflow, tag ref, and runner environment produced it (`gh attestation verify --repo ... --signer-workflow ... --source-ref ... --deny-self-hosted-runners`), alongside `sha256sum --check` and registry verification (`npm audit signatures`, PyPI PEP 740 provenance).

### Authoritative Specifications, Standards & Frameworks

- **[SLSA `v1.2`](https://slsa.dev/blog/2025/11/announce-slsa-v1.2) (`2025-11-24`, [What's New](https://slsa.dev/spec/v1.2/whats-new), [Build Track Basics](https://slsa.dev/spec/v1.2/build-track-basics)):** Current SLSA specification, backwards-compatible with `v1.1`, adding the normative **Source Track** alongside the **Build Track**. Build L2 requires signed provenance generated by a hosted build platform (protecting against post-build tampering); Build L3 requires hardened, isolated build platforms protecting against tampering during the build. Note: [`slsa-framework/slsa-github-generator`](https://raw.githubusercontent.com/slsa-framework/slsa-github-generator/main/README.md) (`v2.1.0`, `2025-02-27`) is explicitly **no longer actively maintained** and directs users to GitHub Artifact Attestations.
- **[OpenSSF OSPS Baseline `v2026.08.28`](https://baseline.openssf.org/versions/2026-08-28) (`2026-08-28`):** Defines concrete repository supply-chain controls across Access Control (`OSPS-AC-04.01` least-privilege CI), Build & Release (`OSPS-BR-01` through `OSPS-BR-07`: metadata sanitization, secret isolation from untrusted PR code, unique release tags, HTTPS/tamper-resistant distribution, standard dependency tools/lockfiles, signed or hashed release assets, secret scanning), and Quality (`OSPS-QA-02.01` dependency list).
- **[`actions/attest`](https://github.com/actions/attest/releases/tag/v4.2.2) (`v4.2.2`, `2026-08-04`; [`README.md`](https://raw.githubusercontent.com/actions/attest/main/README.md), [`src/sbom.ts`](https://raw.githubusercontent.com/actions/attest/main/src/sbom.ts), [`src/attest.ts`](https://raw.githubusercontent.com/actions/attest/main/src/attest.ts)) & [`actions/attest-sbom` Deprecation](https://raw.githubusercontent.com/actions/attest-sbom/main/README.md):** Consolidated provenance and SBOM attestation action (replacing deprecated `actions/attest-build-provenance` and `actions/attest-sbom`). Two verified implementation constraints matter directly for workflows:
  1. `src/sbom.ts` accepts only **SPDX 2.x JSON** (`spdxVersion` + `SPDXID`, mapped to `https://spdx.dev/Document/v<version>`) or **CycloneDX JSON** (`bomFormat` + `serialNumber` + `specVersion`, mapped to `https://cyclonedx.org/bom`); **SPDX 3.0 JSON-LD is rejected**.
  2. `src/attest.ts` uses `artifact-metadata: write` when `push-to-registry: true` and `create-storage-record: true` (the default) under a GitHub Organization owner, emitting workflow warnings if that permission is missing.
- **[GitHub CLI `gh attestation verify`](https://cli.github.com/manual/gh_attestation_verify) (`cli/cli` `v2.105.0`, `2026-11-18`):** Supports `--signer-workflow` (mandatory when verifying reusable workflows), `--source-ref`, `--deny-self-hosted-runners` (rejects self-hosted builder attestations), and `--predicate-type` (defaults to SLSA provenance v1; verifies SBOM predicates when specified).
- **[GitHub Immutable Releases](https://github.blog/changelog/2025-10-28-immutable-releases-are-now-generally-available/) (GA `2025-10-28`):** Permanently locks published release assets and their Git tag against modification or deletion and issues a release attestation, requiring a draft -> upload -> publish flow.
- **[GitHub Actions `cache-mode`](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax) & [`github/gh-actions-lock`](https://raw.githubusercontent.com/github/gh-actions-lock/main/README.md) (`0.5.1`, `2026-11-19`):** `cache-mode` (`none | read | write | write-only`) enforces token-scoped cache permissions at workflow or job level, preventing jobs from overriding read/write boundaries. `gh-actions-lock` maintains `.github/workflows/actions.lock` for direct and transitive actions (`--verify` for online CI provenance checks; `--verify-local` for offline coverage checks; composite `./...` actions require either `--ignore-local-actions` or `$/...` migration).
- **[PEP 740](https://peps.python.org/pep-0740/) (Final `2024-07-17`) & [PEP 751](https://peps.python.org/pep-0751/) (Final `2025-03-31`):** PEP 740 defines index-hosted digital attestations on PyPI (with `attestation-identities` also referenced in PEP 751 `pylock.toml`); PEP 751 standardizes a multi-tool `pylock.toml` lockfile format alongside tool-native lockfiles like `uv.lock`.
- **[`uv` `exclude-newer` & `exclude-newer-package`](https://docs.astral.sh/uv/reference/settings/) (`uv` `0.13.10`, `2026-11-24`):** Supports RFC 3339 timestamps, friendly durations (`"7 days"`, `"24 hours"`), and ISO 8601 durations (`"P7D"`) compared against individual artifact upload timestamps on the index, with per-package exemptions (`exclude-newer-package = { pkg = false }`).
- **[Rust `1.100.0` Cargo `min-publish-age`](https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/) (`2026-11-12`), [crates.io Trusted Publishing](https://blog.rust-lang.org/2025/07/11/crates-io-development-update-2025-07/) (`2025-07-11`), & [`cargo-deny`](https://embarkstudios.github.io/cargo-deny/checks/advisories/cfg.html) (`0.22.1`, `2026-11-24`):** Rust `1.100.0` stabilized Cargo dependency cooldowns via `[registry] global-min-publish-age = "3 days"` in `.cargo/config.toml` (using index `pubtime` fields, overridable via `CARGO_RESOLVER_INCOMPATIBLE_PUBLISH_AGE=allow`; `Cargo.lock` entries are exempt, `cargo install` ignores it). `cargo-deny` v2 defaults `unmaintained = "workspace"` and `unsound = "workspace"`, supports `yanked = "deny"`, `unknown-registry = "deny"`, `unknown-git = "deny"`, and expiry-dated advisory ignores (`expiry = "YYYY-MM-DD"`).
- **[npm Classic Token Revocation](https://github.blog/changelog/2025-12-09-npm-classic-tokens-revoked-session-based-auth-and-cli-token-management-now-available/) (`2025-12-09`), [npm Staged Publishing & `--allow-*`](https://github.blog/changelog/2026-05-22-staged-publishing-and-new-install-time-controls-for-npm/) (`2026-05-22`), & [`pnpm` Supply-Chain Security](https://pnpm.io/supply-chain-security) (`v12.23.0`, `2026-11-22`):** npm permanently revoked all classic tokens on `2025-12-09`, shipped Staged Publishing (`npm stage publish` in `npm >= 11.15.0`) requiring 2FA approval (`npm stage approve`), and added `--allow-git`, `--allow-file`, `--allow-remote`, and `--allow-directory` install source controls. `pnpm` ships `strictDepBuilds` (default on), `blockExoticSubdeps` (default on), `minimumReleaseAge` (default `1440` minutes), `trustPolicy: no-downgrade`, and warns that `pnpm-lock.yaml` can be a **two-document YAML file** (`---` headers) where naive parsers miss dependencies.
- **[`mise` Lockfile & Settings](https://mise.jdx.dev/configuration/settings.html) (`v2026.11.14`, `2026-11-24`):** `mise.lock` (v4) records URLs, SHA-256 checksums, and provenance (`github-attestations`, `cosign`, `minisign`) per platform; `minimum_release_age` defaults to `"24h"`; `aqua.github_attestations` defaults to `true`; `locked` defaults to `false` (`MISE_LOCKED=true` forces resolution strictly from `mise.lock`, paired with `locked_require_checksum`).
- **[Renovate Configuration Options](https://docs.renovatebot.com/configuration-options/) (`44.261.2`, `2026-11-24`):** Provides `minimumReleaseAge`, `minimumReleaseAgeBehaviour` (`timestamp-required` vs `timestamp-optional`), `minimumReleaseAgePackageManagerSync` (syncing cooldowns with package manager configs), `osvVulnerabilityAlerts`, and `ghActionsLock` constraints for updating `.github/workflows/actions.lock`.
- **[Docker Hardened Images (`dhi.io`)](https://docs.docker.com/dhi/):** Community catalog under Apache-2.0 provides distroless non-root images with near-zero CVEs, verifiable SBOMs, and SLSA Build L3 provenance.

#### Current State of Repository Tooling (Verified `2026-11-24`)

| Tool / Action | Repo Pin | Latest Verified (`2026-11-24`) | Status / Notes |
| :--- | :--- | :--- | :--- |
| `actions/attest` | `v4.2.2` | `v4.2.2` (`2026-08-04`) | **Current.** Replaces deprecated `attest-build-provenance` / `attest-sbom`. |
| `github/gh-actions-lock` | `0.5.1` | `0.5.1` (`2026-11-19`) | **Current.** |
| `step-security/harden-runner` | `v2.23.0` | `v2.23.0` (`2026-11-18`) | **Current.** Linux eBPF egress auditing/blocking. |
| `renovatebot/github-action` | `v46.3.14` | `v46.3.15` (`2026-11-24`) | Minor patch lag (released today); Renovate-managed. |
| `pypa/gh-action-pypi-publish` | `v1.14.3` | `v1.14.3` (`2026-10-22`) | **Current.** OIDC + PEP 740 on by default. |
| `rust-lang/crates-io-auth-action` | `v1.0.6` | `v1.0.6` (`2026-10-21`) | **Current.** |
| `docker/build-push-action` | `v7.4.0` | `v7.4.0` (`2026-09-15`) | **Current.** |
| `ossf/scorecard-action` | `v2.6.0` | `v2.6.0` (`2026-11-19`) | **Current.** |
| `jdx/mise` (`min_version`) | `2026.11.0` | `v2026.11.14` (`2026-11-24`) | Current baseline floor; latest adds `cache.sandbox`. |
| `uv` | `0.13.9` | `0.13.10` (`2026-11-24`) | Minor patch lag (released today); Renovate-managed. |
| `pnpm` | `12.21.0` | `12.23.0` (`2026-11-22`) | Minor patch lag; Renovate-managed. |
| `npm` (`npm:npm`) | `12.2.3` | `12.2.3` (`latest` dist-tag) | **Current.** |
| `Rust` (`RUST_STABLE`) | `1.100.0` | `1.100.0` (`2026-11-12`) | **Current.** Stabilizes Cargo `min-publish-age`. |
| `cargo-deny` | `0.22.0` | `0.22.1` (`2026-11-24`) | Minor patch lag (released today); Renovate-managed. |
| `osv-scanner` | `2.7.1` | `v2.7.1` (`2026-11-09`) | **Current.** |
| `trivy` | `0.76.2` | `v0.76.2` (`2026-11-05`) | **Current.** |
| `syft` | `1.57.2` | `v1.57.2` (`2026-11-16`) | **Current.** |
| `zizmor` | `1.32.0` | `v1.33.1` (`2026-11-22`) | Minor version lag; Renovate-managed. |
| `gitleaks` | `8.30.1` | `v8.30.1` (`2026-03-21`) | **Current.** |
| *Alternatives:* `slsa-github-generator` / `cosign` / `cli/cli` | — | `v2.1.0` (`2025-02-27`) / `v3.1.5` (`2026-11-24`) / `v2.105.0` (`2026-11-18`) | `slsa-github-generator` is **unmaintained**; `cosign` & `gh` active. |

### Common Production Setups & Trade-Off Patterns

| Decision Area | `markurtz/template` Choice | Main Alternative(s) & Strongest Case For Each | Trade-Offs & Failure Modes |
| :--- | :--- | :--- | :--- |
| **Provenance level** | SLSA Build L2 via `actions/attest@v4.2.2` on GitHub-hosted runners. | **SLSA Build L3** via isolated reusable builder (`slsa-github-generator` or self-hosted isolated builder): prevents tampering *during* the build step itself. | `slsa-github-generator` is **unmaintained** (`2025-02-27`); building a custom Build L3 reusable builder per ecosystem is heavy, whereas `actions/attest` gives zero-maintenance Build L2 across every ecosystem. |
| **Signing mechanism** | Sigstore keyless GitHub Artifact Attestations + `SHA256SUMS` + registry OIDC provenance. | **Cosign (`v3.1.5`) or GPG detached signatures** (`cli/cli`, `jdx/mise`): verifies offline or across non-GitHub mirrors and Linux package repos (`apt`/`rpm`). | GPG requires private key custody and passphrase rotation in CI secrets; Cosign adds key/OCI management unless paired with OIDC, whereas `gh attestation verify` requires `gh` and GitHub's bundle store (though bundles work offline via `--bundle`). |
| **SBOM format** | Dual SPDX: `spdx-json@3.0` sidecars for all assets + `spdx-json@2.3` for `actions/attest` on source archive only. | **CycloneDX JSON** (`syft -o cyclonedx-json`) or **SPDX 2.3 everywhere**: one format accepted natively by `actions/attest@v4` (`src/sbom.ts`). | Dual SPDX splits outputs and leaves non-source assets (wheels, CLI binaries, desktop bundles) without attested SBOM predicates until `actions/attest` supports SPDX 3.0. |
| **Dependency updater & cooldowns** | Self-hosted `renovate.yml` with Bots App + 3d/7d/14d `minimumReleaseAge` + `osvVulnerabilityAlerts`. | **GitHub Dependabot** with native `cooldown` (`zizmorcore/zizmor`) and native `actions.lock` PR updates. | Dependabot updates `actions.lock` natively and needs no `BOTS_APP_*` secrets, but lacks Renovate's `postUpgradeTasks` (`mise run gen` for `NOTICE`), `mise`/`copier` managers, and fine-grained automerge grouping. |
| **Malware & audit scanning** | Static CVE/advisory/policy checks (`osv-scanner`, `cargo-deny`, `trivy`, `zizmor`, `gitleaks`) + cooldowns + script lockdown. | **Behavioral / supply-chain firewalls** (Socket, Snyk, Aikido) or **human supply-chain audits** (`cargo-vet`): catch zero-day malware before any CVE or OSV advisory exists. | Static scanners only catch *known* advisories (why cooldowns and `strictDepBuilds` are essential); behavioral SaaS scanners add external accounts/tokens and false positives; `cargo-vet` requires maintainer audit-sharing overhead. |
| **Build environment reproducibility** | Native lockfiles (`uv.lock`, `Cargo.lock`, `pnpm-lock.yaml`) + `mise.lock` + pinned GitHub-hosted runner labels + DHI base images. | **Nix flakes or Bazel hermetic builds**: bit-for-bit reproducible builds independent of host OS packages and runner images. | Nix/Bazel impose a steep learning curve and break native Python/Rust/Node contributor ergonomics; lockfiles + `mise.lock` + pinned runners achieve strong practical reproducibility with standard tools. |
| **Python lockfile format** | `uv.lock` (single lockfile across root package + workspace members). | **PEP 751 `pylock.toml`** (ratified `2025-03-31`): standard cross-tool lockfile supporting `attestation-identities` and `upload-time` fields. | `uv.lock` supports `uv` workspaces and fast resolution seamlessly; `pylock.toml` exports cleanly when downstream distributors want tool-agnostic installs. |

### Open-Source Repository Benchmarks (Read Directly from Live Files on `2026-11-24`)

1. **[`astral-sh/uv`](https://github.com/astral-sh/uv/blob/main/.github/workflows/release.yml):** Sets `ACTIONS_CACHE_MODE: none` and `UV_LOCKED: 1` globally in `release.yml`, uses reusable signing/publishing workflows (`$/...`), requires an isolated 2FA `release-gate` environment, uses `actions/attest-build-provenance` + `uv publish` (PyPI OIDC) + `crates-io-auth-action`, and mints scoped tokens via an in-house OIDC `simple-token-service`.
2. **[`astral-sh/ruff`](https://github.com/astral-sh/ruff/blob/main/.github/workflows/release.yml):** Uses `workflow_dispatch` release pipelines, verifies downloaded `cargo-dist` archive SHA-256 checksums explicitly before running `dist`, and routes binary signing through dedicated reusable signing workflows.
3. **[`zizmorcore/zizmor`](https://github.com/zizmorcore/zizmor/blob/main/.github/dependabot.yml) & [`release.yml`](https://github.com/zizmorcore/zizmor/blob/main/.github/workflows/release.yml):** Enforces a uniform `cooldown: default-days: 7` across `uv`, `cargo`, `github-actions`, and `docker` in `.github/dependabot.yml`; uses `permissions: {}` top-level in `release.yml`, drafts the release first, then fans out to reusable workflows for `actions/attest`, PyPI OIDC, crates.io OIDC, and Docker attestation (pulling published wheels from PyPI for the Docker image).
4. **[`pnpm/pnpm`](https://github.com/pnpm/pnpm/blob/main/.config/pnpm/policies.yaml) & [`release.yml`](https://github.com/pnpm/pnpm/blob/main/.github/workflows/release.yml):** Defines supply-chain policies centrally in `.config/pnpm/policies.yaml` (`allowBuilds`, `minimumReleaseAge`, `minimumReleaseAgeExcludePrune: true`, `trustPolicy: no-downgrade`, `trustPolicyExclude`, `trustPolicyIgnoreAfter: 10080`), sets `enablePrePostScripts: false` and `lockfile.includeResolutionSettings: true` in `pnpm-workspace.yaml`, disables cache restore in release jobs (`restore-cache: false` with an explicit cache-poisoning comment), and publishes via `pnpm publish --provenance` with `id-token: write` plus `actions/attest-build-provenance@v4.2.2`.
5. **[`jdx/mise`](https://github.com/jdx/mise/blob/main/mise.toml) & [`release.yml`](https://github.com/jdx/mise/blob/main/.github/workflows/release.yml):** Uses `mise.toml` with explicit per-tool `minimum_release_age = "0s"` overrides only for first-party/trusted tools (`hk`, `tak`, `usage`) while keeping the global `24h` default for third-party tools, and runs `actions/attest@v4.2.2` over release artifacts and `SHASUMS256.txt` before publishing.
6. **[`cli/cli`](https://github.com/cli/cli/blob/trunk/.github/workflows/deployment.yml):** Pairs `actions/attest@v4.2.2` with GPG detached signatures (for `apt`/`rpm` metadata) and `shasum -a 256` checksums inside a gated `production` environment.
7. **[`sigstore/sigstore-python`](https://github.com/sigstore/sigstore-python/blob/main/pyproject.toml) & [`release.yml`](https://github.com/sigstore/sigstore-python/blob/main/.github/workflows/release.yml):** Enforces native Python dependency cooldowns directly in `pyproject.toml` (`exclude-newer = "P7D"`, `exclude-newer-package = { certifi = false }`), explicitly sets `enable-cache: false` in `release.yml` to prevent cache poisoning, and uses `actions/attest-build-provenance@v4.2.2` + `pypa/gh-action-pypi-publish@v1.14.3`.
8. **[`EmbarkStudios/cargo-deny`](https://github.com/EmbarkStudios/cargo-deny/blob/main/deny.toml):** Configures strict `[advisories]` (`unmaintained = "all"`, `unsound = "all"`), `[bans]` (`multiple-versions = "deny"`, `wildcards = 'deny'`), and `[sources]` (`unknown-registry = "deny"`, `unknown-git = "deny"`).

### Failure Modes, Incidents & Empirical Evidence

- **`xz-utils` (`CVE-2024-3094`, disclosed `2024-03-29`, [Openwall Advisory](https://www.openwall.com/lists/oss-security/2024/03/29/4)):** A long-term maintainer inserted an obfuscated backdoor into release tarballs (absent from Git source) that subverted `sshd` authentication via build-script injection. *Lesson:* Source archives must be generated directly from audited Git tags (`git archive`), and release artifacts must carry provenance linking back to the exact Git commit and CI workflow.
- **Ultralytics PyPI wheel compromise (`2024-12-05`, [`ultralytics/ultralytics#18027`](https://github.com/ultralytics/ultralytics/issues/18027)):** Attackers injected an XMRig cryptominer into `ultralytics==8.3.41` wheels on PyPI while the GitHub `v8.3.41` tag remained clean, exploiting CI/cache trust boundaries. *Lesson:* Release jobs must forbid shared caches (`cache-mode: none`) and bind published distributions to OIDC Trusted Publishing and PEP 740 attestations.
- **`reviewdog/action-setup` compromise (`CVE-2025-30154` / [`GHSA-qmg3-hpqr-gqvc`](https://github.com/advisories/GHSA-qmg3-hpqr-gqvc), `2025-03-11`):** Compromised `reviewdog/action-setup@v1` dumped CI secrets to workflow logs, cascading into downstream actions (`action-shellcheck`, `action-typos`, etc.) **regardless of how consumers pinned the downstream action**. *Lesson:* Transitive action dependencies require lockfiles (`gh-actions-lock`), jobs must carry minimal secrets (`permissions: {}`, environment isolation), and egress blocking (`harden-runner`) limits exfiltration.
- **`tj-actions/changed-files` compromise (`CVE-2025-30066` / [`GHSA-mrrh-fwg8-r2c3`](https://github.com/advisories/GHSA-mrrh-fwg8-r2c3), `2025-03-14`–`2025-03-15`):** Attackers retroactively repointed mutable version tags (`<= 45.0.7`) to a secret-dumping commit across >23,000 repositories. *Lesson:* Full 40-hex commit SHA pinning (`sha_pinning_required = true`) and workflow lockfiles prevent silent tag mutability.
- **"Shai-Hulud" npm worm ([CISA Alert `2025-09-23`](https://www.cisa.gov/news-events/alerts/2025/09/23/widespread-supply-chain-compromise-impacting-npm-ecosystem)):** A self-replicating worm compromised >500 npm packages, harvested GitHub PATs and AWS/GCP/Azure keys from build environments via install hooks, exfiltrated them, and republished downstream packages. *Lesson:* Eliminate static tokens, disable dependency install scripts (`strictDepBuilds: true`), and enforce release-age cooldowns (`minimumReleaseAge`).
- **Trivy ecosystem compromise (`CVE-2026-33634` / [`GHSA-69fq-xp46-6x23`](https://github.com/advisories/GHSA-69fq-xp46-6x23), `2026-03-19`–`2026-03-23`):** Attackers used compromised credentials to publish a malicious `trivy` `v0.69.4` release, force-push 76 of 77 tags in `aquasecurity/trivy-action`, replace all 7 tags in `aquasecurity/setup-trivy`, and push malicious DockerHub `v0.69.5`/`v0.69.6` images. *Lesson:* GitHub Immutable Releases, protected tag rulesets, SHA pinning, digest-pinned container images, and short-lived OIDC/App tokens stop post-release asset and tag tampering.

### What Changed in the Last 12 Months (`2025-11-24` – `2026-11-24`)

1. **SLSA `v1.2` released (`2025-11-24`):** Promoted the normative Source Track alongside Build Track L0–L3; `slsa-github-generator` (`v2.1.0`) is unmaintained in favor of GitHub Artifact Attestations.
2. **npm classic tokens permanently revoked (`2025-12-09`):** Classic npm tokens ceased authenticating; OIDC Trusted Publishing and short-lived granular/session auth became mandatory.
3. **`actions/attest` v4 consolidation (`2026-02-25`–`2026-08-04`):** `actions/attest` (`v4.2.2`) unified provenance and SBOM attestation while `actions/attest-sbom` was deprecated.
4. **Trivy ecosystem supply-chain compromise (`2026-03-19`):** `CVE-2026-33634` demonstrated active tag force-push and release-asset hijacking even in major security tooling.
5. **npm Staged Publishing GA & `--allow-*` source flags (`2026-05-22`):** Added registry-side 2FA staging queues (`npm stage publish`, `npm >= 11.15.0`) and `--allow-{file,remote,directory,git}` install-source locks.
6. **OpenSSF OSPS Baseline `v2026.08.28` (`2026-08-28`):** Updated baseline controls for CI isolation, lockfiles, and release integrity.
7. **Cargo native dependency cooldowns stabilized in Rust `1.100.0` (`2026-11-12`):** `[registry] global-min-publish-age` became stable in Cargo, joining `uv` relative `exclude-newer`, `pnpm` `minimumReleaseAge` + `trustPolicy`, and `mise` `minimum_release_age` (`24h` default).
8. **`github/gh-actions-lock` (`0.5.1`, `2026-11-19`) & `pnpm` `12.23.0` (`2026-11-22`):** Transitive workflow lockfiles (`actions.lock`) and `pnpm` v12 supply-chain defaults (`strictDepBuilds`, `blockExoticSubdeps`, `trustPolicy`, two-document lockfiles) matured into standard practice.

### Verified Primary Sources & General References

Every source below was opened and verified directly in this session on `2026-11-24`.

| Source / Spec | Type | Version / Date | Accessed On | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| SLSA `v1.2` Announcement & What's New | Spec / Blog | `v1.2` (`2025-11-24`) | 2026-11-24 | <https://slsa.dev/blog/2025/11/announce-slsa-v1.2> | SLSA v1.2 release date, Source Track addition, backwards compatibility with v1.1 |
| SLSA `v1.2` Build Track Basics | Spec | `v1.2` (`2025-11-24`) | 2026-11-24 | <https://slsa.dev/spec/v1.2/build-track-basics> | Build Track levels L0–L3 and hosted vs isolated builder guarantees |
| `slsa-framework/slsa-github-generator` README | Repo Docs | `v2.1.0` (`2025-02-27`) | 2026-11-24 | <https://raw.githubusercontent.com/slsa-framework/slsa-github-generator/main/README.md> | Unmaintained notice recommending GitHub Artifact Attestations |
| OpenSSF OSPS Baseline | Spec | `v2026.08.28` (`2026-08-28`) | 2026-11-24 | <https://baseline.openssf.org/versions/2026-08-28> | `OSPS-AC-04.01`, `OSPS-BR-01`–`07`, `OSPS-QA-02.01` controls |
| `actions/attest` Release, `src/sbom.ts`, `src/attest.ts` | Repo / Source | `v4.2.2` (`2026-08-04`) | 2026-11-24 | <https://github.com/actions/attest/releases/tag/v4.2.2> | SPDX 2.x / CycloneDX check (`src/sbom.ts`); `artifact-metadata: write` (`src/attest.ts`) |
| `actions/attest-sbom` README | Repo Docs | `v4` (`2026-03-18`) | 2026-11-24 | <https://raw.githubusercontent.com/actions/attest-sbom/main/README.md> | Deprecation notice in favor of `actions/attest` |
| GitHub CLI `gh attestation verify` Manual | Official Docs | `v2.105.0` (`2026-11-18`) | 2026-11-24 | <https://cli.github.com/manual/gh_attestation_verify> | `--signer-workflow`, `--source-ref`, `--deny-self-hosted-runners`, `--predicate-type` |
| GitHub Immutable Releases GA Changelog | Official Blog | GA (`2025-10-28`) | 2026-11-24 | <https://github.blog/changelog/2025-10-28-immutable-releases-are-now-generally-available/> | Immutable assets/tags and automatic release attestations |
| GitHub Actions Workflow Syntax (`cache-mode`) | Official Docs | Living | 2026-11-24 | <https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax> | Token-enforced `cache-mode` (`none`, `read`, `write`, `write-only`) |
| `github/gh-actions-lock` README & Release | Repo / Release | `0.5.1` (`2026-11-19`) | 2026-11-24 | <https://raw.githubusercontent.com/github/gh-actions-lock/main/README.md> | `actions.lock` modes (`--verify`, `--verify-local`), transitive pinning, `./...` vs `$/...` |
| PEP 740 & PEP 751 | Standards | `2024-07-17` / `2025-03-31` | 2026-11-24 | <https://peps.python.org/pep-0740/> | PyPI digital attestations (`pep-0740`); standardized `pylock.toml` (`pep-0751`) |
| `uv` Reference Settings | Official Docs | `0.13.10` (`2026-11-24`) | 2026-11-24 | <https://docs.astral.sh/uv/reference/settings/> | `exclude-newer` relative durations and `exclude-newer-package` overrides |
| Rust `1.100.0` Release Blog | Official Blog | `1.100.0` (`2026-11-12`) | 2026-11-24 | <https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/> | Stable Cargo `global-min-publish-age`, `pubtime` requirement, env override |
| crates.io Trusted Publishing Update | Official Blog | `2025-07-11` | 2026-11-24 | <https://blog.rust-lang.org/2025/07/11/crates-io-development-update-2025-07/> | OIDC Trusted Publishing for crates.io |
| `cargo-deny` Configuration Docs | Official Docs | `0.22.1` (`2026-11-24`) | 2026-11-24 | <https://embarkstudios.github.io/cargo-deny/checks/advisories/cfg.html> | `yanked`, `unmaintained`, `unsound`, expiry-dated ignores, `[sources]` rules |
| npm Classic Token Revocation & Staged Publishing | Official Blog | `2025-12-09` / `2026-05-22` | 2026-11-24 | <https://github.blog/changelog/2026-05-22-staged-publishing-and-new-install-time-controls-for-npm/> | Classic token revocation; `npm stage publish` (`>=11.15.0`); `--allow-*` flags |
| `pnpm` Supply-Chain Security & Settings | Official Docs | `v12.23.0` (`2026-11-22`) | 2026-11-24 | <https://pnpm.io/supply-chain-security> | `strictDepBuilds`, `blockExoticSubdeps`, `minimumReleaseAge`, `trustPolicy`, two-doc lockfiles |
| `mise` Settings & Lockfile Docs | Official Docs | `v2026.11.14` (`2026-11-24`) | 2026-11-24 | <https://mise.jdx.dev/configuration/settings.html> | `locked`, `locked_require_checksum`, `minimum_release_age` (`24h`), `aqua.github_attestations` |
| Renovate Configuration Options | Official Docs | `44.261.2` (`2026-11-24`) | 2026-11-24 | <https://docs.renovatebot.com/configuration-options/> | `minimumReleaseAge`, `minimumReleaseAgePackageManagerSync`, `ghActionsLock` |
| Docker Hardened Images Docs | Official Docs | Living | 2026-11-24 | <https://docs.docker.com/dhi/> | Distroless, non-root, Apache-2.0 Community SBOMs and SLSA Build L3 provenance |
| Openwall `xz-utils` Advisory (`CVE-2024-3094`) | Advisory | `2024-03-29` | 2026-11-24 | <https://www.openwall.com/lists/oss-security/2024/03/29/4> | Tarball-only build-script backdoor absent from Git history |
| Ultralytics Issue `#18027` | Incident | `2024-12-05` | 2026-11-24 | <https://github.com/ultralytics/ultralytics/issues/18027> | Compromised `8.3.41` PyPI wheel diverging from clean Git tag |
| `GHSA-qmg3-hpqr-gqvc` (`CVE-2025-30154`) | Advisory | `2025-03-11` | 2026-11-24 | <https://github.com/advisories/GHSA-qmg3-hpqr-gqvc> | `reviewdog/action-setup@v1` secret leak cascading to downstream actions |
| `GHSA-mrrh-fwg8-r2c3` (`CVE-2025-30066`) | Advisory | `2025-03-14` | 2026-11-24 | <https://github.com/advisories/GHSA-mrrh-fwg8-r2c3> | `tj-actions/changed-files <= 45.0.7` retroactive tag hijack (>23,000 repos) |
| CISA Alert: Shai-Hulud npm Compromise | Gov Advisory | `2025-09-23` | 2026-11-24 | <https://www.cisa.gov/news-events/alerts/2025/09/23/widespread-supply-chain-compromise-impacting-npm-ecosystem> | Self-replicating worm compromising >500 npm packages and stealing CI secrets |
| `GHSA-69fq-xp46-6x23` (`CVE-2026-33634`) | Advisory | `2026-03-19` | 2026-11-24 | <https://github.com/advisories/GHSA-69fq-xp46-6x23> | Trivy `v0.69.4` + `trivy-action`/`setup-trivy` tag force-push + DockerHub image compromise |
| 8 Live OSS Benchmarks (`uv`, `ruff`, `zizmor`, `pnpm`, `mise`, `cli`, `sigstore-python`, `cargo-deny`) | Repo Files | Live (`2026-11-24`) | 2026-11-24 | <https://github.com/astral-sh/uv/blob/main/.github/workflows/release.yml> | Production release isolation, cooldowns, `actions/attest`, `pnpm` policies, `deny.toml` |

### Unverified Leads

The following leads surfaced in search results during research, but their primary pages were not opened or failed to confirm the exact detail; they are **excluded** from the analysis above:

- Exact GitHub Changelog announcement dates for workflow dependency lockfiles (`2026-10-14` preview / `2026-10-28` GA reported in search summary; `github/gh-actions-lock` README and `0.5.1` release `2026-11-19` were opened directly instead).
- Exact release date of `npm@12.2.3` and whether npm v12 changed `ignore-scripts` / `allow-git` defaults (`12.2.3` was verified as the `latest` dist-tag in `registry.npmjs.org/npm`, but the truncated registry JSON and `npm/cli` Atom feed ending at `v11.21.3` did not expose the `12.2.3` timestamp or v12 changelog).
- Exact GitHub Changelog announcement date for `cache-mode` (the authoritative syntax and semantics were verified directly in GitHub Docs `workflow-syntax`).
- Shai-Hulud 2.0 / Miasma / April 2026 Axios npm alert timelines (only CISA's `2025-09-23` Shai-Hulud alert was opened directly).
- Exact month crates.io deployed `pubtime` in its sparse/git index (`Jan 2026` appeared in search summary; `pubtime` dependence is verified from Rust `1.100.0` release notes).

### PRD Task Row Discrepancies (`T22`)

- `plans/docs-deep-dives-prd.md` (lines 42 and 173) still links SLSA `v1.1` (`https://slsa.dev/spec/v1.1/levels#build-l2`), whereas SLSA `v1.2` (`2025-11-24`) is the current specification adding the normative Source Track.
- The `T22` row's "Key Sources & Blocks" column (`plans/docs-deep-dives-prd.md:182`) omits several files that actually implement the repository's supply-chain controls: `pnpm-workspace.yaml` (where `minimumReleaseAge` and `strictDepBuilds` live), `.github/settings.toml` (`immutable_releases`, `sha_pinning_required`, `allowed_actions`), `.github/actions/setup/action.yml`, `includes/ci.jinja`, `.mise/tasks/repo/lock-actions`, and `.mise/tasks/repo/_metadata.py`.

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts *(Re-Audited 2026-11-29 Against Live Disk)*

- `copier.yml` (post-copy lockfile generation `uv lock`, `cargo generate-lockfile`, `pnpm install --lockfile-only`, `mise lock`, `repo:gen` for `NOTICE`)
- `extensions/versions.py` (`RUST_STABLE = "1.100.0"`, `RUST_MSRV = "1.98"`, `NODE_RELEASES`)
- `includes/ci.jinja` (lines 12–498: 40-hex pinned SHAs, `allowed_actions`, split bare allowlists `base_endpoints`/`setup_endpoints`/`pipx_endpoints`/`sigstore_endpoints`/`pypi_endpoints`/`maturin_endpoints`/`rust_endpoints`/`npm_endpoints`/`oci_endpoints`/`desktop_endpoints`/`docs_endpoints`/`dependency_endpoints`, zero-SaaS `bullfrog()` replacing `harden-runner`, `checkout()`, `setup()`, `rust_setup()`, `pnpm_cache()`, `image_publish()`)
- `template/.config/mise/config.toml.jinja` (`min_version = "2026.11.0"`, `redactions`, `lockfile_platforms`, `[env]`, root verbs)
- `blocks/core/tools.toml.jinja`, `blocks/core/mise.toml.jinja` (`core:setup` L9 uses `mise install --locked --quiet` when `mise.lock` exists), & `blocks/core/ci/quality.yml.jinja` (L40–41 runs `mise run repo:lock-actions --verify` whenever `.github/workflows/actions.lock` exists)
- `blocks/python/mise.toml.jinja` & `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja` (`uv sync --locked`, `[tool.uv]` `exclude-newer = "7 days"`)
- `blocks/rust/mise.toml.jinja`, `blocks/rust/tools.toml.jinja`, `template/{% if 'rust' in enabled_blocks %}.cargo{% endif %}/config.toml.jinja` (`[registry] global-min-publish-age = "7 days"`), & `template/.config/{% if 'rust' in enabled_blocks %}deny.toml{% endif %}.jinja` (`yanked = "deny"`; omits `unsound = "all"` and expiry example)
- `blocks/node/mise.toml.jinja`, `blocks/node/tools.toml.jinja`, `template/{% if 'node' in enabled_blocks %}.npmrc{% endif %}.jinja` (`allow-git=none`), & `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja` (`minimumReleaseAge: 10080`, `strictDepBuilds: true`; omits `trustPolicy` / `blockExoticSubdeps`)
- `blocks/oci/mise.toml.jinja`, `template/{% if 'oci' in enabled_blocks %}Dockerfile{% endif %}.jinja`, & `apps/api/Dockerfile.jinja` (`dhi.io`, non-root `65532:65532`, build cache off)
- `template/.github/actions/setup/action.yml.jinja` (`jdx/mise-action` without `MISE_LOCKED` / `MISE_LOCKED_REQUIRE_CHECKSUM`, 3-tier `uv` cache)
- `template/.github/workflows/{pr,pr-hygiene,pr-report,previews,ci,main,nightly,weekly,security,maintenance,release,release-manual,release-pr,agents-verify}.yml.jinja`, `dependencies.yml.jinja` (`cache-mode: read`), & `agent-*.md.jinja` (`gh-aw`)
- `template/.github/settings.toml.jinja` (`immutable_releases`, `sha_pinning_required`, `allowed_actions`, `[actions.execution]`, `environments.*`, `rulesets.*`)
- `template/.config/{osv-scanner.toml,trivy.yaml,zizmor.yml,jactionlint.yaml,gitleaks.toml,.pre-commit-config.yaml}.jinja`
- `template/.config/mise/tasks/core/{lint,security}.jinja`, `repo/{apply,gen,lock-actions,_metadata.py}.jinja`, & `release/{build,publish,verify}.jinja` (per-asset SPDX 3.0.1 sidecars + release-wide SPDX 2.3 SBOM attested across `build/subjects/*`)
- `template/.github/SECURITY.md.jinja`, `template/DEVELOPING.md.jinja` (`dependencies.yml`, `7d/14d` already landed via `T14`), `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/guides/verifying-releases.md.jinja`, `docs/project/security-baseline.md.jinja`, & `docs/concepts/workflows/release-workflows.md:107`
- Root self-hosted copies: `.github/renovate.json5`, `.config/mise/mise.lock`, `.github/SECURITY.md`, `docs/DEVELOPING.md`, `docs/guides/verifying-releases.md`, & `tests/integration/test_github_files.py` (`.github/workflows/actions.lock` currently absent)

### Current Setup vs. Modern Best Practices *(Post `T01`–`T21`, Live 2026-11-29)*

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup *(Live 2026-11-29)* | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Updater cooldowns & PM sync** | Cooldowns (`7d`/`14d`) with CVE bypass + `minimumReleaseAgePackageManagerSync` + `pinDigests`. | **Settled (`S1` via `T14`):** `repo/gen.jinja:319,358,387-394,418-426,435` enables `7d`/`14d`, `timestamp-optional`, `minimumReleaseAgePackageManagerSync: True`, `pinDigests: True`, `copier`, `vulnerabilityAlerts`, and `constraints.ghActionsLock`; `DEVELOPING.md.jinja:136` matches (`dependencies.yml`, `7d/14d`). | **Settled (`S1`)** | Fully landed and tested (`T14`). |
| **Native package-manager cooldowns** | Enforce cooldowns natively in `uv`, Cargo, `pnpm`, and `mise`. | **Settled (`S1` via `T14`/`T05`):** `pyproject.toml.jinja` (`exclude-newer = "7 days"`), `.cargo/config.toml.jinja` (`global-min-publish-age = "7 days"`), `pnpm-workspace.yaml.jinja` (`10080`), `mise` (`24h`), asserted in `test_github_files.py:639-644`. | **Minor (`C6` optional)** | Only optional emergency override CLI note in `DEVELOPING.md.jinja` remains under `C6`. |
| **Install-script & source lockdown** | Block lifecycle scripts (`strictDepBuilds`), exotic subdeps, trust downgrades, remote/file/git installs, unknown registries. | `pnpm-workspace.yaml.jinja:86` sets `strictDepBuilds: true` (omits `trustPolicy: no-downgrade`, `trustPolicyIgnoreAfter: 10080`, `blockExoticSubdeps: true`); `.npmrc.jinja:9` sets `allow-git=none` (omits `allow-remote=none`, `allow-file=none`). | **Minor (`C3`)** | Adding `trustPolicy` + `blockExoticSubdeps` + `.npmrc` source locks closes metadata/tarball bypasses. |
| **Lockfile completeness & enforcement** | Commit and strictly enforce lockfiles (`--locked`, `MISE_LOCKED`, `actions.lock`) + complete `NOTICE` inventory. | **Partial (`S7`, `S8`):** `core:setup:9` enforces `mise --locked` locally (`S7`). **Remaining:** `setup/action.yml.jinja` lacks `MISE_LOCKED` / `MISE_LOCKED_REQUIRE_CHECKSUM` (`C2`); `_metadata.py.jinja:535` single-splits `pnpm-lock.yaml` (`C4`, staged via `.renders/t22-protected-patches.patch` due to `guard.py`); root `actions.lock` is opt-in per `T09`/`T14` (`C1`). | **Moderate (`C1`, `C2`, `C4`)** | Aligns CI checksum enforcement with local setup and fixes `NOTICE` truncation without duplicating `ci.yml:quality` checks. |
| **CI cache isolation & egress** | Token-enforced 3-tier `cache-mode` (`read`/`write`/`none`) + zero-SaaS egress firewall. | **Settled (`S2`, `S3` via `T09`–`T21`):** `bullfrogsec/bullfrog v0.11.1` (zero SaaS telemetry, `$GITHUB_STEP_SUMMARY` output, `enable-sudo: false` where valid) + 3-tier `cache-mode` across all workflows, asserted in `test_github_files.py:488-501,545-553`. | **None** | Simplifies CI, avoids third-party SaaS telemetry, and protects macOS/Windows runners cleanly. |
| **Actions pinning & verification** | `permissions: {}`, full 40-hex SHAs, `$/` local syntax, `jactionlint`, `zizmor`, opt-in `actions.lock` hook. | **Settled (`S8` via `T09`/`T14`):** `ci.yml` (`blocks/core/ci/quality.yml.jinja:40-41`) runs `mise run repo:lock-actions --verify` whenever `actions.lock` exists; `core:lint` runs `--verify-local`. Opt-in vs. root dogfooding confirmed in `C1`. | **Confirm (`C1`)** | Zero new workflow files needed (`ci.yml:quality` already handles online verification). |
| **Registry auth, OIDC, SBOMs & Immutability** | Zero static tokens, OIDC, `actions/attest@v4`, SBOM attestations, `immutable_releases = true`. | **Settled (`S4`, `S5` via `T13`/`T16`/`T21`):** OIDC + direct `npm publish --provenance` + `artifact-metadata: write` + per-asset SPDX 3.0.1 + release-wide SPDX 2.3 SBOM attested across `build/subjects/*` + Immutable Releases + `SECURITY.md` GitHub OAuth fix. | **None** | Fully complete and verified in `T13` and `T21`. |
| **Consumer verification docs & SLSA** | Strict `gh attestation verify` (`--signer-workflow`, `--source-ref`, `--deny-self-hosted-runners`), `SLSA v1.2` refs. | `.github/SECURITY.md.jinja:66,83` still shows bare `gh attestation verify` and `SLSA v1.1` (`Level 3 ... comes later`); `verifying-releases.md.jinja:23-27` and `release-workflows.md:107` omit `--source-ref` and `--deny-self-hosted-runners`. | **Minor (`C6`)** | Tightens consumer CLI snippets and updates SLSA link from `v1.1` to `v1.2`. |
| **SCA & Rust policy enforcement** | 5-scanner `core:security`, daily `security.yml` + CodeQL + Scorecard, `cargo-deny` `unsound = "all"`. | **Settled (`S6` via `T15`/`T21`):** Scanners, OSPS `v2026.08.28`, VRP `min_length: 150`, and `security-insights.yml v2.2.0` complete. **Remaining:** `deny.toml.jinja` omits `unsound = "all"` and expiry ignore example (`C5`). | **Minor (`C5`)** | Catches transitive Rust unsoundness automatically. |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

An ideal supply-chain posture enforces **five contiguous containment boundaries** across ingest, reproducibility, CI execution, release publication, and verification—using zero external SaaS platforms and concise, maintainable workflows:

- **Uniform ingest cooldowns and source locks (`S1`, `C3`, `C5`):** Pair [Renovate cooldowns + `pmSync`](https://docs.renovatebot.com/configuration-options/) with 7-day native resolver gates in [`uv`](https://docs.astral.sh/uv/reference/settings/), [Cargo `1.100.0`](https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/), and [`pnpm`](https://pnpm.io/supply-chain-security), backed by `trustPolicy: no-downgrade`, `blockExoticSubdeps: true`, `.npmrc` `allow-remote/file/git=none`, and [`cargo-deny`](https://embarkstudios.github.io/cargo-deny/checks/advisories/cfg.html) `unsound = "all"`.
- **Reproducible lockfiles across code, toolchains, and `NOTICE` (`S7`, `C2`, `C4`):** Enforce `--locked` / `MISE_LOCKED=true` + `MISE_LOCKED_REQUIRE_CHECKSUM=true` whenever `mise.lock` exists ([mise settings](https://mise.jdx.dev/configuration/settings.html)), and parse multi-document `pnpm-lock.yaml` (`\n---\n`) via stdlib Python in `repo:_metadata.py`.
- **Zero-SaaS CI execution and cache isolation (`S2`, `S3`, `S8`, `C1`):** Isolate Linux VM jobs via open-source [`bullfrogsec/bullfrog`](https://github.com/bullfrogsec/bullfrog) (`$GITHUB_STEP_SUMMARY`, no external telemetry), enforce platform `cache-mode` tiers (`read` / `write` / `none`), pin 40-hex SHAs with `$/` self-references, and verify optional `actions.lock` directly inside `ci.yml:quality` (`repo:lock-actions --verify`).
- **Passwordless OIDC publishing onto Immutable Releases (`S4`, `S5`):** Authenticate with PyPI, crates.io, direct `npm publish --provenance`, and GHCR (`artifact-metadata: write`) under [GitHub Immutable Releases](https://github.blog/changelog/2025-10-28-immutable-releases-are-now-generally-available/), emitting per-asset SPDX 3.0.1 + release-wide attested SPDX 2.3 SBOMs aligned with [SLSA `v1.2`](https://slsa.dev/spec/v1.2/build-track-basics) Build Level 2.
- **Policy-pinned verification and newcomer-first docs (`C6`, `C7`):** Standardize `gh attestation verify` with `--signer-workflow`, `--source-ref`, and `--deny-self-hosted-runners` ([gh manual](https://cli.github.com/manual/gh_attestation_verify)), fix stale `SLSA v1.1` references, and explain the general model cleanly in `docs/concepts/tooling/supply-chain-defense-in-depth.md`.

#### 2. Directory & File Structure: Current vs. Ideal *(Live 2026-11-29)*

Conditional paths render by block (`python`, `rust`, `node`, `oci`, `docs`); core workflow & scanner files render across every size.

```text
Current Repo Setup (Live 2026-11-29)                 Target Setup (After T22 Stages C–D)
───────────────────────────────────────────────────  ───────────────────────────────────────────────────
includes/ci.jinja (bullfrog v0.11.1, SHAs)   [done]  includes/ci.jinja (bullfrog v0.11.1, SHAs)   [keep]
blocks/
├── core/mise.toml.jinja (--locked if lock)  [done]  ├── core/mise.toml.jinja (--locked if lock)  [keep - S7]
└── core/ci/quality.yml.jinja (lock --verify)[done]  └── core/ci/quality.yml.jinja (lock --verify)[keep - S8]
template/
├── DEVELOPING.md.jinja (deps.yml, 7d/14d)   [done]  ├── DEVELOPING.md.jinja (+bypass flags note) [C6]
├── (python) pyproject.toml (exclude 7d)     [done]  ├── (python) pyproject.toml (exclude 7d)     [keep - S1]
├── (rust) .cargo/config.toml (age 7d)       [done]  ├── (rust) .cargo/config.toml (age 7d)       [keep - S1]
├── (node) pnpm-workspace.yaml (10080/strict)[chg]   ├── (node) pnpm-workspace.yaml (+trust/exotic)[C3]
├── (node) .npmrc.jinja (allow-git=none)     [chg]   ├── (node) .npmrc.jinja (+remote/file=none)  [C3]
├── (docs) guides/verifying-releases.md      [chg]   ├── (docs) guides/verifying-releases.md      [C6]
├── .config/
│   ├── (rust) deny.toml.jinja (no unsound)  [chg]   │   ├── (rust) deny.toml.jinja (unsound=all)   [C5]
│   └── mise/tasks/repo/
│       ├── gen.jinja (pmSync/pinDigest)     [done]  │       ├── gen.jinja (pmSync/pinDigest)     [keep - S1]
│       └── _metadata.py.jinja (1-doc pnpm)  [chg]   │       └── _metadata.py.jinja (multi-doc std) [C4 -> patch]
└── .github/
    ├── SECURITY.md.jinja (L83 SLSA v1.1)    [chg]   ├── SECURITY.md.jinja (SLSA v1.2, strict CLI)[C6]
    ├── actions/setup/action.yml (unlocked)  [chg]   ├── actions/setup/action.yml (+MISE_LOCKED)  [C2]
    └── workflows/ (bullfrog, cache-mode)    [done]  └── workflows/ (zero-SaaS, no new files)     [keep]
.github/workflows/actions.lock             [opt-in]  .github/workflows/actions.lock             [C1 confirm]
tests/integration/test_github_files.py     [done]  tests/integration/test_github_files.py     [+C2/C3/C5]
docs/concepts/workflows/release-workflows  [chg]   docs/concepts/workflows/release-workflows  [C6 sync L107]
                                                     docs/concepts/tooling/supply-chain-*.md    [C7 essay]
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

**Flow A — Ingest, Locking & Zero-SaaS CI Boundary (`S1`–`S3`, `S7`–`S8`, `C1`–`C5`):**

Current (As-Is, 2026-11-29):

```mermaid
flowchart LR
    dev["Local uv Cargo pnpm 7d and Renovate pmSync"] --> locks["Lockfiles missing pnpm trust and npmrc blocks"]
    miseCfg["CI setup action missing MISE_LOCKED C2"] --> tools["Pinned mise tools"]
    ghActions["Workflows SHAs plus bullfrog v0.11.1 S2"] --> ciRun["ci.yml quality actions.lock opt-in C1"]
    ciRun --> caches["Platform 3-tier cache-mode S3"]
    locks --> parse["1-doc pnpm-lock split C4"] --> notice["NOTICE"]
```

Ideal (Target):

```mermaid
flowchart LR
    dev["Local uv Cargo pnpm 7d and Renovate pmSync"] --> locks["trustPolicy exoticSubdeps and .npmrc none C3"]
    miseCfg["CI setup MISE_LOCKED checksum check C2"] --> tools["Verified mise tools"]
    ghActions["Workflows SHAs plus bullfrog v0.11.1 S2"] --> ciRun["ci.yml quality actions.lock per C1"]
    ciRun --> caches["Platform 3-tier cache-mode S3"]
    locks --> parse["Stdlib multi-doc pnpm-lock parse C4"] --> notice["Complete NOTICE"]
```

**Flow B — Release Build, Attestation, Immutability & Verification (`S4`–`S5`, `C6`–`C7`):**

Current (As-Is, 2026-11-29):

```mermaid
flowchart LR
    tag["v* tag on main"] --> build["Zero-cache bullfrog block release build S2"]
    build --> attest["actions attest SPDX 3.0.1 and release SPDX 2.3 S4"]
    attest --> approve["release env owner approval"]
    approve --> regs["OIDC PyPI crates npm provenance GHCR metadata S5"]
    regs --> verify["SECURITY SLSA v1.1 and bare verify CLI C6"]
```

Ideal (Target):

```mermaid
flowchart LR
    tag["v* tag on main"] --> build["Zero-cache bullfrog block release build S2"]
    build --> attest["actions attest SPDX 3.0.1 and release SPDX 2.3 S4"]
    attest --> approve["release env owner approval"]
    approve --> regs["OIDC PyPI crates npm provenance GHCR metadata S5"]
    regs --> verify["SLSA v1.2 strict CLI verify and general concept doc C6 C7"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported | Current -> Ideal Action *(2026-11-29)* | Card |
| :--- | :--- | :--- | :--- | :--- |
| `.github/workflows/actions.lock` | `Project-owned` (opt-in via `repo:lock-actions`) | Flow A (`ci.yml:quality:40` `--verify`) | Confirm opt-in alignment with `T09`/`T14` (`C1=A`) vs root commit (`C1=B`) | `C1` |
| `template/.github/actions/setup/action.yml.jinja` | `Template-managed` (`[PROTECTED]`) | Flow A (every CI job tool setup) | Add conditional `MISE_LOCKED=true` & `MISE_LOCKED_REQUIRE_CHECKSUM=true` if lockfile exists | `C2` |
| `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja` & `.npmrc.jinja` | `Template-managed` (`node` block) | Flow A (`pnpm --frozen-lockfile`, `npm`) | Add `trustPolicy: no-downgrade`, `trustPolicyIgnoreAfter: 10080`, `blockExoticSubdeps: true`, `allow-remote/file=none` | `C3` |
| `template/.config/mise/tasks/repo/_metadata.py.jinja` | `[PROTECTED]` (`guard.py`) -> `.renders/t22-protected-patches.patch` | Flow A (`NOTICE` lockfile inventory) | Stdlib-only multi-document `pnpm-lock.yaml` parser across `\n---\n` (L533–546; zero overlap with `T21` L222–290) | `C4` |
| `template/.config/{% if 'rust' in enabled_blocks %}deny.toml{% endif %}.jinja` | `Template-managed` (`rust` block) | Flow A (`mise run rust:security`) | Set `unsound = "all"` + expiry-dated ignore example | `C5` |
| `template/.github/SECURITY.md.jinja`, `verifying-releases.md.jinja`, `DEVELOPING.md.jinja`, `docs/concepts/workflows/release-workflows.md` | `SECURITY.md` `[PROTECTED]` + Docs | Flow B (`gh attestation verify`, SLSA `v1.2`) | Upgrade SLSA `v1.1` -> `v1.2`, add `--signer-workflow` / `--source-ref` / `--deny-self-hosted-runners`, optional cooldown bypass note | `C6` |
| `docs/concepts/tooling/supply-chain-defense-in-depth.md`, `zensical.toml`, `docs/concepts/index.md` | Stage D Concept Docs | Flows A–B (newcomer conceptual overview) | Author general 5-boundary guide free of gap-analysis churn, cross-linking `T09`/`T13`/`T14`/`T21` | `C7` |
| `tests/integration/test_github_files.py` & `tests/unit/` | `Generator-only` (`tests/`) | Enforces `C2`, `C3`, `C4`, `C5` | Add unit + integration assertions covering new T22 changes | `C2`–`C5` |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Already completed by `T01`–`T21` (`S1`–`S8`):** Zero-SaaS `bullfrog v0.11.1` egress allowlists, 3-tier `cache-mode`, 7-day native + Renovate cooldowns + `pmSync` + `pinDigests` + `copier`, direct `npm publish --provenance`, per-asset SPDX 3.0.1 + release-wide attested SPDX 2.3 SBOMs, `artifact-metadata: write`, `core:setup --locked`, and `ci.yml:quality` `actions.lock --verify` hook.
- **Protected mise-task boundary (`.agents/hooks/guard.py`):** Because `guard.py` blocks agent edits to `**/.config/mise/**`, Stage C places the `_metadata.py.jinja:533-546` stdlib parser edit cleanly in `.renders/t22-protected-patches.patch` (non-overlapping with `.renders/t21-protected-patches.patch`).
- **Stage D concept doc philosophy (`C7`):** Focus `supply-chain-defense-in-depth.md` on the general five-boundary architecture, threat rationale, and portable/internal adoption rather than narrating repo-specific gap fixes, while staying 100% consistent with `T09`, `T13`, `T14`, and `T21`.

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Interactive Decision Companion: open [decision-22-supply-chain-defense-in-depth.html](file:///Users/markkurtz/code/github/markurtz/template/.renders/decision-22-supply-chain-defense-in-depth.html) to confirm `C1`, `C6`, `C7` and review carried-over `C2`–`C5` / `S1`–`S8`. Do not modify `template/`, `blocks/`, `tests/`, or `docs/concepts/` until confirmed.

### Disposition per Gap *(Synced 2026-11-29)*

| Prior Gap | Live State (`2026-11-29`) & Disposition | Target Action / Card |
| :--- | :--- | :--- |
| **G1 (`D2.1`, `D3.1`): Native cooldowns + Renovate `pmSync`** | `Resolved by T14 & T05` -> **`S1`** (`exclude-newer`, `global-min-publish-age`, `pmSync`, `pinDigests`, `DEVELOPING.md.jinja:136` fixed) | Only optional emergency bypass flags note under `C6` |
| **G2 (`D1.3`): PR `cache-mode: read`** | `Resolved by T09/T10` -> **`S3`** (`pr.yml:22` + `test_github_files.py:545`) | Complete |
| **G3 (`D1.2`): Strict `mise.lock`** | `Partial (T07 landed local)` -> **`S7` + `C2=A`** | Add conditional `MISE_LOCKED` & `MISE_LOCKED_REQUIRE_CHECKSUM` in `setup/action.yml.jinja` (`C2`) |
| **G4 (`D3.2`, `D3.3`): Node PM + `pnpm-lock.yaml` `NOTICE`** | `Open` -> **`C3=A` + `C4=A`** | Add `trustPolicy`, `blockExoticSubdeps`, `.npmrc` `allow-remote/file=none` (`C3`), and stdlib multi-doc patch (`C4`) |
| **G5 (`D1.1`, `D2.2`): `actions.lock` & Renovate `ghActionsLock`** | `Rescoped by T09/T14` -> **`S8` + Confirm `C1`** | `ci.yml:quality:40` & `ghActionsLock` already landed; confirm opt-in (`C1=A`) vs root commit (`C1=B`) |
| **G6–G7 (`D3.4` SBOMs): OCI perms & SPDX coverage** | `Resolved by T13` -> **`S4`** (`artifact-metadata: write`, SPDX 3.0.1 + release SPDX 2.3 attested + direct `npm --provenance`) | Complete |
| **G8 (`D4.1`, `D4.2`): SLSA `v1.2` & verify CLI** | `Partial (T14 fixed DEVELOPING.md; SECURITY.md still v1.1)` -> **Confirm `C6`** | Update `.github/SECURITY.md.jinja`, `verifying-releases.md.jinja`, `release-workflows.md:107`, optional bypass note (`C6`) |
| **G9 (`D3.4` Rust): `deny.toml` `unsound = "all"`** | `Open` -> **`C5=A`** | Set `unsound = "all"` + expiry example in `deny.toml.jinja` (`C5`) |
| **G10–G11 & Egress (`bullfrog`)** | `Resolved/Settled by T09–T21` -> **`S2`, `S5`, `S6`** | `bullfrog v0.11.1`, OIDC-only, 5-scanner `core:security`, OSPS `v2026.08.28`, SLSA L2 intentional |

### Planned Stage C & D Scope *(Pending Round 2 Confirmation)*

- [ ] `C1` *(Confirm)*: Either keep `actions.lock` opt-in matching `T09`/`T14` (`C1=A`), or run `mise run repo:lock-actions` in root (`C1=B`; uses existing `ci.yml:quality:40-41`).
- [ ] `C2`: `template/.github/actions/setup/action.yml.jinja` `[PROTECTED]` + `test_github_files.py`: conditional `MISE_LOCKED=true` + `MISE_LOCKED_REQUIRE_CHECKSUM=true` when `mise.lock` exists.
- [ ] `C3`: `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja`, `.npmrc.jinja` + `test_github_files.py`: `trustPolicy: no-downgrade`, `trustPolicyIgnoreAfter: 10080`, `blockExoticSubdeps: true`, `allow-remote=none`, `allow-file=none`.
- [ ] `C4`: Stage non-overlapping stdlib multi-doc `pnpm-lock.yaml` fix for `template/.config/mise/tasks/repo/_metadata.py.jinja:533-546` in `.renders/t22-protected-patches.patch` + unit test.
- [ ] `C5`: `template/.config/{% if 'rust' in enabled_blocks %}deny.toml{% endif %}.jinja` + `test_github_files.py`: `unsound = "all"` + commented expiry-ignore example.
- [ ] `C6` *(Confirm)*: `template/.github/SECURITY.md.jinja` `[PROTECTED]`, `verifying-releases.md.jinja`, `docs/concepts/workflows/release-workflows.md:107`, & `template/DEVELOPING.md.jinja`: SLSA `v1.2`, `--signer-workflow` / `--source-ref` / `--deny-self-hosted-runners`, optional bypass flags note.
- [ ] `C7` *(Confirm)*: `docs/concepts/tooling/supply-chain-defense-in-depth.md`, `zensical.toml`, `docs/concepts/index.md`: general newcomer-first end-to-end overview aligned with `T01`–`T21`.
- [ ] Propagate via `mise run self`, `mise run gen`, `mise run format`, `mise run snapshots`, and verify `mise run check`, `mise run docs:build`, `mise run docs:links`, `mise run docs:prose`.

### Round 2 Confirmation Points

- **C1 (`actions.lock` Opt-In vs. Root Dogfooding):** `T09`/`T14` already added `gh-actions-lock --verify` to `blocks/core/ci/quality.yml.jinja:40-41` and kept `.github/workflows/actions.lock` opt-in (`ci.yml` + `workflow-architecture-and-security.md`) so `copier copy` stays offline. Confirm whether T22 should keep `actions.lock` opt-in everywhere (`C1=A`, recommended for alignment) or commit `.github/workflows/actions.lock` in root only (`C1=B`).
- **C6 (SLSA `v1.2`, Verify CLI & `DEVELOPING.md` Bypass Note):** `T14` fixed `DEVELOPING.md`'s old `renovate.yml` / `3d` text (`S1`). Confirm updating `SECURITY.md.jinja:66,83` (`SLSA v1.2` + L3 rationale + strict CLI), `verifying-releases.md.jinja` (+ 1-line sync in `release-workflows.md:107`), AND adding a brief native cooldown bypass note in `DEVELOPING.md.jinja` (`C6=A`), vs leaving `DEVELOPING.md.jinja` untouched (`C6=B`).
- **C7 (Stage D Concept Essay Framing):** Confirm structuring `docs/concepts/tooling/supply-chain-defense-in-depth.md` as a newcomer-friendly, general five-boundary architecture & rationale guide—without gap-analysis history—cross-linking `T09`/`T13`/`T14`/`T21` cleanly (`C7=A`).

### Sign-Off Record

- **Decision Status:** `Approved`
- **Approved By:** `Mark Kurtz (DECISIONS: T22-R2)`
- **Date:** `2026-11-29`
- **Notes:** Approved all 8 settled defaults (`S1`–`S8`) and `C1=A`–`C7=A`. `.agents/hooks/guard.py` (`**/.config/mise/**`) blocks direct agent writes to `template/.config/mise/tasks/repo/_metadata.py.jinja`, so `C4=A` + its multi-document `pnpm-lock.yaml` regression test are staged cleanly in `.renders/t22-protected-patches.patch` for maintainer `git apply`.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied Directly (`2026-11-29`):**
  - `C2=A`: `template/.github/actions/setup/action.yml.jinja` (`MISE_LOCKED` & `MISE_LOCKED_REQUIRE_CHECKSUM` gated on `hashFiles('.config/mise/mise.lock', 'mise.lock')`)
  - `C3=A`: `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja` (`blockExoticSubdeps: true`, `trustPolicy: no-downgrade`, `trustPolicyIgnoreAfter: 10080`) & `template/{% if 'node' in enabled_blocks %}.npmrc{% endif %}.jinja` (`allow-remote=none`, `allow-file=none`)
  - `C4=A` *(applied via maintainer `git apply .renders/t22-protected-patches.patch` + `mise run self && mise run gen && mise run format`)*: `template/.config/mise/tasks/repo/_metadata.py.jinja:533-546` (stdlib-only multi-document `pnpm-lock.yaml` parser across `---`) & `tests/integration/test_root_files.py::TestGeneratedMetadata.test_notice_handles_multidoc_pnpm_lock` (`62 passed` in `128.13s`)
  - `C5=A`: `template/.config/{% if 'rust' in enabled_blocks %}deny.toml{% endif %}.jinja` (`unsound = "all"` + expiry-dated ignore example)
  - `C6=A`: `template/.github/SECURITY.md.jinja` (`SLSA v1.2 Build Level 2` + L3 rationale; strict `gh attestation verify` flags), `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/guides/verifying-releases.md.jinja` & `docs/guides/verifying-releases.md` (`--signer-workflow`, `--source-ref`, `--deny-self-hosted-runners`), `docs/concepts/workflows/release-workflows.md` (line 107 sync), `template/DEVELOPING.md.jinja` & `DEVELOPING.md` (fixed stale `3 for a patch` copy + added `- **Emergency cooldown overrides:**`)
  - `tests/integration/test_github_files.py`: added `test_pm_and_setup_lock_hardening` plus stricter verify/SLSA assertions in `test_release_attestations_and_reporting` and `test_security_policy`
  - Propagated via `mise run self && mise run gen && mise run format && mise run snapshots` (`general`, `minimal`, `polyglot`, `python`)
- **Checks Run:**
  - `git apply .renders/t22-protected-patches.patch && mise run self && mise run gen && mise run format` -> exit `0` (`wrote .config/mise/tasks/repo/_metadata.py`)
  - `.venv/bin/pytest tests/integration/test_root_files.py -k "test_notice_handles_multidoc_pnpm_lock"` -> `62 passed` in `128.13s`
  - `mise run format --check && mise run self --check && mise run check` -> exit `0` (`self-hosted files are current`, `ty` & `ruff` passed, `249` unit tests passed, `core:lint` `rumdl` / `yamllint` / `taplo` / `shellcheck` / `typos` / `jactionlint` / `mise lock --check` / `reuse` / `agnix` `0` errors / `agents:verify` / `lychee --offline`)
  - `.venv/bin/pytest tests/integration/test_github_files.py tests/integration/test_root_files.py -k "not full and not pairwise"` -> `1034 passed, 21 skipped` in `322.54s`

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/tooling/supply-chain-defense-in-depth.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile; newcomer-first general approach & rationale per `C7=A`)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, `docs/concepts/workflows/release-workflows.md`, [PRD](../docs-deep-dives-prd.md) (`T22` -> `In Progress` pending maintainer patch application)
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [x] `mise run format --check && mise run check` (`exit 0`)
  - [x] `mise run docs:build && mise run docs:links && mise run docs:prose` (`No issues found`, `10936 OK, 0 Errors`, `✔ 0 errors, 0 warnings and 0 suggestions in 68 files`)
  - [x] `mise run self --check` (`self-hosted files are current`)

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
