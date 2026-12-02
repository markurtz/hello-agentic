---
title: "End-to-End Supply-Chain Defense and SLSA"
description: "How layered ingest cooldowns, locked tools and dependencies, zero-SaaS CI boundaries, OIDC provenance, and policy-pinned verification work together as one supply-chain defense model."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# End-to-End Supply-Chain Defense and SLSA

Supply-chain attacks rarely breach a repository at its final `release` workflow alone. Attackers target the lowest-privilege seams across the whole software lifecycle: compromised packages minutes after publication, lifecycle install scripts, poisoned pull-request build caches, mutable GitHub Action tags, and unsigned or mutable release assets. Relying on a vulnerability scanner at merge time or checksums at release time leaves every seam between them open.

`markurtz/hello-agentic` closes those seams by linking **five contiguous containment boundaries** across developer workstations, pull-request CI, release automation, and downstream consumer verification:

- **Ingest quarantine and source restrictions:** Seven-day dependency cooldowns operate uniformly inside both update bots and native package managers (`uv`, Cargo, `pnpm`), paired with disabled install scripts, provenance downgrade checks, and registry-only npm sourcing.
- **Zero-SaaS CI and reproducible lockfiles:** Linux workflows isolate outbound traffic with open-source [`bullfrogsec/bullfrog`](https://github.com/bullfrogsec/bullfrog) and three-tier GitHub Actions cache isolation, while project lockfiles and checksum-locked `.config/mise/mise.lock` binaries guarantee deterministic toolchains locally and in CI.
- **Passwordless OIDC publishing and policy-pinned verification:** Trusted publishing eliminates stored registry secrets, `actions/attest` emits SLSA `v1.2` Build Level 2 provenance plus full SPDX coverage onto GitHub Immutable Releases, and consumer guides enforce workflow, tag-ref, and hosted-runner policies.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Contributors, maintainers, security reviewers, and platform teams looking to understand, adopt externally, or extend `markurtz/hello-agentic`'s end-to-end supply-chain architecture.
> - **Reference Surface:** `pyproject.toml`, `.cargo/config.toml`, `.config/deny.toml`, `pnpm-workspace.yaml`, `.npmrc`, `.config/mise/mise.lock`, `includes/ci.jinja`, `.github/actions/setup/action.yml`, `.github/workflows/{ci,dependencies,release}.yml`, `.github/settings.toml`, `.github/SECURITY.md`, `DEVELOPING.md`, and `docs/guides/verifying-releases.md`.
> - **Standards and Frameworks:** [SLSA `v1.2` Build Track](https://slsa.dev/spec/v1.2/build-track-basics), [OpenSSF OSPS Baseline `v2026.08.28`](https://baseline.openssf.org/versions/2026-08-28), [PEP 740](https://peps.python.org/pep-0740/), [SPDX `3.0.1`](https://spdx.github.io/spdx-spec/v3.0.1/), [Rust RFC 3923](https://rust-lang.github.io/rfcs/3923-cargo-min-publish-age.html), and [GitHub Immutable Releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases).

## Why Single-Layer Supply-Chain Controls Fail

Verified incidents between `2024` and `2026` show why treating dependency scanning, CI hardening, or artifact signing in isolation leaves exploitable gaps:

- **Malicious code ships inside release builds absent from source control:** The [`xz-utils` backdoor (`CVE-2024-3094`)](https://www.openwall.com/lists/oss-security/2024/03/29/4) injected obfuscated build-time scripts into published tarballs while keeping Git history seemingly benign. Source tags and release artifacts must connect through verifiable build provenance.
- **Shared CI caches cross pull-request boundaries:** During the December `2024` [Ultralytics compromise (`#18027`)](https://github.com/ultralytics/ultralytics/issues/18027), tainted CI cache state poisoned PyPI distributions even though the tagged commit was clean. Release jobs must never read or write shared caches.
- **Mutable action tags and transitive callers harvest runner secrets:** Compromises in [`tj-actions/changed-files` (`CVE-2025-30066`)](https://github.com/advisories/GHSA-mrrh-fwg8-r2c3) and [`reviewdog/action-setup` (`CVE-2025-30154`)](https://github.com/advisories/GHSA-qmg3-hpqr-gqvc) repointed floating tags to memory-dumping payloads that propagated through downstream Actions. Full commit-SHA pinning, transitive workflow lockfiles, and egress filtering stop unreviewed network calls.
- **Zero-day worms strike hours before CVE advisories publish:** The [Shai-Hulud npm worm (`2025-09-23`)](https://www.cisa.gov/news-events/alerts/2025/09/23/widespread-supply-chain-compromise-impacting-npm-ecosystem) abused install hooks across hundreds of packages in minutes, while the [Red Hat `RHSB-2026-006` incident](https://access.redhat.com/security/vulnerabilities/RHSB-2026-006) showed compromised maintainer CI publishing malicious versions via OIDC trusted publishing. Multi-day cooldowns paired with disabled install scripts contain both credential-stealing worms and upstream OIDC compromises before resolution occurs.
- **Floating tags and mutable assets survive compromised scanner releases:** In March `2026`, the [`trivy` compromise (`CVE-2026-33634`)](https://github.com/advisories/GHSA-69fq-xp46-6x23) hijacked floating scanner tags, pushed malicious releases, and force-pushed tags. Checksum-locked local CLIs, immutable release locking, and tag rulesets protect downstream consumers from post-publish swaps.

## Five Linked Containment Boundaries

End-to-end defense routes artifacts from initial package resolution to downstream installation through five reinforced gates rather than a single release-time check:

```mermaid
flowchart LR
    b1["1 Ingest Cooldowns and Source Locks"] --> b2["2 Code and mise Lockfiles"]
    b2 --> b3["3 Zero-SaaS CI and Cache Tiers"]
    b3 --> b4["4 OIDC SLSA v1.2 and Immutable Releases"]
    b4 --> b5["5 Policy-Pinned Consumer Verification"]
```

### 1. Ingest Cooldowns, Script Controls, and Source Locks

Empirical incident studies show most malicious package compromises are detected and yanked within the first week of release. Enforcing a **7-day minimum release age** across both automated dependency bots and local developer package managers prevents freshly compromised packages from entering `main` or developer laptops before detection:

| Layer | Enforced Policy | Primary Protection |
| :--- | :--- | :--- |
| **Update Bots** | Renovate (`7 days` minor/patch, `14 days` major, `minimumReleaseAgePackageManagerSync: true`) or Dependabot (`default-days: 7`) | Quarantines routine updates while bypassing the wait for published OSV or GitHub advisories |
| **Python (`uv`)** | `[tool.uv] exclude-newer = "7 days"` in `pyproject.toml` | Constrains local `uv lock` and transitive PyPI resolutions via [`uv` settings](https://docs.astral.sh/uv/reference/settings/) |
| **Rust (Cargo + `cargo-deny`)** | `[registry] global-min-publish-age = "7 days"` in `.cargo/config.toml`; `yanked = "deny"`, `unsound = "all"`, `unmaintained = "workspace"`, `ignore-expiry = "P90D"`, and `std-replacements` (`warn`, `workspace`) in `.config/deny.toml` | Blocks young crates during `cargo update` via [Rust `1.100.0`](https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/) and catches transitive advisories, unmaintained direct crates, unsoundness, and std replacements via [`cargo-deny`](https://embarkstudios.github.io/cargo-deny/checks/advisories/cfg.html) |
| **JavaScript (`pnpm` + `.npmrc`)** | `minimumReleaseAge: 10080`, `strictDepBuilds: true`, `blockExoticSubdeps: true`, `trustPolicy: no-downgrade` (`10080`), plus `.npmrc` `allow-{git,remote,file}=none` | Stops lifecycle hooks, provenance downgrades, exotic sub-dependencies, and non-registry tarballs per [`pnpm` security docs](https://pnpm.io/supply-chain-security) |
| **Toolchains (`mise`)** | Built-in `24h` minimum release age (`minimum_release_age`) | Buffers direct developer CLI installs while Renovate holds toolchain PRs for 7 days |

When an urgent CVE fix ships within the 7-day buffer, bots pass package-manager sync exemptions automatically, while contributors can override individual local resolutions with scoped flags documented in [Contributor Setup](../files/developing.md) (`uv lock --exclude-newer false`, `CARGO_REGISTRY_GLOBAL_MIN_PUBLISH_AGE=0`, or temporary `minimumReleaseAgeExclude` entries). See [Dependency Automation, Cooldowns and Update Pipelines](../workflows/dependency-automation.md) for scheduling and override details.

### 2. Multi-Ecosystem Lockfiles and Checksum-Verified Tools

Quarantine controls only hold if every installation resolves from committed lockfiles containing immutable cryptographic digests:

- **Application dependency lockfiles:** Python builds run `uv sync --locked`, Rust runs `cargo --locked`, and Node runs `pnpm install --frozen-lockfile`. Release builds read those exact locked graphs into `THIRD_PARTY_LICENSES.txt` and SPDX SBOMs while keeping `NOTICE` minimal under Apache-2.0 Section 4(d) (see [Licensing, REUSE 3.3, SPDX and NOTICE](licensing-reuse-and-notices.md)).
- **Checksum-locked CI and workstation tools:** `.config/mise/mise.lock` tracks multi-platform tool tarballs and digests under `[env]` and `lockfile_platforms`. Both `core:setup` locally and `.github/actions/setup/action.yml` in CI enable locked checksum enforcement (`mise install --locked`, `MISE_LOCKED=true`, `MISE_LOCKED_REQUIRE_CHECKSUM=true`) whenever a lockfile is present, while keeping an unlocked fallback strictly for offline template bootstraps.

See [Unified Interface: `mise.toml`, Tool Pinning and Verbs](mise-and-standard-verbs.md) for lockfile generation and audit details.

### 3. Zero-SaaS CI Execution, Cache Tiers, and Egress Control

Running builds cleanly requires stripping ambient privileges from pull requests, isolating workflow caches at the platform token layer, and restricting outbound network access without external SaaS accounts:

1. **Empty defaults and full SHA pinning:** Every workflow begins with `permissions: {}`, checks out code with `persist-credentials: false`, resolves self-repository steps via deterministic `$/` references, and pins every third-party Action to a 40-hex commit SHA backed by `[actions.selected]` in `.github/settings.toml`.
2. **Three-tier platform `cache-mode`:** GitHub's native job-level `cache-mode` isolates branch runs at the Cache Service token boundary: `read` on `pr.yml` and `dependencies.yml`, `write` only on `main.yml` and `weekly.yml` maintenance builds, and `none` on all release, publishing, bot, preview, and Scorecard jobs.
3. **Zero-SaaS egress firewall (`bullfrog`):** Linux VM jobs open with `bullfrogsec/bullfrog` (no `api-token`), logging outbound connections directly to `$GITHUB_STEP_SUMMARY` in `audit` mode on PR checks and blocking everything outside minimal per-block domain allowlists (`block` mode, with `enable-sudo: false` on non-Docker, non-apt privileged jobs).
4. **Static workflow hygiene and opt-in transitive lockfiles:** Local and CI runs validate syntax with [`jdx/jactionlint`](https://github.com/jdx/jactionlint/releases), semantic flaws with [`zizmor`](https://docs.zizmor.sh/), and event taint with CodeQL (`actions`). Repositories wanting transitive Action locking opt in via `mise run repo:lock-actions` to commit `.github/workflows/actions.lock`, which `ci.yml` verifies automatically once present without blocking offline `copier copy` bootstraps.

See [GitHub Actions and Supply-Chain Hardening](../workflows/workflow-architecture-and-security.md) and [Security Policy, Security Insights, and OSPS Baseline](security-and-osps-baseline.md) for full CI scanner and firewall mechanics.

### 4. Passwordless OIDC Publishing, SLSA `v1.2`, SBOMs, and Immutable Releases

Production releases cut exclusively from protected `v*` tags on `main` under pinned GitHub-hosted runners (`cache-mode: none`), eliminating stored publishing secrets (`NPM_TOKEN`, `PYPI_*`, `CARGO_REGISTRY_TOKEN`) checked weekly by `repo:apply --check`:

1. **One human gate ahead of federated publishers:** After verification and clean builds complete, a protected `release` environment (`prevent_self_review` when two or more maintainers exist) authorizes parallel OIDC uploads directly to PyPI (with PEP 740 attestations), crates.io, npm (`npm publish --provenance`, keeping one centralized approval gate instead of separate 2FA queues), and GHCR (`artifact-metadata: write`).
2. **SLSA `v1.2` Build Level 2 attestations:** Build jobs invoke [`actions/attest@v4`](https://github.com/actions/attest/releases/tag/v4.2.2) across distributions, CLI binaries, desktop bundles, container images, and `dist/SHA256SUMS`.
3. **Complete SPDX coverage on Immutable Releases:** Because `actions/attest` accepts SPDX 2.x or CycloneDX `sbom-path` predicates rather than SPDX 3.0 JSON-LD, releases ship per-asset SPDX 3.0.1 sidecars (`<asset>.spdx.json`) alongside a unified release-wide SPDX 2.3 manifest attested across every built artifact, drafted and locked atomically under `immutable_releases = true`.

See [Release Engineering and Trusted Publishing](../workflows/release-workflows.md) for stage-by-stage release behavior.

### 5. Policy-Pinned Consumer Verification

Publishing attestations only closes the loop when consumers verify **who built an artifact, from which tag ref, and on which runner tier**. Bare `--repo` checks alone accept attestations generated on untrusted branches or self-hosted runners, so verification commands enforce four flags together via [`gh attestation verify`](https://cli.github.com/manual/gh_attestation_verify):

```bash
# 1. Verify file digests from the immutable GitHub release
sha256sum --check --ignore-missing SHA256SUMS

# 2. Verify SLSA provenance tied to the release workflow, tag ref, and hosted runners
gh attestation verify dist/my-package.whl \
  --repo owner/repo \
  --signer-workflow owner/repo/.github/workflows/release.yml \
  --source-ref refs/tags/vX.Y.Z \
  --deny-self-hosted-runners

# 3. Verify the attested SPDX 2.3 SBOM predicate under the same policy
gh attestation verify dist/my-package.whl \
  --repo owner/repo \
  --signer-workflow owner/repo/.github/workflows/release.yml \
  --source-ref refs/tags/vX.Y.Z \
  --deny-self-hosted-runners \
  --predicate-type https://spdx.dev/Document/v2.3
```

1. Pin `--signer-workflow` and `--source-ref` so compromised feature branches or auxiliary workflows cannot forge production provenance.
2. Require `--deny-self-hosted-runners` when consuming builds guaranteed to originate strictly from ephemeral GitHub-hosted runners.

For npm installs, consumers pair this workflow with `npm audit signatures`; full user steps live in [Verifying Releases](../../guides/verifying-releases.md).

## Design Trade-Offs and Scope Boundaries

| Design Dimension | Adopted Model | Alternative Considered | Rationale and Trade-Off |
| :--- | :--- | :--- | :--- |
| **SLSA Track Target** | SLSA `v1.2` Build Level 2 via `actions/attest@v4` | SLSA Build Level 3 (`slsa-github-generator` or custom isolated builders) | The reference `slsa-github-generator` is unmaintained; pairing Build Level 2 with zero-cache runners, immutable tags, and `actions.lock` delivers practical integrity across all languages without custom reusable builder infrastructure. |
| **CI Egress Telemetry** | Open-source `bullfrog` writing to `$GITHUB_STEP_SUMMARY` | SaaS monitoring agents (`harden-runner` dashboards) | Avoids external SaaS accounts, API tokens, and metadata leakage while retaining per-job audit/block enforcement on Linux VMs. |
| **Cooldown Window** | Uniform `7 days` (`14 days` major) synced across bots and native PMs | Shorter patch windows (`3 days`) or bot-only delays | Uniform 7-day floors prevent lockfile mismatches between bots and native tools and catch typical week-one compromises, requiring documented local CLI flags for urgent bypasses. |
| **SBOM Output Strategy** | Dual SPDX 3.0.1 sidecars + release-wide SPDX 2.3 attestation | CycloneDX JSON (`syft -o cyclonedx-json`) everywhere | Preserves forward SPDX 3.0 alignment and REUSE workflows while satisfying `actions/attest`'s SPDX 2.x schema until upstream JSON-LD predicate support arrives. |
| **Build Reproducibility** | Lockfiles + `mise.lock` + pinned GitHub runners + minimal DHI bases | Nix flakes or isolated build sandboxes across every ecosystem | Preserves standard contributor ergonomics across Python, Rust, and Node while bounding toolchain variance in CI. |

> [!WARNING]
> **What Supply-Chain Automation Cannot Replace**
>
> Dependency cooldowns, egress firewalls, and provenance attestations cannot detect malicious logic written directly by an authorized maintainer or stop compromises if repository accounts lack phishing-resistant WebAuthn MFA, `CODEOWNERS` reviews on `.github/` and `.config/mise/`, or strict branch rulesets. Pair automated boundaries with passkey authentication, human review on runtime and workflow updates, and the controls tracked in [OSPS Baseline Mapping](../../project/security-baseline.md).

## Adopting Externally and Extending Internally

### Adopting Outside `markurtz/hello-agentic`

1. **Quarantine package resolution first:** Configure a 7-day `minimumReleaseAge` in Renovate or Dependabot alongside matching native settings (`[tool.uv] exclude-newer`, Cargo `global-min-publish-age`, `pnpm` `minimumReleaseAge` + `strictDepBuilds: true` + `trustPolicy: no-downgrade`).
2. **Lock down CI tokens, caches, and egress:** Set top-level `permissions: {}` on every workflow, separate PR (`cache-mode: read`) from release jobs (`cache-mode: none`), pin all actions to 40-hex SHAs, and add open-source `bullfrog` (`egress-policy: block` on release jobs, omitted on `ubuntu-slim` API gates).
3. **Eliminate static publishing keys:** Move registries to OIDC trusted publishing gated behind an approval environment (`prevent_self_review`), enable GitHub Immutable Releases with draft-upload-publish scripts, emit `actions/attest` provenance, and document policy-pinned `gh attestation verify` flags in your release guide.

### Extending Internally in `markurtz/hello-agentic`

- **Tune registry hosts and ecosystem policies:** Add custom registry egress domains to `includes/ci.jinja`, adjust Rust advisory exemptions with explicit review dates in `template/.config/{% raw %}{% if 'rust' in enabled_blocks %}deny.toml{% endif %}{% endraw %}.jinja`, and verify workflow/policy invariants with `mise run self`, `mise run check`, and `tests/integration/test_github_files.py`.
- **Enable transitive workflow locks:** Run `mise run repo:lock-actions` in any rendered repository (or root) to commit `.github/workflows/actions.lock`; CI and Renovate pick up verification and bump constraints automatically.

## See Also

- [Concepts Hub](../index.md) · [Architecture Overview](../../project/architecture.md) · [The Four-Tier File Ownership Model](../architecture/generated-and-owned-files.md)
- [GitHub Actions and Supply-Chain Hardening](../workflows/workflow-architecture-and-security.md) · [Release Engineering and Trusted Publishing](../workflows/release-workflows.md) · [Dependency Automation, Cooldowns and Update Pipelines](../workflows/dependency-automation.md)
- [Security Policy, Security Insights, and OSPS Baseline](security-and-osps-baseline.md) · [Unified Interface: `mise.toml`, Tool Pinning and Verbs](mise-and-standard-verbs.md) · [Verifying Releases](../../guides/verifying-releases.md)
