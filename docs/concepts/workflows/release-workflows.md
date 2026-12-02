---
title: "Release Engineering and Trusted Publishing"
description: "Why markurtz/hello-agentic isolates tag-triggered builds with zero caches and domain allowlists, publishes across PyPI, crates.io, npm, and GHCR via OIDC provenance without 2FA queues, and ships full SPDX 3.0/2.3 SBOMs inside Immutable Releases."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Release Engineering and Trusted Publishing

Shipping packages, container images, CLI binaries, and desktop installers sits at the highest-privilege boundary in a repository. A poisoned pull-request cache, leaked registry API token, or retroactively modified Git tag can turn a clean commit on `main` into compromised artifacts for downstream users. Relying on static secret rotation or registry provenance alone leaves seams whenever release workflows reuse branch caches, rebuild unattested archives between jobs, or leave published assets mutable.

`markurtz/hello-agentic` closes those seams through three architectural choices implemented across `release.yml`, `release-manual.yml`, `release-pr.yml`, `agent-changelog.md`, `.config/mise/tasks/release/*`, and `.github/settings.toml`:

- **Isolated zero-cache builds from protected `main` tags:** Every release runs only from a `v*` tag whose commit is an ancestor of `main`, builds on pinned runners with `cache-mode: none` and zero-SaaS `bullfrog` egress allowlists, and attests artifacts before registry jobs run.
- **Passwordless OIDC publishing with provenance everywhere possible:** PyPI (PEP 740), crates.io, npm (`npm publish --provenance`), and GHCR (`artifact-metadata: write`) authenticate with short-lived workflow tokens behind one human `release` approval gate, eliminating stored registry secrets and post-CI 2FA staging queues.
- **Full SPDX coverage and Immutable GitHub Releases:** Every release publishes 1-to-1 SPDX 3.0 sidecars for every built asset, a release-wide SPDX 2.3 SBOM with GitHub SBOM attestations, an attested `dist/SHA256SUMS` manifest, and draft-then-publish Immutable Releases alongside versioned `gh-pages` documentation.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Contributors, release engineers, and platform adopters looking to understand, customize, or reuse `markurtz/hello-agentic`'s release model in their own repositories.
> - **Core Artifacts:** `.github/workflows/{release,release-manual,release-pr}.yml`, `template/.github/workflows/{% raw %}{% if agent_workflows and 'changelog' in agent_intake %}agent-changelog.md{% endif %}{% endraw %}.jinja`, `.config/mise/tasks/release/{_lib.sh,verify,build,publish,notices,pr}` (plus conditional `stamp`), `includes/ci.jinja`, `.github/settings.toml`, and `docs/guides/verifying-releases.md`.
> - **Standards & Specifications:** [SLSA `v1.2` Build Track](https://slsa.dev/spec/v1.2/build-track-basics), [OpenSSF OSPS Baseline `v2026.08.28`](https://baseline.openssf.org/versions/2026-08-28), [GitHub Immutable Releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases), [PEP 740](https://peps.python.org/pep-0740/), [SPDX `3.0.1`](https://spdx.github.io/spdx-spec/v3.0.1/), and [OpenSSF Scorecard](https://raw.githubusercontent.com/ossf/scorecard/main/docs/checks.md).

## Why Release Pipelines Need Hard Trust Boundaries

Supply-chain incidents over the past two years highlight four failure modes that single-control setups fail to stop:

- **Shared caches outlive pull-request isolation:** In the December 2024 [Ultralytics PyPI compromise (`#18027`)](https://github.com/ultralytics/ultralytics/issues/18027), attackers tainted CI build caches to ship cryptominer-infected wheels even while the Git repository remained clean. Enforcing `cache-mode: none` at the platform layer guarantees release builds never read or write shared caches.
- **Mutable action tags harvest runner memory:** Compromised maintainer credentials in [`reviewdog/action-setup` (`CVE-2025-30154`)](https://github.com/advisories/GHSA-qmg3-hpqr-gqvc) and [`tj-actions/changed-files` (`CVE-2025-30066`)](https://github.com/advisories/GHSA-mrrh-fwg8-r2c3) hijacked version tags to dump secrets and runner memory across tens of thousands of repositories. Full 40-hex SHA pinning paired with runtime domain allowlists stops both silent action swaps and unauthorized outbound exfiltration.
- **Published assets and Git tags remain vulnerable post-release:** During the March 2026 [`aquasecurity/trivy` compromise (`CVE-2026-33634`)](https://github.com/advisories/GHSA-69fq-xp46-6x23), attackers pushed a malicious GitHub release, force-pushed repository tags, and replaced published installer archives. Enabling GitHub Immutable Releases alongside `[rulesets.release-tags]` locks both release assets and `v*` tags after publication.
- **Long-lived tokens and `GITHUB_TOKEN` trigger loops create operational fragility:** Following automated npm token worms, GitHub permanently [revoked all classic npm tokens (`2025-12-09`)](https://github.blog/changelog/2025-12-09-npm-classic-tokens-revoked-session-based-auth-and-cli-token-management-now-available/) in favor of OIDC Trusted Publishers. Meanwhile, automating release PRs or tags with the default `GITHUB_TOKEN` hits [GitHub's trigger prevention rules](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow): pushes from `GITHUB_TOKEN` never trigger `release.yml`, and `GITHUB_TOKEN` commits on `pull_request` stall in an `approval-required` state unless a short-lived GitHub App token (`Bots App`) is used.

## How the Release Lifecycle Fits Together

Rather than combining pull-request validation, post-merge delivery, changelog preparation, and package publication into one workflow, repositories split them into focused files connected by explicit triggers and [reusable workflows](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows):

```mermaid
flowchart LR
    pr["PR opened or updated"] --> pr_wf["pr.yml and pr-hygiene.yml gates"]
    pr_wf --> merge["Squash merge to main strict=false"]
    merge --> main_wf["main.yml trunk CI dev docs and :dev OCI"]
    merge --> nightly_wf["nightly.yml full matrix coverage ratchet and :nightly OCI"]
    merge --> rel_man["release-manual.yml permanent break-glass tagger"]
    merge --> rel_pr["release-pr.yml gated PR prep on release/next"]
    rel_pr --> ag_ch["agent-changelog.md bot-safe CHANGELOG polish"]
    ag_ch --> pr_wf
    rel_man --> tag["v* tag on main via Bots App"]
    rel_pr --> tag
    tag --> rel_wf["release.yml zero-cache OIDC and Immutable Release"]
```

Keeping release preparation separate from `release.yml` lets every job declare the exact minimum credentials it requires:

| Workflow File | Triggers & Branch Scope | Credential & Isolation Model | Role in the Release Lifecycle |
| :--- | :--- | :--- | :--- |
| **`release-manual.yml`** | `workflow_dispatch` (`version` input); refuses non-`main` refs | `permissions: {}`; `cache-mode: none`; `environment: bots`; `bullfrog` block (`enable-sudo: false`); Bots App `contents: write` | Permanent break-glass tagger matching peer projects (`astral-sh/uv`, `jdx/mise`, `pytest-dev/pytest`): verifies SemVer and `CHANGELOG.md`, then tags `main`. |
| **`release-pr.yml`** | `push: [main]`, `workflow_dispatch`; gated behind `vars.RELEASE_PR_ENABLED == 'true'` | Same `bots` environment + `bullfrog` block; Bots App `contents: write`, `pull-requests: write`; includes `ci-failure` | Maintains a `release: vX.Y.Z` pull request on `release/next` and tags `main` on merge once [`markurtz/git-versioned`](https://raw.githubusercontent.com/markurtz/git-versioned/main/README.md) ships `release-pr`. |
| **`agent-changelog.md`** *(opt-in)* | `pull_request` on same-repo `release/next` (`opened`, `synchronize`, `labeled: agent:changelog`) | `ubuntu-slim` `check` gate skips `github-actions[bot]` & `Assisted-by:` commits; read-only `agent` -> `detection` -> `safe_outputs` (`CHANGELOG.md` only) | Polishes merged PR summaries into clean release notes (`required-title-prefix: "release: "`) and uses `BOTS_APP_*` tokens so commits fire `pr.yml` automatically. |
| **`release.yml`** | `push: tags: ["v*"]` and `workflow_dispatch` (`if: github.ref_type == 'tag'`) | `permissions: {}` top-level; `cache-mode: none`; pinned runners (`ubuntu-26.04`, `ubuntu-22.04` LTS for `desktop`, `macos-26`, `windows-2025`, `windows-11-arm`); per-job OIDC | Runs the 7-stage release pipeline: verify, clean build and provenance, human approval, parallel registry publishing, Immutable Release assembly, and versioned docs. |

## The Seven Stages of `release.yml`

Inside `release.yml`, every tagged run progresses through seven ordered stages modeled after [SLSA `v1.2` provenance distribution](https://slsa.dev/spec/v1.2/distributing-provenance) and native [GitHub Workflow Commands](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-commands):

```mermaid
flowchart LR
    s1["1 Verify tag CHANGELOG and main ancestry"] --> s2["2 Build packages artifacts and provenance"]
    s2 --> s3["3 Approve once in release environment"]
    s3 --> s4["4 Publish in parallel via OIDC and provenance"]
    s4 --> s5["5 Generate full SPDX SHA256SUMS and Immutable Release"]
    s5 --> s6["6 Deploy versioned docs to gh-pages"]
    s6 --> s7["7 Write summary ledger and ci-failure status"]
```

1. **Stage 1 — Verify (`verify`):** Confirms `github.ref_type == 'tag'` (stopping accidental branch dispatches cleanly while leaving `ci-failure` untouched via `skip_if="github.ref_type != 'tag'"`) and runs `mise run release:verify --tagged "$TAG"`. That script validates strict SemVer format, checks that `CHANGELOG.md` has a dated `## [X.Y.Z] - YYYY-MM-DD` section with entries (keeping `.github/security-insights.yml` `last-updated` accurate), and verifies `git merge-base --is-ancestor HEAD origin/main` so tags on feature branches cannot publish.
2. **Stage 2 — Clean Build and Provenance (`build`, `wheels`, `cli`, `desktop`):** All enabled build jobs execute from scratch with `cache-mode: none` and `setup(cache="none")`. `build` runs `mise run release:build "$TAG"` to create Python wheels/sdists, Rust/Node artifacts, `THIRD_PARTY_LICENSES.txt`, and `-source.tar.gz`, while matrix jobs build native `python-ext` wheels, `cargo-dist` CLI archives, and Tauri 2 desktop installers. Each job immediately signs build provenance via [`actions/attest@v4`](https://github.com/actions/attest/releases/tag/v4.0.0) (`v4.2.2`, replacing deprecated `actions/attest-sbom` per [its deprecation README](https://raw.githubusercontent.com/actions/attest-sbom/main/README.md)) and uploads immutable 14-day staging artifacts (`build` also attests the source archive's SPDX 2.3 SBOM).
3. **Stage 3 — Single Human Approval Gate (`approve`):** Every registry and GitHub Release job depends on `approve` inside the protected [`release` environment](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments). This job carries zero secrets and base domains only. When `governance_model == 'council'` or two or more release maintainers are listed in `.github/settings.toml`, `prevent_self_review = true` ensures a second maintainer signs off before anything reaches a public registry.
4. **Stage 4 — Parallel OIDC Publishing (`pypi`, `crates`, `npm`, `ghcr`, `ghcr-api`):** Enabled publishers download the Stage 2 artifacts rather than rebuilding source code and push in parallel using federated identities. Each job declares `jobs.<id>.environment.url` so the GitHub Deployments tab links directly to every published package and container image.
5. **Stage 5 — Full SPDX Assembly and Immutable Release (`github-release`):** Downloads all staging artifacts (`dist` plus `wheels-*`, `cli-*`, and `desktop-*`), generates missing `<asset>.spdx.json` (SPDX 3.0) sidecars for every compiled binary and archive, creates one release-wide SPDX 2.3 SBOM (`<repo>-<version>-release-spdx2.spdx.json`) attested across all built release assets (`build/subjects/*`), computes `dist/SHA256SUMS` over every file in `dist/`, attests `dist/SHA256SUMS`, and runs `mise run release:publish "$TAG"`.
6. **Stage 6 — Versioned Documentation (`docs-release`):** Runs downstream of `github-release` inside `environment: { name: pages, url: <docs>/latest/ }` with job-level `concurrency: { group: gh-pages, cancel-in-progress: false, queue: max }`. Waiting behind an active `main.yml` `/dev/` deploy or `previews.yml` `/pr-<n>/` push never cancels the release, and pre-release tags (`*-*`) skip updating `/latest/`.
7. **Stage 7 — Consolidated Reporting (`Summarize the release` + `ci-failure`):** `github-release` writes a Markdown ledger to `$GITHUB_STEP_SUMMARY` with clickable links to the GitHub Release, `SHA256SUMS` asset count, active package registries, GHCR images, and docs, while `ci.failure_notice(...)` maintains one deduplicated `ci-failure: release` issue if any tagged run fails.

## Passwordless Publishing, Full SPDX Coverage, and Runner Hardening

Repositories ban static registry tokens (`PYPI_*`, `NPM_TOKEN`, `CARGO_REGISTRY_TOKEN`) across `.github/settings.toml` and enforce that policy weekly via `mise run repo:apply --check`. Instead, each target restricts OIDC trust to `tags = ["v*"]` environments and publishes with provenance wherever the ecosystem supports it:

| Distribution Target | Action / Tool Pin | Federation Mechanism | Provenance & Retry Contract |
| :--- | :--- | :--- | :--- |
| **PyPI / TestPyPI (`pypi`)** | [`pypa/gh-action-pypi-publish`](https://raw.githubusercontent.com/pypa/gh-action-pypi-publish/unstable/v1/action.yml) (`v1.14.3`) | OIDC Trusted Publisher (`id-token: write`, [PyPI Trusted Publishers](https://docs.pypi.org/trusted-publishers/)) | Emits [PEP 740 digital attestations](https://docs.pypi.org/attestations/) by default; `skip-existing: true` makes partial retries idempotent. |
| **crates.io (`crates`)** | [`rust-lang/crates-io-auth-action`](https://raw.githubusercontent.com/rust-lang/crates-io-auth-action/main/README.md) (`v1.0.6`) + [Rust `1.90.0+`](https://blog.rust-lang.org/2025/09/18/Rust-1.90.0/) | OIDC JWT exchanged for a short-lived token ([RFC 3691](https://blog.rust-lang.org/2025/07/11/crates-io-development-update-2025-07/)) and auto-revoked in `post` | Runs `release:stamp` (`uv` installed under `cache: none` when `python-ext` is active) and native `cargo publish --workspace --locked --allow-dirty` in topological order. |
| **npm (`npm`)** | `npm publish --provenance` (`npm 12.2.3`) | [npm Trusted Publishers](https://docs.npmjs.com/trusted-publishers) (`id-token: write`, `npm >= 11.5.1`) | Publishes Stage 2 tarballs directly on maintainer approval with [npm provenance statements](https://docs.npmjs.com/generating-provenance-statements) (`--tag next` on pre-releases) — no secondary 2FA staging queue. |
| **GHCR (`ghcr`, `ghcr-api`)** | `docker/build-push-action@v7.4.0` via `ci.image_publish` | Scoped `GITHUB_TOKEN` (`packages: write`) + `id-token: write`, `attestations: write`, `artifact-metadata: write` | Attaches BuildKit `sbom: true` + `provenance: mode=max` and pushes Sigstore attestations (`actions/attest` with `push-to-registry: true` + org metadata record). |
| **CLI (`cli`, `cli-global`) & Desktop (`desktop`)** | [`axodotdev/cargo-dist`](https://github.com/axodotdev/cargo-dist/releases/tag/v0.34.0) (`0.34.0`) & Tauri 2 | Scoped `GITHUB_TOKEN` + `id-token: write`, `attestations: write` | Matrix builds 8 CLI targets (`cargo-zigbuild` GNU `2.17`/`2.28` + static `musl` allowing `ziglang.org`, macOS arm64/x64, Windows x64/arm64) with host-generated completions and man pages, `cli-global` assembles XDG installers and retains `dist-manifest.json` before `approve` (skipped by per-file `syft`), alongside 5 Tauri 2 desktop legs (Ubuntu `22.04` LTS x64/ARM64 allowing `ports.ubuntu.com`, universal macOS with ad-hoc `"-"` signing, Windows x64, and Windows ARM64 NSIS; see [Tauri v2 signing](https://v2.tauri.app/distribute/sign/macos/)). |

### Full SPDX Coverage and Immutable Releases

Setting `immutable_releases = true` in `.github/settings.toml` (applied via [GitHub's Immutable Releases API](https://docs.github.com/en/rest/repos/repos#enable-immutable-releases)) locks uploaded assets and the `v*` Git tag the moment a release becomes public. Because published releases cannot accept additional files afterward, `mise run release:publish` creates a **draft** release first, verifies `CHANGELOG.md` notes and `dist/SHA256SUMS` are non-empty, uploads every asset and SBOM, and flips `--draft=false` only after all files are present.

Inspecting `actions/attest@v4` (`src/sbom.ts`) reveals one parser constraint: GitHub Artifact Attestations accept SPDX 2.x JSON (`spdxVersion` + `SPDXID`) or CycloneDX JSON, whereas SPDX 3.0 JSON-LD graphs are not yet accepted as `sbom-path` predicates. Combining both layers delivers complete coverage without sacrificing either standard:

1. **Per-asset SPDX 3.0.1 sidecars:** Every archive, wheel, CLI binary, and desktop installer ships with a matching `<asset>.spdx.json` generated by `syft`.
2. **Release-wide SPDX 2.3 GitHub SBOM attestations:** `build` generates an SPDX 2.3 SBOM for the `-source.tar.gz` archive (`sbom-path` on source), and `github-release` generates a unified `<repo>-<version>-release-spdx2.spdx.json` covering all release assets, attaches it as an attested SPDX 2.3 predicate across `build/subjects/*`, and includes it in `dist/SHA256SUMS` alongside the release download.
3. **End-user verification (`docs/guides/verifying-releases.md`):** Consumers validate integrity locally with `sha256sum --check SHA256SUMS` and verify cryptographic provenance and SPDX 2.3 SBOMs with `gh attestation verify <file> --repo <owner>/<repo> --signer-workflow <owner>/<repo>/.github/workflows/release.yml --source-ref refs/tags/vX.Y.Z --deny-self-hosted-runners` ([GitHub Artifact Attestations](https://docs.github.com/en/actions/concepts/security/artifact-attestations)).

### Zero-SaaS Runner Isolation (`bullfrog`) and Rulesets

Every release workflow avoids external telemetry platforms and isolates runner execution with four controls configured cleanly in `includes/ci.jinja` and `.github/settings.toml`:

- **Open-source `bullfrog` domain allowlists:** Linux VM jobs run [`bullfrogsec/bullfrog`](https://github.com/bullfrogsec/bullfrog) (`v0.11.1`) in `block` mode (`dns-policy: allowed-domains-only`, no `api-token` SaaS export, telemetry kept in `$GITHUB_STEP_SUMMARY`). Allowed domain lists split cleanly into `setup_endpoints`, `pipx_endpoints`, `sigstore_endpoints`, `pypi_endpoints`, `maturin_endpoints`, `rust_endpoints`, `npm_endpoints`, `oci_endpoints`, `desktop_endpoints`, `docs_endpoints`, and composed `dependency_endpoints` for dependency automation. Ubuntu apt mirrors remain strictly isolated inside `desktop`.
- **Sudo lock (`enable-sudo: false`):** Non-Docker, non-`apt` release jobs pass `disable_sudo=true` (`enable-sudo: false`), keeping `enable-sudo` enabled only where manylinux containers (`wheels`), `apt-get` (`desktop`), or Buildx (`ghcr`, `ghcr-api`) need root privileges.
- **Zero-cache pinned runners:** Every release job declares `cache-mode: none` ([workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)) and pins OS labels (`ubuntu-26.04`, `ubuntu-26.04-arm`, `macos-26`, `windows-2025`) so upstream runner image rollouts never alter release toolchains unannounced.
- **Tag protection (`[rulesets.release-tags]`):** Locks `refs/tags/v*` against unauthorized creation, updates, or deletion (`bypass = ["bots", "admin"]`), restricting automated tag creation to the short-lived Bots App token minted by `release-manual.yml` or `release-pr.yml`.

## Design Trade-Offs and Alternatives

Inspecting live release workflows across active open-source projects—including [`astral-sh/uv`](https://github.com/astral-sh/uv/blob/main/.github/workflows/release.yml), [`astral-sh/ruff`](https://github.com/astral-sh/ruff/blob/main/.github/workflows/release.yml), [`jdx/mise`](https://github.com/jdx/mise/blob/main/.github/workflows/release.yml), [`oxc-project/oxc`](https://github.com/oxc-project/oxc/blob/main/.github/workflows/release_crates.yml), [`sigstore/sigstore-python`](https://github.com/sigstore/sigstore-python/blob/main/.github/workflows/release.yml), [`pytest-dev/pytest`](https://github.com/pytest-dev/pytest/blob/main/.github/workflows/deploy.yml), [`copier-org/copier`](https://github.com/copier-org/copier/blob/master/.github/workflows/release.yml), and [`biomejs/biome`](https://github.com/biomejs/biome/blob/main/.github/workflows/release.yml)—surfaces the core trade-offs:

| Design Area | Chosen Approach | Alternative & Strongest Case | Trade-Off Accepted |
| :--- | :--- | :--- | :--- |
| **Provenance generator** | `actions/attest@v4.2.2` (SLSA Build L2) | [`slsa-github-generator`](https://github.com/slsa-framework/slsa-github-generator/blob/main/README.md) (SLSA L3) or Cosign/GPG keys | `slsa-github-generator` is unmaintained and GPG/Cosign add key management; `actions/attest` provides keyless Sigstore Build L2 native to GitHub-hosted runners. |
| **SBOM format** | Per-asset SPDX 3.0 sidecars + release SPDX 2.3 attestation | CycloneDX JSON (`syft -o cyclonedx-json`) everywhere | Keeps REUSE/SPDX ecosystem alignment and satisfies `actions/attest`'s SPDX 2.x schema at the cost of emitting a unified SPDX 2.3 manifest alongside 3.0 sidecars. |
| **Release PR & manual fallback** | Permanent break-glass `release-manual.yml` + gated `release-pr.yml` | `release-please`, `release-plz`, or `changesets` | Avoids external release-bot state outside `gitversioned`, accepting manual `workflow_dispatch` tagging until `gitversioned release-pr` ships. |
| **PyPI upload** | `pypa/gh-action-pypi-publish@v1.14.3` | `uv publish` + `astral-sh/attest-action` (`astral-sh/uv`) | One official PyPA action bundles OIDC exchange, PEP 740 attestations, and `skip-existing: true` with minimal workflow boilerplate. |
| **npm publishing** | Direct `npm publish --provenance` | [npm Staged Publishing (`npm stage publish`)](https://github.blog/changelog/2026-05-22-staged-publishing-and-new-install-time-controls-for-npm/) | Keeps maintainer approval centralized once in GitHub (`environment: release` with `prevent_self_review`) rather than requiring a second manual 2FA promotion on `npmjs.com`. |
| **Desktop installers** | Unsigned Tauri 2 bundles + `actions/attest` | Apple Developer ID notarization + [Windows Authenticode](https://v2.tauri.app/distribute/sign/windows/) | Preserves zero-secret template renders out of the box; adopters shipping consumer GUI apps must add platform signing certificates later. |
| **Versioned docs** | `gh-pages` branch + `mike` (`contents: write`, `queue: max`) | `actions/deploy-pages` (`pages: write`) | Artifact Pages replaces the entire site per deploy and cannot serve `/X.Y/`, `/latest/`, `/dev/`, and PR `/pr-<n>/` previews side by side. |

> [!WARNING]
> **Operational Prerequisites**
>
> Release automation does not remove first-time registry setup or code review on `main`. Both crates.io and npm Trusted Publishing require creating the package once before binding a workflow publisher on `crates.io` or `npmjs.com`, and `actions/attest` proves which commit on `main` produced an artifact rather than auditing code logic. Keep branch protections active on `main`, store zero static publishing secrets, and wire OS code-signing certificates before distributing `desktop` installers to end users.

## Adopting or Extending This Pattern

### Adapting Outside `markurtz/hello-agentic`

Repositories using standard GitHub Actions can adopt these safeguards incrementally without Copier:

1. **Enforce tag-on-`main` ancestry and `cache-mode: none`:** Verify `github.ref_type == 'tag'` and `git merge-base --is-ancestor HEAD origin/main` in job 1, isolate build and publish jobs across workflow artifacts, and disable CI caches on every release job.
2. **Replace static registry secrets with OIDC + one human gate:** Put a protected `release` environment (`prevent_self_review` for multi-maintainer teams) ahead of parallel OIDC upload jobs (`gh-action-pypi-publish`, `crates-io-auth-action`, `npm publish --provenance`), and wrap Linux VM jobs with `bullfrog` in `block` mode (`no api-token`).
3. **Seal releases cleanly:** Enable GitHub Immutable Releases, attest provenance + SPDX 2.3 SBOMs + `SHA256SUMS` via `actions/attest@v4`, create releases as drafts, upload all assets, and flip `--draft=false` last.

### Extending Internally in `markurtz/hello-agentic`

Within repositories generated from `markurtz/hello-agentic`:

- **Configure registries, dry runs, and governance:** Update template answers via `mise run hello-agentic:update` or `copier update --data ...` (never edit `.copier-answers.yml` by hand), edit `[[maintainers]]` in `.config/community.toml` and run `mise run repo:gen` to sync `[environments.release]` `reviewers` and `prevent_self_review` in `.github/settings.toml` (editing other custom settings in `.github/settings.toml` directly), add any custom release egress hosts to the matching slice in `includes/ci.jinja`, and apply settings with `mise run repo:apply`.
- **Add desktop code signing or enable automated release PRs:** Gate Apple/Windows signing secret steps inside the `desktop` job of `template/.github/workflows/release.yml.jinja`, and set `RELEASE_PR_ENABLED=true` once `gitversioned` supports `release-pr` (keeping `release-manual.yml` ready for emergency tags).

## See Also and References

- **Companion workflow concepts:** [Concepts Hub](../index.md) · [GitHub Actions and Supply-Chain Hardening](workflow-architecture-and-security.md) · [The Staged CI Pipeline and PR Gate](ci-pipeline-and-pr-checks.md) · [Post-Merge Verification, Failure Issues and Previews](post-merge-and-preview-workflows.md) · [Scheduled Hygiene, Nightly, Weekly and Security](scheduled-hygiene-and-security-workflows.md) · [Dependency Automation, Cooldowns and Update Pipelines](dependency-automation.md) · [CI Agents with GitHub Agentic Workflows (`gh-aw`)](agent-workflows.md) · [Settings as Code, Rulesets, Labels and Bots App](github-settings-and-bots-app.md)
- **Operational release guides:** [GitHub Setup and Releasing](../../guides/github-setup.md) · [Verifying Releases](../../guides/verifying-releases.md) · [Versioning Policy](../../project/versioning.md) · [Security Baseline](../../project/security-baseline.md)
- **Upstream references:** [SLSA `v1.2` Release](https://slsa.dev/blog/2025/11/announce-slsa-v1.2) · [GitHub Immutable Releases GA](https://github.blog/changelog/2025-10-28-immutable-releases-are-now-generally-available/) · [crates.io RFC 3691](https://github.com/rust-lang/rfcs/pull/3691) · [`actions/attest` README](https://raw.githubusercontent.com/actions/attest/main/README.md) · [`actions/attest` `src/sbom.ts`](https://raw.githubusercontent.com/actions/attest/main/src/sbom.ts) · [`actions/attest` `src/attest.ts`](https://raw.githubusercontent.com/actions/attest/main/src/attest.ts)
