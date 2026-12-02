---
title: "Dependency Automation, Cooldowns and Update Pipelines"
description: "Why markurtz/hello-agentic treats dependency automation as a selectable, zero-SaaS architecture—combining dual-layer 7-day release cooldowns across update bots and native package managers with hardened runner isolation, read-only tool caching, and unified PR/CD verification."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Dependency Automation, Cooldowns and Update Pipelines

Automated dependency updating fails when treated as an isolated bot toggle: pulling brand-new package releases immediately turns CI runners into detonation environments for supply-chain worms, mismatched cooldowns between bots and package managers break lockfile generation, third-party SaaS apps request broad write access, and uncoordinated bot PRs bypass or stall required status checks. Rather than hardcoding a single vendor across every project, `markurtz/hello-agentic` composes dependency automation as one selectable, layered pipeline:

- **Tool selection fitted to the repository:** Repositories pick `dependency_updater` (`renovate`, `dependabot`, or `none`) in `copier.yml`, with `mise run repo:gen` generating `.github/renovate.json5` or `.github/dependabot.yml` and keeping `[security] automated_security_fixes` synchronized in `.github/settings.toml`.
- **Dual-layer cooldowns with advisory bypasses:** Routine non-major updates wait **7 days** (**14 days** for majors) inside the update bot while `pnpm`, `uv`, and Cargo enforce matching **7-day** native resolver floors (`mise` enforces a **24-hour** default) so transitive resolution and local installs share the same buffer, with `minimumReleaseAgePackageManagerSync: true` coordinating urgent CVE lockfile updates.
- **Zero-SaaS runner hardening and unified PR/CD gates:** Self-hosted Renovate executes inside `.github/workflows/dependencies.yml` using locked project tools (`$/.github/actions/setup` under `cache-mode: read`), open-source [`bullfrogsec/bullfrog`](https://github.com/bullfrogsec/bullfrog) egress blocking (`enable-sudo: false`, zero external telemetry), and short-lived GitHub App tokens (`BOTS_APP_*`), feeding the same four-stage `pr.yml` / `ci.yml` pipeline, `pr-hygiene.yml` gate, and `$GITHUB_STEP_SUMMARY` reporting channels as contributor pull requests.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Contributors, maintainers, and platform adopters looking to understand, reuse externally, or extend `markurtz/hello-agentic`'s dependency-automation model.
> - **Artifacts:** `copier.yml`, `.config/mise/tasks/repo/gen`, `.github/workflows/dependencies.yml`, `.github/renovate.json5` or `.github/dependabot.yml`, `.github/settings.toml`, `pyproject.toml`, `.cargo/config.toml`, `pnpm-workspace.yaml`, `.pre-commit-config.yaml`, and `.github/workflows/{pr,pr-hygiene,ci,pr-report,maintenance,agent-bot-fix}.yml`.
> - **Standards and Tooling:** [OpenSSF OSPS Baseline `v2026.08.28`](https://baseline.openssf.org/versions/2026-08-28) (`OSPS-BR-05.01`, `OSPS-QA-02.01`, `OSPS-VM-05.01`, `OSPS-VM-05.03`), OpenSSF Scorecard [`Dependency-Update-Tool`](https://github.com/ossf/scorecard/blob/main/checks/raw/dependency_update_tool.go), [`actions/dependency-review-action`](https://github.com/actions/dependency-review-action) (`v5.0.1`), and [`renovatebot/github-action`](https://github.com/renovatebot/github-action) (`v46.3.15`).

## Why Naive Dependency Automation Breaks Under Modern Attacks

Four operational and security realities make "enable a bot and auto-merge patches" brittle in modern software supply chains:

- **Self-propagating worms strike before advisories exist:** In September 2025, the [CISA Shai-Hulud advisory](https://www.cisa.gov/news-events/alerts/2025/09/23/widespread-supply-chain-compromise-impacting-npm-ecosystem) and [Wiz Research analysis](https://www.wiz.io/blog/shai-hulud-npm-supply-chain-attack) documented malicious `postinstall` scripts stealing cloud and GitHub credentials across more than 500 npm packages within hours of release. In June 2026, [Red Hat Security Bulletin `RHSB-2026-006`](https://access.redhat.com/security/vulnerabilities/RHSB-2026-006) (*Miasma*) and [StepSecurity's analysis](https://www.stepsecurity.io/blog/multiple-redhat-cloud-services-npm-packages-compromised) showed compromised maintainer CI publishing 32 `@redhat-cloud-services` packages via OIDC trusted publishing—proving that upstream OIDC does not protect consumers who install brand-new releases before detection.
- **Most supply-chain exposure windows are measured in days:** Empirical tracking by [William Woodruff](https://blog.yossarian.net/2025/11/21/We-should-all-be-using-dependency-cooldowns) (*General Reference*) shows 8 of 10 prominent 2024–2025 compromises (`Ultralytics`, `tj-actions`, `chalk`, `Nx`, `rspack`, `web3.js`) were discovered and yanked within **7 days** (9 of 10 within **14 days**). Likewise, [Tanaka et al. (NAIST `arXiv:2609.16605`)](https://arxiv.org/abs/2609.16605) found that **97.2%** of repositories using Dependabot cooldowns rely on a uniform general delay, with **64.3%** choosing **7 days**.
- **Bot-only cooldowns miss transitive graphs and mismatched floors break lockfiles:** Renovate's [Minimum Release Age documentation](https://docs.renovatebot.com/key-concepts/minimum-release-age/) notes that bot delays apply to direct manifest bumps rather than transitive dependencies resolved during lockfile regeneration. Conversely, if a package manager enforces a stricter native cooldown than the bot (for example, a 7-day `pnpm` floor paired with a 3-day bot patch delay), `pnpm install` fails branch lockfile updates with `ERR_PNPM_NO_MATURE_MATCHING_VERSION`.
- **Unbounded runners expose credentials and build state:** [Fifteen 2026 Renovate advisories](https://github.com/renovatebot/renovate/security/advisories) (`CVE-2026-110865`–`110868`, `CVE-2026-88880`–`88889`, `CVE-2026-76226`) highlight why self-hosted update runners must stay current (`v46.3.15` / Renovate `44.259+`), drop `sudo`, block unauthorized outbound egress, isolate caches, and keep script execution scoped strictly to trusted managers.

## Choosing a Dependency Updater Without Vendor Lock-In

Good dependency automation matches tooling to a repository's manifest surface, security boundary, and tolerance for Actions runner minutes. With [GitHub Dependabot introducing a 3-day default cooldown](https://github.blog/changelog/2026-07-14-dependabot-version-updates-introduce-default-package-cooldown/) alongside [npm v12 install-script hardening](https://github.blog/security/supply-chain-security/disrupting-supply-chain-attacks-on-npm-and-github-actions/), single-language projects rarely need a custom runner just to stay current:

| Criterion | GitHub Dependabot (`dependabot`) | Self-Hosted Renovate (`renovate`, Default) | Hosted Mend Renovate | Manual (`none`) |
| :--- | :--- | :--- | :--- | :--- |
| **App / Secret Setup** | Built into GitHub (`automated_security_fixes = true`) | Owner GitHub App (`BOTS_APP_CLIENT_ID`, `BOTS_APP_PRIVATE_KEY`) so PRs start CI | Third-party SaaS app install | None |
| **Actions Runner Cost** | Zero for checks (CI runs only on opened PRs) | Scheduled `dependencies.yml` every 4h (`ubuntu-26.04`) | Zero for checks | Zero |
| **Cooldown Control** | `cooldown: default-days: 7` in `.github/dependabot.yml`; immediate CVE PRs | `7 days` / `14 days` + `minimumReleaseAgePackageManagerSync: true` | `minimumReleaseAge` without custom scripts | Local resolver floors only |
| **Toolchain & Custom Managers** | Standard ecosystems (`github-actions`, `uv`, `cargo`, `npm`, `docker`) | Adds [`mise`](https://docs.renovatebot.com/modules/manager/mise/), [`copier`](https://docs.renovatebot.com/modules/manager/copier/), [`pre-commit`](https://github.com/renovatebot/renovate/blob/main/lib/modules/manager/pre-commit/index.ts), `devcontainer`, and `custom.regex` | Blocks `copier --trust`, `mise lock`, and tasks | Manual `mise run hello-agentic:update` |
| **Derived File Sync** | Follow-up commit or CI repair required | Native `postUpgradeTasks` running `mise trust --all` and `mise run --quiet gen` | Blocked | Manual `mise run gen` |
| **OpenSSF Scorecard** | Passes `Dependency-Update-Tool` | Passes `Dependency-Update-Tool` | Passes `Dependency-Update-Tool` | Scores **0** |

**General decision rule:** Pick **`dependabot`** for repositories whose manifests cover standard ecosystems without `mise`, `copier`, `.pre-commit-config.yaml`, or branch-level derived file generation. Choose **self-hosted Renovate** when you need automated `mise.lock` updates, `copier` template PRs, OCI digest pinning (`pinDigests`), `rust-toolchain.toml` and `dist-workspace.toml` tracking, or automatic derived-config and `README.md` regeneration via `postUpgradeTasks` without granting an external SaaS app write access. In `.github/settings.toml`, both modes enable `[security] vulnerability_alerts = true`, while `automated_security_fixes` enables Dependabot advisory PRs only when `dependency_updater == "dependabot"` so bots never open duplicate security PRs.

## Dual-Layer Cooldowns Across Bots and Package Managers

Every dependency update crosses two independent time gates: the **update bot** decides when to open a pull request, and the **native package manager** constrains both transitive dependencies inside lockfiles and ad-hoc manual installs on contributor laptops:

| Layer / File | Cooldown Policy | Scope Covered | Urgent Advisory & Edge Handling |
| :--- | :--- | :--- | :--- |
| **Renovate (`.github/renovate.json5`)** | `7 days` non-major, `14 days` major, `timestamp-optional`, `minimumReleaseAgePackageManagerSync: true` | Direct bumps across `mise`, `github-actions`, `pep621`, `cargo`, `npm`, `dockerfile`, `docker-compose`, `pre-commit`, `devcontainer`, `rust-toolchain.toml`, and `dist-workspace.toml` (`cargo-dist` group with `cli.toml`) | `vulnerabilityAlerts` (`minimumReleaseAge: null`, `at any time`), `pinDigest` (`null`), `copier` (`null`); passes sync flags to lockfile tools for CVE bumps |
| **Dependabot (`.github/dependabot.yml`)** | `cooldown: default-days: 7` | Weekly grouped `minor` and `patch` updates per enabled ecosystem plus `devcontainers` when `.devcontainer/` exists | Native Dependabot security updates bypass version cooldowns |
| **Node (`pnpm-workspace.yaml`)** | `minimumReleaseAge: 10080` (`7 days`) + `strictDepBuilds: true` | Transitive npm resolutions and local `pnpm install` | `minimumReleaseAgeExclude` (or bot sync) for < 7d CVE packages |
| **Python (`pyproject.toml`)** | `[tool.uv] exclude-newer = "7 days"` | Workspace and transitive PyPI resolutions via [`uv` resolution docs](https://docs.astral.sh/uv/concepts/resolution/) | Per-package `exclude-newer-package` override or Renovate sync for urgent CVEs |
| **Rust (`.cargo/config.toml`)** | `[registry] global-min-publish-age = "7 days"` | All Cargo workspace resolutions per [Rust RFC 3923](https://rust-lang.github.io/rfcs/3923-cargo-min-publish-age.html) | Env/CLI override or Renovate sync when cutting an < 7d security fix |
| **Toolchain (`mise`)** | Built-in `24h` default (`minimum_release_age`) | CLI pins in `.config/mise/conf.d/*.toml` per [`mise` Security Docs](https://mise.jdx.dev/security.html#minimum-release-age) | Keeps compiler/tool installations smooth locally while Renovate holds `mise` PRs for 7 days |

### Timestamp Handling Without Silent Stalls

Under Renovate 42+, `minimumReleaseAgeBehaviour: "timestamp-required"` stalls any source lacking registry publish timestamps (`git-tags` used by `copier`, non-Docker-Hub container registries such as `dhi.io`, `mcr.microsoft.com`, and `ghcr.io`, and floating tag pins). Setting `minimumReleaseAgeBehaviour: "timestamp-optional"` globally keeps package-manager registries with publish timestamps protected by the 7-day / 14-day cooldown rules without requiring brittle per-host container allowlists, while explicit rules set `minimumReleaseAge: null` for **`pinDigest`** (freezing mutable container tags immediately) and **`copier`** (`automerge: false`, `ignoreScripts: false`), and **`vulnerabilityAlerts`** bypasses cooldowns completely (`at any time`, labeled `deps` and `type:security`).

## End-to-End Integration With the Zero-SaaS CI/CD Pipeline

Dependency updates do not live beside CI/CD; they flow through the exact same read-only PR gates, default-branch reporting workers, stale exemptions, and delivery workflows as human contributions:

```mermaid
flowchart LR
    upd["Updater - dependencies.yml or Dependabot"] --> prb["Update PR with chore deps scope"]
    prb --> hyg["pr-hygiene.yml - Title check skips bot body"]
    prb --> pr["pr.yml - Read-Only Gate zero fork secrets"]
    pr --> in["Intake - live labels dco protected-paths dep-review"]
    pr --> ci["ci.yml - quality functional build e2e + docs-build"]
    in --> ok["ci-ok Required Check"]
    ci --> ok
    hyg --> rules["Main and Release Rulesets"]
    ok --> rules
    ok --> rep["workflow_run pr-report.yml - Labels and Comment"]
    ok --> fix["workflow_run agent-bot-fix.md - renovate or dependabot"]
    fix --> pr
    maint["maintenance.yml - deps Label Exempt"] --> prb
    rules --> rel["main.yml nightly.yml and release.yml OIDC"]
    upd --> sum["$GITHUB_STEP_SUMMARY and ci-failure Tracking"]
```

1. **Isolated self-hosted runner execution (`dependencies.yml`):**
   - **Zero-SaaS egress firewall and privilege drop:** The Linux runner (`ubuntu-26.04`) starts with open-source `bullfrog` (`egress-policy: block`, `dns-policy: allowed-domains-only`, bare `dependency_endpoints`, `enable-sudo: false`, zero external telemetry tokens).
   - **Read-only tool caching (`cache-mode: read`):** Rather than downloading floating tools from Containerbase at runtime (`RENOVATE_BINARY_SOURCE: install`), the job checks out the repository (`contents: read` at job scope, `permissions: {}` at workflow top level), installs pinned tools from `.config/mise/mise.lock` via `$/.github/actions/setup` with `cache: read` (warming caches populated on `main` without letting bot jobs write shared keys, plus `rustup` when Rust is active), and sets `RENOVATE_BINARY_SOURCE: global`. Because Renovate uses the exact locked Python/Copier environment (including `copier-template-extensions`), template updates behave identically to local `mise run hello-agentic:update` runs.
   - **Short-lived App authentication (`BOTS_APP_*`):** Pull requests created with GitHub's default `GITHUB_TOKEN` do not trigger `pull_request` workflows. Minting an ephemeral token via `actions/create-github-app-token` (`BOTS_APP_CLIENT_ID` variable guard + `BOTS_APP_PRIVATE_KEY` in the `main`-restricted `bots` environment, `workflows: write`, `vulnerability-alerts: read`) signs commits cleanly (`platformCommit: enabled`) so `pr.yml` and `pr-hygiene.yml` fire immediately.
   - **Strict config, scoped scripts, and sidecar hygiene:** Setting `RENOVATE_CONFIG_VALIDATION_ERROR: "true"` turns malformed `.github/renovate.json5` edits into hard failures; `ignoreScripts: true` keeps npm/PyPI lifecycle scripts disabled globally while allowing `ignoreScripts: false` + `RENOVATE_ALLOW_SCRIPTS: "true"` solely for `copier` (human-merged); `RENOVATE_ALLOWED_UNSAFE_EXECUTIONS` permits only `'["mise"]'`; `RENOVATE_ALLOWED_COMMANDS` locks `postUpgradeTasks` strictly to `^mise (trust --all|run --quiet gen)$`; root `.pre-commit-config.yaml` and `constraints.ghActionsLock` (for opt-in `.github/workflows/actions.lock`) are auto-detected; and a rule disables `**/.config/mise/locks/**` and `**/.mise/locks/**` outside the `mise` manager so sidecar files never spawn duplicate PRs.
2. **Pre-merge PR verification (`pr-hygiene.yml`, `pr.yml`, `ci.yml`):** Bot PRs carry `chore(deps): ...` titles so `pr-hygiene.yml` (`ubuntu-slim`, `cache-mode: none`, skipping human body-section prompts for `[bot]` users) turns green independently. Inside `pr.yml`, `dco` accepts verified signature bot commits on same-repo PRs, `dependency-review` (`actions/dependency-review-action@v5.0.1`, read-only on public repos or opt-in `DEPENDENCY_REVIEW_ENABLED`) checks new vulnerabilities and licenses in `$GITHUB_STEP_SUMMARY`, and `ci.yml` executes the four fail-fast stages (`quality -> functional -> build -> e2e`) plus post-E2E `docs-build` before aggregating into `ci-ok`.
3. **Auto-merge, repair loops, and stale immunity:** Development dependencies and container image digests (`dockerfile`, `docker-compose`, `devcontainer` via `pinDigests`, `automerge: true`) merge automatically once `ci-ok` and `pr | hygiene` pass, whereas runtime dependencies, `github-actions` (protected `.github/`), and `copier` updates wait for human approval. When a bot PR fails `pr.yml`, `pr-report.yml` applies status labels, optional `agent-bot-fix.md` (`branches: ["renovate/**", "dependabot/**"]`) makes one bounded-log repair attempt (`!Assisted-by:` loop guard), and `maintenance.yml` exempts `"deps"` from stale closure so Renovate's `Dependency Dashboard` never expires.
4. **Native run reporting (`$GITHUB_STEP_SUMMARY` and `ci-failure`):** `dependencies.yml` uses a Bash 3.2 `printf` summary step (`if: always()`) to publish the active updater, trigger event, outcome, and Dashboard search URL directly on the run summary tab, paired with `ci.failure_notice(["dependencies"], skip_if="github.event_name == 'issues'")`.

## Trade-Offs and Rejected Alternatives

| Choice | Chosen Pattern | Alternative Rejected | Trade-Off Accepted |
| :--- | :--- | :--- | :--- |
| **Updater selection (`copier.yml`)** | `dependency_updater` (`renovate \| dependabot \| none`) | Single-bot lock-in everywhere | Adds conditional generation branches so simple repos skip GitHub App setup and 4h runner minutes while complex repos keep full `mise`/`copier`/`repo:gen` automation. |
| **Egress control & cache tier** | Open-source `bullfrog` (`enable-sudo: false`) + `cache-mode: read` on `dependencies.yml` | SaaS firewalls or `cache-mode: none` with runtime downloads | Zero third-party SaaS accounts and warm locked `$/setup` tools without giving bot runs write access to `main`'s cache keys. |
| **Tool provisioning (`global` vs. `install`)** | Checkout + `$/setup` (`mise.lock`) + `RENOVATE_BINARY_SOURCE: global` | Containerbase `RENOVATE_BINARY_SOURCE: install` (`installTools`) | Adds checkout + `mise` setup to scheduled runs in exchange for deterministic local/CI parity (`copier-template-extensions` guaranteed). |
| **Static native floors + bot sync** | 7-day native floors in `pnpm`, `pyproject.toml`, `.cargo/config.toml` + `minimumReleaseAgePackageManagerSync: true` | Bot-only sync or static floors alone | Protects manual local installs outside CI while letting Renovate override resolver age cleanly for urgent `< 7d` CVE PRs (using an upstream flag still labeled experimental). |
| **Timestamp fallback (`timestamp-optional`)** | Global `timestamp-optional` + explicit `pinDigest` / `copier` `null` rules | Blanket `timestamp-required` + custom per-host OCI rules | Prevents silent stalls on `ghcr.io`/`dhi.io`/`mcr.microsoft.com` and `git-tags` cleanly; relies on upstream registries keeping package publish timestamps intact. |
| **Action pinning strategy** | Inline 40-hex SHAs + opt-in `constraints.ghActionsLock` | Mandating `.github/workflows/actions.lock` upfront | Keeps offline `copier copy` self-contained while syncing `actions.lock` automatically once `mise run repo:lock-actions` is enabled. |

## Adopting or Extending This Architecture

### Adapting Outside `markurtz/hello-agentic`

Repositories using standard GitHub Actions outside Copier can adopt these core patterns incrementally:

1. **Match the updater to your manifest surface:** Start with `.github/dependabot.yml` (`cooldown: default-days: 7`) if you only track standard package managers and GitHub Actions; add self-hosted `renovatebot/github-action` (`cache-mode: read`, `bullfrog` `egress-policy: block`, short-lived GitHub App token) only when you need `mise`, `copier`, custom regex managers, or branch regeneration tasks.
2. **Pair bot delays with native resolver floors:** Configure `pnpm` `minimumReleaseAge`, `uv` `[tool.uv] exclude-newer`, and Cargo `[registry] global-min-publish-age` to match your bot's non-major cooldown so neither CI lockfile updates nor developer laptops install newly compromised transitive packages.
3. **Feed bot PRs through read-only checks and exempt tracking issues:** Run `actions/dependency-review-action@v5` with `contents: read` inside PR checks, add a `"deps"` exemption label to `actions/stale`, and gate bot-repair workflows on `!Assisted-by:` and `run_attempt == 1`.

### Extending Internally in `markurtz/hello-agentic`

Within repositories generated from `markurtz/hello-agentic`:

- **Switch update engines or adjust schedules:** Update `dependency_updater` in `.copier-answers.yml` (via `mise run hello-agentic:update`) or tune group/automerge/schedule settings inside `.config/mise/tasks/repo/gen`, then run `mise run gen` and `mise run check` (enforced by `test_dependency_automation` and `test_dependency_updater_variants` in `tests/integration/test_github_files.py`).
- **Enable DHI or lockfiles:** Add `DHI_USERNAME` / `DHI_TOKEN` (`environment: dhi` / `bots`) for Docker Hardened Images, run `mise run repo:lock-actions` to enable `.github/workflows/actions.lock` synchronization, or consult [The Cooldown Tracker (`cooldowns.dev`)](https://cooldowns.dev/) when adopting cooldown settings in new ecosystems.

## See Also

- [GitHub Actions and Supply-Chain Hardening](workflow-architecture-and-security.md) — Empty permissions, full-SHA pinning, `cache-mode` trust tiers, and open-source `bullfrog` egress allowlists
- [The Staged CI Pipeline and PR Gate](ci-pipeline-and-pr-checks.md) — How `pr.yml` (`dependency-review` + `ci-ok`), `pr-hygiene.yml`, and four-stage `ci.yml` verify every update PR
- [CI Agents with GitHub Agentic Workflows (gh-aw)](agent-workflows.md) — How `agent-bot-fix.md` assists failing `renovate/**` and `dependabot/**` PRs safely
- [Scheduled Hygiene, Nightly, Weekly and Security](scheduled-hygiene-and-security-workflows.md) — Daily `core:security`, CodeQL, Scorecard, and `maintenance.yml` stale exemptions
- [Settings as Code, Rulesets, Labels and Bots App](github-settings-and-bots-app.md) — `BOTS_APP_*` tokens, `automated_security_fixes` coordination, and ruleset enforcement
