---
title: "Licensing, REUSE 3.3, SPDX and NOTICE"
description: "Why open-source repositories separate per-file REUSE provenance, minimal Apache-2.0 NOTICE attributions, and artifact-level third-party license packaging."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Licensing, REUSE 3.3, SPDX and NOTICE

A root `LICENSE` file alone leaves three real-world compliance seams open: unannotated assets or borrowed policy documents carry ambiguous terms, dumping lockfile names into `NOTICE` forces illegal or unnecessary downstream obligations, and compiled packages or container images frequently ship without the license texts present in Git. Reliable open-source distribution treats licensing as machine-verifiable metadata across **three clear layers**:

- **Per-file provenance (`REUSE 3.3` + year-free headers):** Every source file carries an inline two-line SPDX header while headerless assets map cleanly through `REUSE.toml` under `closest` precedence, paired with canonical texts under `LICENSES/`.
- **Minimal attribution (`Apache-2.0 Section 4(d)`) vs. runtime notices:** `NOTICE` holds only legally required attributions for code bundled in the repository, never full dependency graphs; lockfile-derived `THIRD_PARTY_LICENSES.txt` files and SPDX SBOMs handle downstream transparency at release time.
- **Artifact packaging and continuous policy checks:** Python wheels, Rust crates, npm tarballs, OCI containers, and desktop installers each bundle `LICENSE` and `NOTICE` directly inside built artifacts, backed by workspace-wide allowlist checks in CI.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Contributors, maintainers, legal/security reviewers, and platform teams looking to understand, reuse externally, or extend `markurtz/hello-agentic`'s licensing architecture.
> - **Reference Surface:** `LICENSE`, `LICENSES/`, `REUSE.toml`, `NOTICE`, `.config/typos.toml`, `.config/deny.toml`, `.config/about.{toml,hbs}`, `.config/cst.yaml`, `Dockerfile`, `pyproject.toml`, `Cargo.toml`, `tauri.conf.json`, and `core:lint`, `python:security`, `node:security`, `rust:security`, `release:notices`, and `repo:gen` tasks.
> - **Standards and Guidance:** [FSFE REUSE Specification v3.3](https://reuse.software/spec-3.3/), [SPDX 3.0.1 and License List v3.29.0](https://spdx.org/licenses/), [Apache License 2.0 Section 4(d)](https://www.apache.org/licenses/LICENSE-2.0), [ASF Licensing How-To](https://infra.apache.org/licensing-howto.html), [OpenSSF OSPS Baseline v2026.08.28](https://baseline.openssf.org/versions/2026-08-28), [PEP 639](https://peps.python.org/pep-0639/), and [OCI Image Annotations](https://github.com/opencontainers/image-spec/blob/main/annotations.md).

## Why Root License Files Alone Break Down

Treating licensing as a static text file at the repository root fails in four recurring ways as repositories scale across languages and teams:

- **Transitive dependencies carry hidden incompatibilities:** An empirical study of PyPI releases found that **7.27%** exhibit open-source license incompatibilities, with **61.3%** entering through transitive rather than direct dependencies ([Xu et al., `arXiv:2308.05942`](https://arxiv.org/abs/2308.05942)).
- **Bloated `NOTICE` files poison downstream consumers:** Under [Apache-2.0 Section 4(d)](https://www.apache.org/licenses/LICENSE-2.0), every downstream derivative work must carry a readable copy of notices in `NOTICE`. As the [ASF Licensing How-To](https://infra.apache.org/licensing-howto.html) explains, unbundled dependencies and permissive-only libraries do not belong in `NOTICE`—only bundled code whose terms require attribution.
- **Mixed-license files silently clash with repo-wide defaults:** Community health files such as [Contributor Covenant 3.0](https://www.contributor-covenant.org/version/3/0/) use `CC-BY-SA-4.0` rather than `Apache-2.0`, while annual copyright-year bumps pollute diffs and misstate creation dates under the Berne Convention ([Linux Foundation copyright guidance](https://www.linuxfoundation.org/blog/blog/copyright-notices-in-open-source-software-projects); [Matija Šuklje on copyright statements](https://liferay.dev/blogs/-/blogs/how-and-why-to-properly-write-copyright-statements-in-your-code)).
- **Distribution artifacts drop source legal files:** Wheels built without PEP 639 metadata, Cargo manifests with `include` filters, minimal container runtime images, and desktop installers routinely omit `LICENSE` and `NOTICE`, triggering enforcement risk under real-world compliance precedents such as [*Software Freedom Conservancy v. Vizio*](https://sfconservancy.org/copyleft-compliance/vizio.html) and regulatory mandates like the [EU Cyber Resilience Act](https://openssf.org/) and [CISA 2026 Minimum SBOM Elements](https://www.cisa.gov/).

## Three-Layer Licensing Architecture

Rather than conflating source headers, legal notices, and dependency inventories into one mechanism, the design separates concerns across three verification boundaries:

```mermaid
flowchart LR
    l1["1 Per-File REUSE 3.3 and LICENSES"] --> lint["core:lint and boilerplate guard"]
    l2["2 Minimal Section 4d NOTICE"] --> artifacts["Wheels, crates, npm, OCI, Tauri"]
    locks["Locked dependency graphs"] --> policy["CI allowlists across Rust, Python, JS"]
    locks --> release["THIRD_PARTY_LICENSES and syft SPDX SBOMs"]
    artifacts --> release
```

### 1. Per-File Provenance (`REUSE 3.3`) and Year-Free Copyright

Every commentable file carries a compact two-line tag citing an SPDX License List identifier and collective project attribution, while binary assets, lockfiles, and marker files map cleanly through `REUSE.toml` (`version = 1`, replacing deprecated `.reuse/dep5`):

<!-- REUSE-IgnoreStart -->
```toml
# 1. Every canonical license text lives under LICENSES/<SPDX-ID>.txt (matched by OSPS-LE-03.01)
# 2. Inline file headers stay two lines and year-free:
#    SPDX-License-Identifier: Apache-2.0
#    SPDX-FileCopyrightText: Copyright contributors to the Example project

version = 1
SPDX-PackageName = "Example"

[[annotations]]
path = ["**/NOTICE", "**/*.lock", "**/icons/**", ".github/PULL_REQUEST_TEMPLATE.md"]
# 3. "closest" preserves file-specific tags (such as CC-BY-SA-4.0 CODE_OF_CONDUCT.md) instead of merging fallbacks
precedence = "closest"
SPDX-FileCopyrightText = "Copyright contributors to the Example project"
SPDX-License-Identifier = "Apache-2.0"
```
<!-- REUSE-IgnoreEnd -->

1. **Zero year churn in source headers:** Collective, year-free attribution avoids artificial year-bump commits across hundreds of files ([REUSE FAQ](https://reuse.software/faq/)). Repositories initialized from `markurtz/hello-agentic` record an initial `year` once in rendered `NOTICE` without touching source headers afterward.
2. **`precedence = "closest"` protects mixed licenses:** Because `closest` applies `REUSE.toml` rules only when no explicit header exists, borrowed files like `CC-BY-SA-4.0` `.github/CODE_OF_CONDUCT.md` retain their own license even inside covered directory globs.
3. **Cross-platform tool execution:** Pinning `reuse` with `charset-normalizer` avoids native `libmagic` setup friction on macOS while keeping local `mise run core:lint` checks identical to CI.

### 2. Minimal `NOTICE` vs. Runtime Notices and SBOMs

Separating legal notices from dependency reporting resolves the tension between Apache-2.0 compliance and transparent supply-chain visibility ([End-to-End Supply-Chain Defense and SLSA](supply-chain-defense-in-depth.md)):

| Artifact | Purpose | Updated When | Shipped Where |
| :--- | :--- | :--- | :--- |
| **`LICENSE`** & **`LICENSES/*.txt`** | Canonical full license texts (`OSPS-LE-03.01`) | License model changes | Git root, wheels, crates, tarballs, OCI images |
| **`NOTICE`** | Short project attribution and bundled §4(d) credits | Bundled third-party code changes | Git root, copied to crates/packages/apps, wheels, tarballs, OCI images |
| **`THIRD_PARTY_LICENSES.txt`** | Full versions, URLs, and license texts of runtime dependencies | Every tagged release (`release:notices`) | Attached as a GitHub release asset |
| **SPDX 3.0.1 & 2.3 SBOMs** | Machine-readable component + license manifests (`syft`) | Every tagged release (`release:build` + `actions/attest`) | Attached to Immutable Releases & attested via Sigstore |

In polyglot repositories, `NOTICE` stays purely human-maintained while automation handles propagation: `repo:gen` mirrors root `LICENSE` and `NOTICE` into workspace crates, Python packages, and service apps (`crates/*/`, `packages/*/`, `apps/*/`) so subpackages never carry stale copies, while `release:notices` inspects `uv` workspaces (`--all-packages` via `pip-licenses`), Rust/desktop Cargo workspaces (`cargo-about`), and pnpm production graphs (`pnpm licenses list --prod --recursive`) into `THIRD_PARTY_LICENSES.txt`.

### 3. Polyglot Artifact Packaging and Dependency Allowlists

Compliance holds only when built distributions and continuous checks verify the same boundary across every stack:

- **Python wheels (`PEP 639`):** Root, PyO3 extension (`crates/python-ext`), and workspace service (`apps/api`) manifests declare string `license = "Apache-2.0"` and `license-files = ["LICENSE", "NOTICE"]`, packing texts into `.dist-info/licenses/` across [Hatchling](https://packaging.python.org/) and [Maturin](https://maturin.rs/) without deprecated `License ::` classifiers.
- **Rust crates and npm packages:** Published crates ([Cargo Manifest Reference](https://doc.rust-lang.org/cargo/reference/manifest.html#the-license-and-license-file-fields)) and npm WebAssembly packages assert `README.md`, `LICENSE`, and `NOTICE` presence directly inside `rust:build` and `wasm:build` archive checks (`cargo package --list` and `tar -tzf`).
- **Containers (`OCI`) and desktop installers (`Tauri v2`):** Runtime images set `org.opencontainers.image.licenses="Apache-2.0"`, copy `LICENSE` and `NOTICE` under `/usr/share/doc/`, and verify presence unconditionally in `.config/cst.yaml`; Tauri desktop bundles configure `bundle.licenseFile` per [Tauri v2 documentation](https://v2.tauri.app/).
- **Multi-ecosystem license allowlists:** Rust enforces one shared 11-license allowlist via `includes/rust.jinja` (`rust_accepted_licenses`, rendered identically into `.config/deny.toml` and `.config/about.toml`, tested by `test_deny_and_about_allowlists_match`, and run inside `rust-quality` while preserving active `Unicode-DFS-2016` alongside `Unicode-3.0`), while Python (`python:security`) and Node (`node:security`) run fast non-blocking runtime warnings inside their existing quality jobs (`python-quality` and `node-quality`).

## Design Trade-Offs and Scope Boundaries

| Design Dimension | Adopted Model | Alternative Considered | Rationale and Trade-Off |
| :--- | :--- | :--- | :--- |
| **Repository license** | Single `Apache-2.0` everywhere | Dual `MIT OR Apache-2.0` on Rust crates | Uniform patent grant and single `LICENSE` semantics across Python, Rust, JS, OCI, and docs; trades away MIT election for GPLv2-only Rust consumers. |
| **File header style** | Two-line SPDX + `REUSE-IgnoreStart` guard | 13-line boilerplate or `REUSE.toml` alone | Preserves machine-readable provenance if files move while `core:lint` rejects verbose boilerplate; adds two comment lines per source file. |
| **Py/JS allowlist mode** | Non-blocking runtime warnings in `quality` jobs | Hard PR failure across PyPI/npm metadata | Flags copyleft or unknown transitive runtime packages early without breaking builds on legacy PyPI classifier strings. |
| **Notice generation** | Lockfile tools (`pip-licenses`, `cargo-about`, `pnpm`) + `syft` | Full source-text forensic scanners (`ScanCode` / `ORT`) | Runs in seconds inside `mise` release builds with zero heavy infrastructure; relies on accurate upstream package metadata. |
| **README compliance badge** | Self-contained Apache badge + `REUSE.toml` + `reuse lint` CI | External `api.reuse.software` live badge | Avoids third-party SaaS registration and broken pills on newly minted repos while enforcing stricter `reuse lint --lines` locally and on every PR. |

> [!WARNING]
> **What License Tooling Cannot Replace**
>
> Automated headers and lockfile checks trust declared package metadata and repository history; they cannot spot unattributed copy-pasted code snippets lacking headers or verify bespoke commercial exceptions. Keep legal files (`LICENSE`, `NOTICE`, `REUSE.toml`, `LICENSES/**`, `.config/deny.toml`) protected behind maintainer `CODEOWNERS` reviews alongside [DCO human sign-off](../agents/ai-policy-and-dco.md) and [OSPS Baseline mapping](security-and-osps-baseline.md).

## Adopting Externally and Extending Internally

### Adopting Outside `markurtz/hello-agentic`

1. **Establish `REUSE 3.3` locally first:** Place canonical license texts in `LICENSES/`, add two-line year-free SPDX headers to source files, add a root `REUSE.toml` with `precedence = "closest"` for headerless files, and enforce `reuse lint` in CI alongside [`typos` and core formatting](mise-and-standard-verbs.md).
2. **Audit `NOTICE` and artifact manifests:** Strip any unbundled dependency lists out of `NOTICE`, add PEP 639 `license-files`, Cargo `include` entries, `/usr/share/doc/` container copies, and desktop `licenseFile` paths, then verify built archives unpack cleanly.
3. **Separate release reporting from contributor `NOTICE`:** Generate `THIRD_PARTY_LICENSES.txt` and SPDX SBOMs inside tagged release workflows rather than committing dependency lists to Git history.

### Extending Internally in `markurtz/hello-agentic`

- **Adding a borrowed third-party file or font:** Drop its canonical SPDX text into `template/LICENSES/` (and root `LICENSES/`), add an explicit `SPDX-License-Identifier` header or `REUSE.toml` path rule (`closest` precedence keeps its terms isolated), and document any mandatory attribution inside `NOTICE`.
- **Expanding allowed third-party dependency licenses:** Update `rust_accepted_licenses` once in `includes/rust.jinja` (propagating identically to `.config/deny.toml` and `.config/about.toml`, enforced by `test_deny_and_about_allowlists_match`), sync the `python:security` / `node:security` allowlists in `blocks/{python,node}/mise.toml.jinja`, and propagate via `mise run self && mise run snapshots`.
- **Adding new workspace subpackages:** Keep subpackage manifests using `Apache-2.0` + `license-files`, ensure `repo:gen`'s `license_copies()` covers their folder pattern, and add packaged-archive assertions to the block's `:build` task.

## See Also

- [Concepts Hub](../index.md) · [Architecture Overview](../../project/architecture.md) · [The Four-Tier File Ownership Model](../architecture/generated-and-owned-files.md)
- [End-to-End Supply-Chain Defense and SLSA](supply-chain-defense-in-depth.md) · [Security Policy, Security Insights, and OSPS Baseline](security-and-osps-baseline.md)
- [Designing `AI_POLICY.md`, Attribution, DCO, and Anti-Slop](../agents/ai-policy-and-dco.md) · [Release Engineering and Trusted Publishing](../workflows/release-workflows.md) · [OSPS Baseline Control Table](../../project/security-baseline.md)
