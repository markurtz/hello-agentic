<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T23` — Licensing, REUSE 3.3, SPDX & `NOTICE`

- **Task ID:** `T23` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/tooling/licensing-reuse-and-notices.md`
- **Priority / Scope:** `P2` · `R+O`
- **Mode / Status:** `Done` *(Stages A–D Complete; Protected Patch Applied & Propagated `2026-11-29`)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** `Mark Kurtz` *(`DECISIONS: T23` + Round 2 Approved `2026-11-29`)*

## Section 1 — One-Pager Executive Summary Overview

### Bottom Line

Open-source licensing breaks along three boundaries: per-file provenance, Apache-2.0 `NOTICE` propagation, and shipped artifact packaging with runtime notices. Turn 1 locked single `Apache-2.0` (`D1.1: A`), minimal §4(d) `NOTICE` (`D1.2: A`, `D1.3: A`), `REUSE.toml closest` plus `defaults/` verification (`D2.1: A`, `D2.2: A`), complete polyglot packaging and `release:notices` (`D3.1`–`D3.5: A`), non-blocking Python/JS license warnings (`D4.1: B`), and `.config/deny.toml` / `.config/about.toml` parity tests (`D4.2: A`, `SETTLED_OVERRIDES: none`).

Live `2026-11-29` re-verification against finished `T01`–`T21`, in-progress `T22`, and the simplified zero-SaaS CI refactor (`bullfrog v0.11.1`, 4-stage `ci.yml`, daily `security.yml` + `mise_audit_check`) surfaces **six Round 2 confirmation points (`C1`–`C6`)** before Stage C edits or Stage D authoring begin: (1–2) keeping `python:security` & `node:security` inside existing `ci.yml` quality jobs vs. separate jobs or local/daily `mise run security`, and filtering `.venv` to runtime deps via `uv export --no-dev`; (3) coordinating `D1.2: A` so it cleanly supersedes `T22` `C4` (`_metadata.py.jinja:533-546`) and updates `T21`'s now-`ALWAYS_MANAGED` `docs/project/security-baseline.md.jinja:79`; (4) confirming whether to drop the external `api.reuse.software` README badge under the minimal-external-SaaS policy; (5) extending `repo/gen.jinja` `license_copies()` to `apps/api/` and staging `guard.py`-blocked edits in `.renders/t23-protected-patches.patch`; and (6) locking the newcomer-first, general-approach outline for Stage D.

### Research-to-Ideal Synthesis (What Good Looks Like)

- **REUSE 3.3 `LICENSES/` + `precedence = "closest"`:** Store canonical texts under `LICENSES/<SPDX-ID>.txt`, embed two-line SPDX headers in commentable files, and set `precedence = "closest"` in `REUSE.toml` so header-bearing files (`CC-BY-SA-4.0` `.github/CODE_OF_CONDUCT.md`) retain their own license ([REUSE Spec v3.3](https://reuse.software/spec-3.3/), [OSPS-LE-03.01](https://baseline.openssf.org/versions/2026-08-28)). `Fact · H`
- **Zero-churn copyright attribution:** Pair collective, year-free file headers (`Copyright contributors to the <project> project`) with a frozen first-publication year in rendered `NOTICE` so routine edits never bump years ([Linux Foundation](https://www.linuxfoundation.org/blog/blog/copyright-notices-in-open-source-software-projects), [REUSE FAQ](https://reuse.software/faq/), [Matija Šuklje](https://liferay.dev/blogs/-/blogs/how-and-why-to-properly-write-copyright-statements-in-your-code)). `Fact · H`
- **Minimal Apache-2.0 `NOTICE`:** Keep `NOTICE` strictly to bundled, legally required attributions—never unbundled or permissive-only lockfile lists that force downstream §4(d) propagation ([Apache-2.0 §4(d)](https://www.apache.org/licenses/LICENSE-2.0), [ASF Licensing How-To](https://infra.apache.org/licensing-howto.html)). `Fact · H`
- **Universal artifact-level legal packaging:** Ship `LICENSE` and `NOTICE` inside Python wheels ([PEP 639](https://peps.python.org/pep-0639/), [Maturin](https://maturin.rs/)), Rust crates and npm tarballs ([Cargo Manifest Reference](https://doc.rust-lang.org/cargo/reference/manifest.html#the-license-and-license-file-fields)), OCI containers (`/usr/share/doc/<slug>/` + [OCI Image Spec](https://github.com/opencontainers/image-spec/blob/main/annotations.md)), and Tauri installers (`bundle.licenseFile` per [Tauri v2](https://v2.tauri.app/)). `Fact · H`
- **Complete runtime `THIRD_PARTY_LICENSES.txt` + SPDX SBOMs:** Generate `THIRD_PARTY_LICENSES.txt` across workspace Python (`uv export --all-packages` + `pip-licenses`), Rust + desktop (`cargo-about`), and JS/TS (`pnpm licenses list --prod --recursive`), paired with `syft` SPDX 3.0 / 2.3 SBOMs ([OSPS-LE-03.02](https://baseline.openssf.org/versions/2026-08-28), [CISA 2026 SBOM Elements](https://www.cisa.gov/)). `Fact · H`
- **Protected, synchronized policy checks:** Keep legal files in `[protected] paths`, parity-test `.config/deny.toml` and `.config/about.toml` ([SPDX License List v3.29.0](https://spdx.org/licenses/)), and explicitly resolve or document transitive Python/JS dependency risk (`7.27%` PyPI incompatibility rate, `61.3%` transitive per [Xu et al., `arXiv:2308.05942`](https://arxiv.org/abs/2308.05942)). `Fact · H`

### Directory & File Structure: Current (Live `2026-11-29`) vs. Target (Turn 1 + `C1`–`C6`)

Conditional block paths (`python`, `rust`, `cli`, `python-ext`, `wasm`, `node`, `web`, `oci`, `api`, `desktop`, `docs`) apply only when those blocks are enabled.

```text
Current Repo Setup (Live 2026-11-29 after T01-T21)
├── LICENSE                                         [keep - D1.1:A] Apache-2.0 text
├── LICENSES/
│   ├── Apache-2.0.txt                              [keep] identical to LICENSE
│   └── CC-BY-SA-4.0.txt                            [keep] covers .github/CODE_OF_CONDUCT.md
├── NOTICE                                          [change - G1,G8,D1.2:A,D1.3:A] Apache summary + 66 deps
├── REUSE.toml                                      [change - G6,D2.1:A] precedence = "aggregate"
├── CITATION.cff                                    [keep] license: Apache-2.0
├── .github/
│   ├── CODE_OF_CONDUCT.md                          [keep] CC-BY-SA-4.0 header (moved from root)
│   └── workflows/
│       ├── ci.yml & security.yml                   [keep - T09/T15/T21] 4-stage CI, bullfrog, daily scans
│       └── release.yml                             [keep - T13] release:build -> release:notices -> syft
├── .config/
│   ├── agents.toml                                 [keep] [protected] paths (+ **/.config/mise/** guard)
│   ├── about.toml / about.hbs                      [change - G10,D4.2:A] duplicated Rust allowlist (rust)
│   ├── deny.toml                                   [change - G10,D4.2:A] moved to .config/ (rust)
│   ├── cst.yaml                                    [change - G4,D3.3:A] skips NOTICE check when python on (oci)
│   ├── typos.toml                                  [change - G1,D1.2:A] excludes **/NOTICE for lockfile names
│   ├── lychee.toml                                 [confirm - C4] excludes api.reuse.software
│   └── mise/
│       ├── conf.d/*.toml                           [keep] reuse 6.3.0, pip-licenses 5.5.5, cargo-about 0.9.3, deny 0.22.0, syft 1.57.2
│       └── tasks/
│           ├── core/lint                           [keep] reuse lint --lines + boilerplate guard
│           ├── core/security                       [keep - T21] gitleaks, mise audit, osv, trivy, zizmor
│           ├── repo/gen, _metadata, _readme        [chg - D1.2,C3,C4,C5] NOTICE deps, api.reuse badge, license_copies
│           └── release/notices                     [change - G2,D3.1:A] --package only; omits apps/api & JS
├── blocks/
│   ├── python/{block.toml,mise.toml,ci/}           [chg - D4.1:B,C1,C2] no python:security task yet
│   ├── node/{block.toml,mise.toml,ci/}             [chg - D4.1:B,C1,C2] no node:security task yet
│   ├── rust/mise.toml.jinja                        [change - G7,D3.5:A] rust:build checks README.md only
│   └── wasm/mise.toml.jinja                        [change - G7,D3.5:A] wasm:build checks README.md only
├── template/
│   ├── NOTICE.jinja                                [keep] minimal 2-line attribution
│   ├── REUSE.toml.jinja                            [change - G6,D2.1:A] precedence = "aggregate"
│   ├── pyproject.toml.jinja                        [keep] PEP 639 license + license-files (python)
│   ├── Dockerfile.jinja                            [change - G4,D3.3:A] copies LICENSE/NOTICE only if !python (oci)
│   ├── crates/python-ext/pyproject.toml.jinja      [change - G3,D3.2:A] omits license-files (python-ext)
│   ├── apps/api/pyproject.toml.jinja               [change - G3,D3.2:A,C5] omits license-files (api)
│   ├── apps/api/Dockerfile.jinja                   [change - G4,D3.3:A] omits /usr/share/doc/<slug>/ (api)
│   └── apps/desktop/src-tauri/tauri.conf.json.jinja [change - G5,D3.4:A] no licenseFile (desktop)
├── src/template_tools/selfhost.py                  [change - G6,D2.1:A] REUSE overlay uses aggregate
├── docs/project/security-baseline.md{.jinja,}      [change - T21/C3] ALWAYS_MANAGED; L79 cites NOTICE deps
└── tests/integration/
    ├── test_root_files.py                          [change - G1,G12] tests NOTICE lockfiles; no defaults reuse lint
    └── test_render_structure.py                    [change - G10,D4.2:A] no deny.toml/about.toml parity test
```

```text
Ideal Target Setup (Turn 1 Locked + C1-C6)
├── LICENSE                                         [keep - D1.1:A] Apache-2.0 text
├── LICENSES/
│   ├── Apache-2.0.txt                              [keep] identical to LICENSE
│   └── CC-BY-SA-4.0.txt                            [keep] covers .github/CODE_OF_CONDUCT.md
├── NOTICE                                          [change - D1.2:A,D1.3:A] minimal §4(d) + 2-line disclaimer
├── REUSE.toml                                      [change - D2.1:A] precedence = "closest"
├── CITATION.cff                                    [keep] license: Apache-2.0
├── .github/
│   ├── CODE_OF_CONDUCT.md                          [keep] CC-BY-SA-4.0 header preserved
│   └── workflows/
│       ├── ci.yml & security.yml                   [keep - C1] clean 4-stage CI, bullfrog, zero SaaS
│       └── release.yml                             [keep] release:build -> complete notices -> syft SBOMs
├── .config/
│   ├── agents.toml                                 [keep] [protected] paths lock legal files
│   ├── about.toml / about.hbs                      [change - D4.2:A] parity-tested + Unicode comment (rust)
│   ├── deny.toml                                   [change - D4.2:A] parity-tested with about.toml (rust)
│   ├── cst.yaml                                    [change - D3.3:A] unconditional NOTICE check (oci)
│   ├── typos.toml                                  [change - D1.2:A] remove stale NOTICE lockfile comment
│   ├── lychee.toml                                 [confirm - C4] drop api.reuse exclude if badge dropped
│   └── mise/
│       ├── conf.d/*.toml                           [keep] current pinned REUSE, SBOM, and notice tools
│       └── tasks/
│           ├── core/lint                           [keep] reuse lint --lines + boilerplate guard
│           ├── core/security                       [keep] offline-clean + daily full-history scans
│           ├── repo/gen, _metadata, _readme        [chg - D1.2,C3,C4,C5] drop NOTICE rewrite; license_copies(+api)
│           └── release/notices                     [change - D3.1:A] --all-packages + pnpm licenses list
├── blocks/
│   ├── python/{block.toml,mise.toml,ci/}           [chg - D4.1:B,C1,C2] python:security warning (clean CI)
│   ├── node/{block.toml,mise.toml,ci/}             [chg - D4.1:B,C1,C2] node:security warning (clean CI)
│   ├── rust/mise.toml.jinja                        [change - D3.5:A] asserts README.md, LICENSE, NOTICE
│   └── wasm/mise.toml.jinja                        [change - D3.5:A] asserts README.md, LICENSE, NOTICE
├── template/
│   ├── NOTICE.jinja                                [keep] minimal §4(d) attribution preserved
│   ├── REUSE.toml.jinja                            [change - D2.1:A] precedence = "closest"
│   ├── pyproject.toml.jinja                        [keep] PEP 639 license + license-files (python)
│   ├── Dockerfile.jinja                            [change - D3.3:A] copies LICENSE/NOTICE in all variants
│   ├── crates/python-ext/pyproject.toml.jinja      [change - D3.2:A] license-files = ["LICENSE", "NOTICE"]
│   ├── apps/api/pyproject.toml.jinja               [change - D3.2:A,C5] license-files + gen copies (or C5:B)
│   ├── apps/api/Dockerfile.jinja                   [change - D3.3:A] copies LICENSE/NOTICE to /usr/share/doc/
│   └── apps/desktop/src-tauri/tauri.conf.json.jinja [change - D3.4:A] adds bundle.licenseFile
├── src/template_tools/selfhost.py                  [change - D2.1:A] REUSE overlay uses closest
├── docs/
│   ├── project/security-baseline.md{.jinja,}       [change - C3] sync L79 OSPS-QA-02.01 (ALWAYS_MANAGED)
│   └── concepts/tooling/licensing-reuse*.md        [add - C6] newcomer-first general overview + rationale
└── tests/integration/ & renders/
    ├── test_root_files.py                          [change - D1.2,D2.2] drops lockfile NOTICE; lints defaults
    ├── test_render_structure.py                    [change - D4.2] enforces deny.toml == about.toml
    └── test_render_verbs.py                        [change - D3.1,D4.1] asserts notices + Py/JS warnings
```

### Architecture & Execution Flows: Current vs. Ideal

#### Flow 1 and Flow 2 — Per-File REUSE Compliance and `NOTICE` Ownership

Current (As-Is): `REUSE.toml` uses `aggregate` (`G6`), merging `Apache-2.0` onto `CC-BY-SA-4.0` snapshot copies, while `repo:gen` writes lockfile packages into `NOTICE` (`G1`) and copies that bloated `NOTICE` into `crates/*/` and `packages/*/`.

```mermaid
flowchart LR
    Headers["2-line SPDX headers"] --> ReuseLint["core:lint reuse lint"]
    ReuseToml["REUSE.toml aggregate G6"] --> ReuseLint
    ReuseToml --> SnapshotTag["Merges Apache-2.0 onto CC-BY-SA-4.0 snapshots"]
    Locks["uv.lock Cargo.lock pnpm-lock.yaml"] --> RepoGen["repo:gen _metadata.py G1"]
    RepoGen --> Notice["Bloated NOTICE with 66+ deps"]
    Notice --> CrateCopy["license_copies to crates and packages"]
```

Ideal (Target): `REUSE.toml` uses `closest` (`G6`), `defaults` is verified with `reuse lint` (`G12`), and `NOTICE` remains minimal §4(d) attribution (`G1`, `G8`) while lockfiles feed only `release:notices` and `syft` SBOMs.

```mermaid
flowchart LR
    Headers["2-line SPDX headers"] --> ReuseLint["core:lint reuse lint"]
    ReuseToml["REUSE.toml closest G6"] --> ReuseLint
    Defaults["template-tools defaults"] --> DefaultsLint["TestGithubDefaults reuse lint G12"]
    Notice["Minimal NOTICE G1 G8"] --> CrateCopy["repo:gen license_copies to crates and packages"]
    Locks["uv.lock Cargo.lock pnpm-lock.yaml"] --> Notices["release:notices THIRD_PARTY_LICENSES.txt"]
    Locks --> Syft["syft SPDX 3.0 and 2.3 SBOMs"]
```

#### Flow 3 — Polyglot Packaging, `release:notices`, and Release Verification

Current (As-Is): Subpackages (`python-ext`, `api`), Python/API `Dockerfile`s, and Tauri installers omit license files (`G3`, `G4`, `G5`), `rust:build`/`wasm:build` check only `README.md` (`G7`), and `release:notices` misses `apps/api` and JS/TS (`G2`).

```mermaid
flowchart LR
    PyExt["python-ext and api no license-files G3"] --> Build["release:build"]
    Images["Python and API Dockerfiles no doc copies G4"] --> Build
    Tauri["Tauri bundle no licenseFile G5"] --> Build
    RustWasm["rust:build and wasm:build check README only G7"] --> Build
    Build --> PartialNotices["release:notices misses apps/api and JS G2"]
    PartialNotices --> Syft["syft SPDX SBOMs and GitHub Release"]
```

Ideal (Target): Every wheel, crate, tarball, OCI image, and desktop installer bundles `LICENSE` and `NOTICE` with build-time checks (`G3`, `G4`, `G5`, `G7`), while `release:notices` covers Python workspaces, Rust + desktop, and JS (`G2`) alongside `.config/deny.toml` / `.config/about.toml` parity (`G10`).

```mermaid
flowchart LR
    PyPkgs["Python and python-ext PEP 639 license-files G3"] --> BuildVerify["python:build rust:build wasm:build G7"]
    Images["All Dockerfiles copy LICENSE and NOTICE G4"] --> Cst["cst.yaml unconditional check G4"]
    Tauri["Tauri bundle.licenseFile G5"] --> BuildVerify
    Deny["deny.toml and about.toml parity test G10"] --> Notices["release:notices Python workspace Rust and JS G2"]
    BuildVerify --> Notices
    Cst --> Notices
    Notices --> Syft["syft SPDX SBOMs and GitHub Release"]
```

### Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flows Supported / Feeds Into | Current -> Ideal | Gap / Decision |
| :--- | :--- | :--- | :--- | :--- |
| `LICENSE`, `LICENSES/{Apache-2.0,CC-BY-SA-4.0}.txt` | `Template-managed` (`template/`) | Flow 1 (`reuse lint`, `OSPS-LE-03.01`), Flow 3 | Keep identical text; stays in `[protected] paths` | `D1.1: A` |
| `REUSE.toml` | `Template-managed` (`template/REUSE.toml.jinja` + `selfhost.py`) | Flow 1 (`reuse lint --lines` in `core:lint`) | Switch `precedence` from `aggregate` to `closest` | `G6` / `D2.1: A` |
| `NOTICE` (rendered repos) | `Seed-once` (`template/NOTICE.jinja`) + `Derived` copies | Flow 2 (`repo:gen license_copies`), Flow 3 | Stop lockfile rewrites; keep minimal §4(d) text | `G1` / `D1.2: A` |
| `NOTICE` (generator root) | `Project-owned` (`PROJECT_OWNED` in `selfhost.py:101`) | Flow 2 (generator attribution) | Trim Apache summary & 66-dep lockfile list | `G1,G8` / `D1.3: A` |
| `.github/CODE_OF_CONDUCT.md` | `Template-managed` (`template/.github/`) | Flow 1 (`CC-BY-SA-4.0` SPDX header) | Keep verbatim CC-BY-SA-4.0 header | — |
| `includes/managed.jinja` | `Generator-only` (`includes/`) | Flow 1 (year-free SPDX + managed headers) | Keep as-is | — |
| `.config/mise/tasks/core/lint` | `Template-managed` (`template/.config/mise/tasks/core/`) | Flow 1 (`reuse lint --lines` + boilerplate guard) | Keep as-is | — |
| `.config/mise/tasks/core/security` | `Template-managed` (`template/.config/mise/tasks/core/`) | Flow 3 (`gitleaks`, `mise audit`, `osv-scanner`, `trivy`, `zizmor`) | Keep offline-clean & daily (`T21`); Py/JS go in block tasks | `D4.1: B` / `C1` |
| `blocks/{python,node}/{block.toml,mise.toml,ci/}` | `Block-fragment` (`blocks/{python,node}/`) | Flow 3 (`python:security`, `node:security`, quality steps) | Add non-blocking Py/JS license warnings per `C1` & `C2` | `D4.1: B` / `C1,C2` |
| `.config/mise/tasks/repo/{gen,_metadata.py,_readme.py}` | `Template-managed` (`[PROTECTED]` `guard.py`) | Flow 2 (`license_copies`, Security Insights, CodeMeta, README) | Drop `notice()`/`lock_components()` (supersedes `T22` `C4`); confirm `api.reuse` badge (`C4`) & `apps/api` copies (`C5`) | `D1.2: A` / `C3–C5` |
| `.config/mise/tasks/release/notices` | `Template-managed` (`template/.config/mise/tasks/release/`) | Flow 3 (`dist/THIRD_PARTY_LICENSES.txt`) | Add `--all-packages` & `pnpm licenses list` | `G2` / `D3.1: A` |
| `.github/workflows/{ci,security,release}.yml` | `Template-managed` (4-stage CI, `bullfrog v0.11.1`, zero-SaaS) | Flows 1–3 (`quality`, daily scans, `release:notices`, `syft`) | Keep clean 4-stage CI & zero-SaaS structure; place `D4.1: B` per `C1` | `C1` |
| `.config/mise/conf.d/*.toml` | `Seed-once` (`_skip_if_exists`; `blocks/*/tools.toml.jinja`) | Flows 1 & 3 (pins `reuse`, `pip-licenses`, `cargo-about`, `cargo-deny`, `syft`) | Keep current pins (all latest verified) | — |
| `pyproject.toml` (root), `crates/python-ext/`, `apps/api/` | `Template-managed` / `Project-owned` | Flow 3 (`python:build`, `maturin` PEP 639 wheels) | Add `license-files = ["LICENSE", "NOTICE"]`; confirm `apps/api` copies | `D3.2: A` / `C5` |
| `Cargo.toml`, `crates/{cli,wasm}/Cargo.toml`, `crates/wasm/package.json` | `Template-managed` (`includes/rust.jinja`, `crates/*/`) | Flow 3 (`rust:build`, `wasm:build`, publish) | Assert `LICENSE` + `NOTICE` in builds | `G7` / `D3.5: A` |
| `blocks/rust/mise.toml.jinja` & `blocks/wasm/mise.toml.jinja` | `Block-fragment` (`blocks/{rust,wasm}/`) | Flow 3 (`cargo package --list`, `tar -tzf`) | Assert `LICENSE` & `NOTICE` with `README.md` | `G7` / `D3.5: A` |
| `Dockerfile`, `apps/api/Dockerfile`, `.config/cst.yaml` | `Template-managed` (`oci` / `api` variants) | Flow 3 (OCI annotations & `oci:test-e2e`) | Copy `LICENSE` + `NOTICE`; unguard `cst.yaml` | `G4` / `D3.3: A` |
| `apps/desktop/src-tauri/tauri.conf.json` | `Template-managed` (`desktop` variant) | Flow 3 (Tauri v2 `desktop:build` installers) | Set `bundle.licenseFile = "../../../LICENSE"` | `G5` / `D3.4: A` |
| `.config/deny.toml` & `.config/about.{toml,hbs}` | `Template-managed` (`rust` variant) | Flow 3 (`rust:security`, `desktop:security`, `release:notices`) | Add `Unicode-DFS-2016` note + parity test | `G10` / `D4.2: A` |
| `.config/{agents,typos,lychee}.toml` | `Template-managed` (`template/.config/`) | Flow 1 (`[protected]`, `typos`, `lychee`) | Drop stale `NOTICE` comment; drop `api.reuse` exclude if `C4: A` | `D1.2: A` / `C4` |
| `docs/project/security-baseline.md` & `defaults/` | `ALWAYS_MANAGED` (`T21`) & `Generator-only` | Flows 1 & 2 (`OSPS-LE-*`, `OSPS-QA-02.01`, org defaults) | Sync `OSPS-QA-02.01`; `reuse lint` on `defaults/` | `C3` / `D2.2: A` |
| `docs/concepts/tooling/licensing-reuse-and-notices.md` | Stage D Concept Doc (`docs/`) | Newcomer onboarding & internal adoption | General 3-layer approach & rationale, zero gap churn | `C6` |
| `tests/integration/` & `tests/renders/` | `Generator-only` (`tests/`) | Flows 1–3 (`mise run test-int`, `test-renders`) | Update `NOTICE`, parity, `defaults`, `notices`, & Py/JS warning tests | `D1.2–D4.2` |

### Transfer & Adoption Path for `markurtz/template`

- **Turn 1 Locked Foundation (`D1.1`–`D4.2`):** Keep single `Apache-2.0` (`D1.1: A`), remove lockfile lists from `NOTICE` and trim root `NOTICE` (`D1.2: A`, `D1.3: A`), switch `REUSE.toml` to `closest` + verify `defaults/` (`D2.1: A`, `D2.2: A`), expand `release:notices` & PEP 639 / OCI / Tauri / Rust-WASM packaging (`D3.1`–`D3.5: A`), add non-blocking Python/JS license warnings (`D4.1: B`), and add `.config/deny.toml` vs. `.config/about.toml` parity tests (`D4.2: A`). Propagate via `mise run self && mise run gen && mise run format && mise run snapshots`.
- **Protected-path staging (`.agents/hooks/guard.py`):** Matching `T21` and `T22`, agent writes to `**/.config/mise/**`, `.config/deny.toml`, `NOTICE`, and `REUSE.toml` are blocked by `guard.py`; Stage C writes non-guarded edits directly and stages protected hunks in `.renders/t23-protected-patches.patch` for one-command `git apply` (`C5`).
- **Backwards compatibility & migration impact:** No Copier `_migrations` script or `_skip_if_exists` tool pin changes are required. Existing downstream repos keep their repo-owned `NOTICE` across `copier update`, so document a one-step `CHANGELOG.md` `Migrations` instruction telling maintainers to delete the legacy `Third-party components` section from `NOTICE` and re-run `mise run repo:gen`.
- **Cross-task alignment (`T01`–`T22`):** `T01`–`T21` are complete (`T21` moved `docs/project/security-baseline.md` into `ALWAYS_MANAGED` in `src/template_tools/selfhost.py`); `C3` updates its `OSPS-QA-02.01` row and cleanly supersedes `T22` `C4`'s multi-doc `pnpm-lock.yaml` parser fix in `_metadata.py.jinja:533-546` by deleting `notice()` & `lock_components()` altogether. Block tasks `T30`, `T35`, `T36`, `T38`, `T39`, `T40`, `T42`, and `T45` own the language manifests/Dockerfiles touched by `D3.2`–`D3.5` and `D4.2`.
- **Zero-SaaS CI/CD & Stage D framing (`C1`, `C4`, `C6`):** Preserve the simplified 4-stage `ci.yml` (`bullfrog v0.11.1`) and daily `security.yml` architecture (`C1: A` avoids extra CI jobs; `C4: A` removes the external `api.reuse.software` README badge), and frame Stage D around the universal 3-layer licensing architecture and rationale for newcomers (`C6: A`).

---

## Section 2 — Decision Space (`12/12` Turn 1 Locked · `0/6` Round 2 Confirmed)

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write `docs/concepts/tooling/licensing-reuse-and-notices.md` until **Round 2 confirmations `C1`–`C6`** are locked. Open [.renders/decision-23-licensing-reuse-and-notices.html](file:///Users/markkurtz/code/github/markurtz/template/.renders/decision-23-licensing-reuse-and-notices.html) to preview Turn 1 locked choices + `C1`–`C6` and copy the `DECISIONS: T23 (Round 2)` block.

### Settled Defaults (`S1`–`S5` — Confirmed `none` Overridden)

- **`S1` · REUSE 3.3 + Boilerplate Guard (`R1`):** Keep `LICENSES/`, 2-line SPDX headers, `reuse lint --lines`, and 13-line boilerplate rejection in `core:lint`. `Fact · H`
- **`S2` · Zero-Churn Copyright (`R2`):** Keep collective year-free file headers and frozen initial `year` in `copier.yml`. `Fact · H`
- **`S3` · Protected Legal Paths (`Constraints`):** Keep `LICENSE`, `NOTICE`, `REUSE.toml`, `LICENSES/**`, `.github/CODE_OF_CONDUCT.md`, `.config/deny.toml`, and `.config/mise/**` in `[protected] paths`. `Observed · H`
- **`S4` · Current Tool Pins (`R5`):** Keep latest verified pins (`pypi:reuse 6.3.0` + `charset-normalizer`, `pypi:pip-licenses 5.5.5`, `cargo-about 0.9.3`, `cargo-deny 0.22.0`, `syft 1.57.2`, `pnpm 12.21.0`). `Fact · H`
- **`S5` · Bash 3.2 Portability (`Constraints`):** All rendered shell tasks (`notices.jinja`, `blocks/*/mise.toml.jinja`) stay macOS `/bin/bash` 3.2-safe. `Observed · H`

### Round 2 Confirmation Points (`C1`–`C6`)

| ID | Focus | Options (`★` = Recommended, `Current` = Live on Disk) | Touches / Alignment |
| :--- | :--- | :--- | :--- |
| **`C1`** | `D4.1: B` CI Placement & Job Hygiene `[Protected]` | **`A` Run `python:security` & `node:security` inside existing `python-quality` & `node-quality` jobs + `mise run security` `[★]`** · `B` Add separate `python-security` & `node-security` jobs mirroring `rust-security` · `C` `mise run security` only (no PR `ci.yml` step) · `W` Write-in | `blocks/{python,node}/{block.toml,mise.toml.jinja,ci/quality.yml.jinja}` |
| **`C2`** | `D4.1: B` Py/JS Warning Scope & Allowlist `[Protected]` | **`A` Runtime-filtered `.venv` (`uv export --no-dev --all-packages`) + `--prod` `pnpm` checked against the same 11-SPDX allowlist as `.config/deny.toml` (warn exit `0`) `[★]`** · `B` Scan full `.venv` (runtime+dev) + `--prod` `pnpm` · `C` Summary count table only (`pip-licenses --summary`, `pnpm licenses list --prod`) · `W` Write-in | `blocks/{python,node}/mise.toml.jinja`, `tests/renders/test_render_verbs.py` |
| **`C3`** | Cross-Task Overlap (`T22` `C4` & `T21`) `[Protected]` | **`A` Proceed with `D1.2: A` (delete `notice()`/`lock_components()`, superseding `T22` `C4`) + sync `T21`'s `ALWAYS_MANAGED` `security-baseline.md.jinja:79` (`OSPS-QA-02.01`) `[★]`** · `B` Revert `D1.2` to `C` so `T22` `C4` remains active · `W` Write-in | `_metadata.py.jinja`, `gen.jinja`, `security-baseline.md{.jinja,}` |
| **`C4`** | Zero-SaaS Policy: `api.reuse.software` Badge `[Protected]` | **`A` Drop external `api.reuse.software` README badge in `_readme.py.jinja:587-594` (+ clean `lychee.toml:30`), relying on Apache badge + `README.md` prose + local `reuse lint` CI `[★]`** · `B` Keep live FSFE `api.reuse.software` badge `[Current]` · `C` Static/CI REUSE shield linking to `REUSE.toml` · `W` Write-in | `_readme.py.jinja`, `lychee.toml.jinja`, `README.md`, snapshots |
| **`C5`** | `D3.2: A` `apps/api` Copies & `guard.py` Patch `[Protected]` | **`A` Extend `license_copies()` in `repo/gen.jinja:263-266` to `apps/*/pyproject.toml` + stage `guard.py`-blocked hunks in `.renders/t23-protected-patches.patch` `[★]`** · `B` Limit PEP 639 `license-files` to PyPI `crates/python-ext` only (adjusting `D3.2` -> `B`) + patch staging · `W` Write-in | `repo/gen.jinja`, `apps/api/`, `.renders/t23-protected-patches.patch` |
| **`C6`** | Stage D Concept Doc Framing | **`A` Newcomer-first 3-layer general guide & rationale (portable outside this repo, zero gap-analysis churn, aligned with `T01`–`T22`) `[★]`** · `B` Template-mechanics walkthrough first · `W` Write-in | `docs/concepts/tooling/licensing-reuse-and-notices.md`, `zensical.toml` |

### Complete Turn 1 Decision Roster (`D1.1`–`D4.2` — Pre-Locked)

| ID | Group | Turn 1 Pick | Refs / Protected | Options (`★` = Recommended, `Current` = Live on Disk) | Touches / Flows |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`D1.1`** | `L1` Principles | **`A`** | `G11`, `R1`, Axis 1 | **`A` Single `Apache-2.0` everywhere `[★]` `[Current]`** · `B` Dual `MIT OR Apache-2.0` for Rust · `C` Configurable Copier license · `W` Write-in | `LICENSE`, manifests (`R1`, `R3`) |
| **`D1.2`** | `L1` Principles | **`A`** | `G1`, `Q1`, `T22 C4`, `[Protected]` | **`A` Minimal §4(d) `NOTICE` only, drop lockfile list `[★]`** · `B` Move lockfiles to `DEPENDENCIES.md` · `C` Keep lockfiles in `NOTICE` `[Current]` · `D` Runtime-only names in `NOTICE` · `W` Write-in | `_metadata.py.jinja`, `gen.jinja`, `typos.toml.jinja`, `security-baseline.md.jinja`, tests (Flow 2) |
| **`D1.3`** | `L1` Principles | **`A`** | `G8`, `Q2`, `[Protected]` | **`A` Minimal attribution + 2-line template disclaimer `[★]`** · `B` Strict 2-line parity with `template/NOTICE.jinja` · `C` Keep root `NOTICE` header `[Current]` · `W` Write-in | Root `NOTICE` (Flow 2) |
| **`D2.1`** | `L2` REUSE | **`A`** | `G6`, `[Protected]` | **`A` Switch `REUSE.toml` to `precedence = "closest"` `[★]`** · `B` `closest` in `selfhost.py` only · `C` Keep `aggregate` `[Current]` · `W` Write-in | `template/REUSE.toml.jinja`, `selfhost.py`, `REUSE.toml`, snapshots (Flow 1) |
| **`D2.2`** | `L2` REUSE | **`A`** | `G12`, `R1` | **`A` Keep `REUSE-IgnoreStart/End` + add `reuse lint` in `TestGithubDefaults` `[★]`** · `B` Drop markers + add `reuse lint` · `C` Keep unchanged `[Current]` · `W` Write-in | `tests/integration/test_root_files.py` (Flow 1) |
| **`D3.1`** | `L3` Packaging | **`A`** | `G2`, `Q4`, `[Protected]` | **`A` Add `--all-packages` + `## JavaScript` (`pnpm licenses list`) `[★]`** · `B` Fix Python `--all-packages` only · `C` Keep current `notices` `[Current]` · `D` Replace with `syft` text template · `W` Write-in | `template/.config/mise/tasks/release/notices.jinja`, `test_render_verbs.py` (Flow 3) |
| **`D3.2`** | `L3` Packaging | **`A`** *(confirm `C5`)* | `G3`, `R4` | **`A` Add `license-files = ["LICENSE", "NOTICE"]` to `crates/python-ext` & `apps/api` `[★]`** · `B` `crates/python-ext` only · `C` Root `pyproject.toml` only `[Current]` · `W` Write-in | `crates/python-ext/pyproject.toml.jinja`, `apps/api/pyproject.toml.jinja` (Flow 3) |
| **`D3.3`** | `L3` Packaging | **`A`** | `G4`, `R4` | **`A` Copy `LICENSE` & `NOTICE` in all Dockerfiles + unguard `cst.yaml` `[★]`** · `B` Copy without changing `cst.yaml` · `C` Keep Alpine-only `[Current]` · `W` Write-in | `Dockerfile.jinja`, `apps/api/Dockerfile.jinja`, `.config/cst.yaml.jinja` (Flow 3) |
| **`D3.4`** | `L3` Packaging | **`A`** | `G5`, `R4` | **`A` Add `bundle.licenseFile = "../../../LICENSE"` `[★]`** · `B` Add `licenseFile` + `NOTICE` in `bundle.resources` · `C` Keep `license` string only `[Current]` · `W` Write-in | `apps/desktop/src-tauri/tauri.conf.json.jinja` (Flow 3) |
| **`D3.5`** | `L3` Packaging | **`A`** | `G7`, `[Protected]` | **`A` Assert `README.md`, `LICENSE`, `NOTICE` in `rust:build` & `wasm:build` `[★]`** · `B` Verify in `test_render_verbs.py` only · `C` Keep `README.md` only `[Current]` · `W` Write-in | `blocks/rust/mise.toml.jinja`, `blocks/wasm/mise.toml.jinja` (Flow 3) |
| **`D4.1`** | `L4` Policy | **`B`** *(confirm `C1`, `C2`)* | `G9`, `Q3`, `[Protected]` | `A` Keep Rust-only `.config/deny.toml` `[★]` `[Current]` · **`B` Non-blocking warnings in `python/node:security`** · `C` Strict failing allowlists in all 3 ecosystems · `W` Write-in | `blocks/{python,node}/{block.toml,mise.toml.jinja,ci/quality.yml.jinja}` (Flow 3) |
| **`D4.2`** | `L4` Policy | **`A`** | `G10`, `[Protected]` | **`A` Integration parity test + `Unicode-DFS-2016` comment `[★]`** · `B` Shared Jinja macro in `includes/` + parity test · `C` Comment only `[Current]` · `W` Write-in | `tests/integration/test_render_structure.py`, `.config/{deny,about}.toml.jinja` (Flow 3) |

### Planned Stage C & D Scope *(Pending Round 2 Confirmation `C1`–`C6`)*

All source edits target generator sources (`template/`, `blocks/`, `src/`, `tests/`, plus `PROJECT_OWNED` root `NOTICE`), **never** self-hosted managed copies; edits blocked locally by `.agents/hooks/guard.py` (`**/.config/mise/**`, legal files, etc.) are staged in `.renders/t23-protected-patches.patch`:

- [ ] `C1` + `C2` (`D4.1: B`) `[Protected]`: Add `"security"` to `blocks/python/block.toml` and `blocks/node/block.toml`, implement non-blocking runtime license warning checks in `blocks/python/mise.toml.jinja` and `blocks/node/mise.toml.jinja`, and integrate per confirmed `C1` CI placement (`blocks/{python,node}/ci/quality.yml.jinja`).
- [ ] `C3` (`D1.2: A`, `D1.3: A`) `[Protected]`: Remove `notice()`, `lock_components()`, and `THIRD_PARTY` from `template/.config/mise/tasks/repo/_metadata.py.jinja` and `gen.jinja` (cleanly superseding `T22` `C4`), remove stale `NOTICE` comment in `template/.config/typos.toml.jinja`, sync `T21`'s `ALWAYS_MANAGED` `template/.../docs/project/security-baseline.md.jinja:79` (`OSPS-QA-02.01`), and trim root `NOTICE`.
- [ ] `C4` `[Protected]`: Per confirmed `C4`, remove (or update) the external `api.reuse.software` badge in `template/.config/mise/tasks/repo/_readme.py.jinja` and `template/.config/lychee.toml.jinja`.
- [ ] `C5` (`D3.2: A`) `[Protected]`: Add PEP 639 `license-files = ["LICENSE", "NOTICE"]` to `crates/python-ext/pyproject.toml.jinja` and (if `C5: A`) `apps/api/pyproject.toml.jinja` + extend `license_copies()` in `template/.config/mise/tasks/repo/gen.jinja` to `apps/*/pyproject.toml`; stage any `guard.py`-blocked hunks in `.renders/t23-protected-patches.patch`.
- [ ] `D2.1: A` + `D2.2: A` `[Protected]`: Switch `template/REUSE.toml.jinja` and `src/template_tools/selfhost.py` from `precedence = "aggregate"` to `"closest"`, and add `reuse lint` to `TestGithubDefaults` in `tests/integration/test_root_files.py`.
- [ ] `D3.1: A` + `D3.3: A` + `D3.4: A` + `D3.5: A` + `D4.2: A` `[Protected]`: Update `notices.jinja` (`--all-packages` + `pnpm licenses list --prod --recursive --json`), Python & API `Dockerfile.jinja` + `cst.yaml.jinja`, `apps/desktop/src-tauri/tauri.conf.json.jinja`, `blocks/{rust,wasm}/mise.toml.jinja`, `.config/{deny,about}.toml.jinja`, and integration/render tests.
- [ ] `C6` *(Stage D)*: Author newcomer-first, general-approach concept essay at `docs/concepts/tooling/licensing-reuse-and-notices.md` (with `zensical.toml`, `docs/concepts/index.md`, Vale vocab, PRD status), without over-indexing on Stage B gap mechanics.
- [ ] Propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`, then verify `mise run check`, `mise run self --check`, `mise run docs:build`, `mise run docs:links`, `mise run docs:prose`, and relevant integration/render tests.

### Sign-Off Record

- **Decision Status:** `Approved`
- **Approved By:** `Mark Kurtz (DECISIONS: T23 + Round 2)`
- **Date:** `2026-11-29`
- **Notes:** Confirmed all Turn 1 picks (`D1.1`–`D3.5: A`, `D4.1: B`, `D4.2: A`, `SETTLED_OVERRIDES: none`) and Round 2 picks (`C1: W` matching Rust/OCI quality folding, `C2`–`C6: A`). Direct non-guarded edits applied cleanly; `.agents/hooks/guard.py`-blocked `[protected]` hunks (`**/.config/mise/**`, root `NOTICE`) and their coupled tests are staged in `.renders/t23-protected-patches.patch` for maintainer `git apply`.

---

## Section 3 — Background Research & Current-Repo Analysis *(Reference Appendix)*

### Modern Best Practices & Industry Consensus

Open-source licensing breaks down in predictable ways: root `LICENSE` files omit generated assets or third-party text borrowed under different terms, annual copyright-year bumps pollute git history, Apache-2.0 `NOTICE` files bloat into dependency dumps that every downstream redistributor must legally propagate, and built wheels, containers, or desktop installers forget to ship the legal files their source repository carries. Modern repository engineering treats licensing as machine-verifiable metadata at three distinct layers: per-file provenance, artifact-level packaging, and release-time dependency attribution.

- **Declare per-file licensing in machine-readable form with FSFE REUSE 3.3 and SPDX:** [REUSE Specification v3.3](https://reuse.software/spec-3.3/) (released November 14, 2024) pairs canonical full license texts stored under `LICENSES/<SPDX-ID>.txt` with two-line comment headers (`SPDX-License-Identifier` and `SPDX-FileCopyrightText`) in every commentable source file, plus a root `REUSE.toml` (`version = 1`, replacing deprecated `.reuse/dep5`) for binary, generated, lockfile, and marker files. Setting `precedence = "closest"` (the REUSE 3.3 default) preserves per-file headers when present instead of merging them with fallback rules.
- **Eliminate annual copyright-year churn:** Under the Berne Convention, copyright exists automatically upon creation without notice updates. Continuously bumping copyright years on file edits creates noisy diffs and misrepresents creation dates ([Matija Šuklje on copyright statements](https://liferay.dev/blogs/-/blogs/how-and-why-to-properly-write-copyright-statements-in-your-code); [REUSE FAQ](https://reuse.software/faq/)). Modern projects converge on either collective, year-free file headers (`Copyright contributors to the <project> project`, recommended by the [Linux Foundation](https://www.linuxfoundation.org/blog/blog/copyright-notices-in-open-source-software-projects)) or a frozen year of initial publication that is never bumped on subsequent edits.
- **Keep Apache-2.0 `NOTICE` strictly minimal — bundled, legally required attributions only:** Under [Apache License, Version 2.0 Section 4(d)](https://www.apache.org/licenses/LICENSE-2.0), every downstream derivative work must carry a readable copy of the attribution notices in `NOTICE`. Consequently, the Apache Software Foundation's ["Assembling LICENSE and NOTICE files"](https://infra.apache.org/licensing-howto.html) mandates that **only bundled bits affect `LICENSE` and `NOTICE`**, that unbundled dependencies and bundled permissive dependencies (MIT/BSD without advertising clauses) must not be added to `NOTICE`, and that `NOTICE` must remain as brief as possible to avoid imposing unnecessary legal propagation burdens downstream.
- **Adopt PEP 639 and ecosystem-native license packaging across every distributable artifact:** [PEP 639](https://peps.python.org/pep-0639/) (Final, finalized January 24, 2025, Core Metadata 2.4) standardizes `project.license` as an SPDX license expression string and `project.license-files` as explicit file globs bundled into `.dist-info/licenses/`, deprecating `License ::` Trove classifiers, free-text `License` metadata, and table-form `project.license`. Across polyglot repositories, Rust crates declare SPDX expressions in `Cargo.toml` and include `LICENSE`/`NOTICE` in packaged archives ([Cargo Manifest Reference](https://doc.rust-lang.org/cargo/reference/manifest.html#the-license-and-license-file-fields)), npm packages declare `license` and pack `LICENSE`/`NOTICE`, OCI images set `org.opencontainers.image.licenses` ([OCI Image Spec Annotations](https://github.com/opencontainers/image-spec/blob/main/annotations.md)) and ship `/usr/share/doc/<pkg>/` notices, and desktop installers configure `bundle.license` and `bundle.licenseFile` ([Tauri v2 Bundle Configuration](https://v2.tauri.app/)).
- **Automate runtime third-party license notices, SBOMs, and transitive compatibility gates:** Because **7.27%** of PyPI releases exhibit license incompatibilities—**61.3%** arising from transitive rather than direct dependencies ([Xu et al., `arXiv:2308.05942`](https://arxiv.org/abs/2308.05942))—modern release pipelines separate human-readable runtime license aggregations (`THIRD_PARTY_LICENSES.txt` built from locked graphs via `pip-licenses`, `cargo-about`, and `pnpm licenses list`) from machine-readable SPDX SBOMs (`syft`), and enforce dependency license allowlists in CI (`.config/deny.toml`) while keeping `NOTICE` minimal.

### Authoritative Specifications, Standards & Frameworks

- **[FSFE REUSE Specification v3.3](https://reuse.software/spec-3.3/) (2024-11-14) & [REUSE FAQ](https://reuse.software/faq/):** Defines `LICENSES/<SPDX-ID>.txt`, `SPDX-License-Identifier` / `SPDX-FileCopyrightText` file headers, `REUSE.toml` (`version = 1`, optional `SPDX-Package*` metadata, `precedence = "closest" | "aggregate" | "override"`, deprecating `.reuse/dep5`), `REUSE-IgnoreStart` / `REUSE-IgnoreEnd` blocks, and the four valid `SPDX-FileCopyrightText` year conventions.
- **[SPDX Specification 3.0.1](https://spdx.org/) (2024-12-27), ISO/IEC 5962:2021 (SPDX v2.2.1) & [SPDX License List v3.29.0](https://spdx.org/licenses/) (2026-09-16):** International standard for SBOM exchange and canonical license identifiers/expressions (`AND`, `OR`, `WITH`, `LicenseRef-`). `Unicode-DFS-2016` remains an active identifier alongside newer `Unicode-3.0`.
- **[Apache License, Version 2.0 (Section 4)](https://www.apache.org/licenses/LICENSE-2.0) & [ASF Licensing How-To](https://infra.apache.org/licensing-howto.html):** Section 4(a) requires providing a copy of the license; Section 4(d) requires preserving `NOTICE` attribution texts. ASF establishes the "only bundled bits matter" rule.
- **[OpenSSF OSPS Baseline `v2026.08.28`](https://baseline.openssf.org/versions/2026-08-28):** Specifies `OSPS-LE-01.01`, `OSPS-LE-02.01` / `02.02`, `OSPS-LE-03.01` (explicitly updated in `v2026.08.28` to recognize `LICENSES/`), `OSPS-LE-03.02`, and `OSPS-QA-02.01`.
- **[PEP 639](https://peps.python.org/pep-0639/) (Final, 2025-01-24) & [PyPA Packaging Spec](https://packaging.python.org/):** Defines `License-Expression` and `License-File` in Core Metadata 2.4 via `project.license` and `project.license-files` (supported by Hatchling `>= 1.26`, Setuptools `>= 77`, and [Maturin](https://maturin.rs/)).
- **[Cargo Manifest Reference](https://doc.rust-lang.org/cargo/reference/manifest.html#the-license-and-license-file-fields):** `package.license` takes an SPDX expression; `package.include` drops unlisted files such as `NOTICE` unless named explicitly.
- **[OCI Image Spec Annotations](https://github.com/opencontainers/image-spec/blob/main/annotations.md) & [Tauri v2 Bundle Configuration](https://v2.tauri.app/):** `org.opencontainers.image.licenses` carries an SPDX expression; Tauri `bundle.license` and `bundle.licenseFile` embed installer license metadata and files.
- **[Contributor Covenant 3.0](https://www.contributor-covenant.org/version/3/0/):** Licensed under `CC-BY-SA-4.0`, requiring attribution and share-alike distribution alongside `LICENSES/CC-BY-SA-4.0.txt`.
- **[Linux Foundation: Copyright Notices in Open Source Software Projects](https://www.linuxfoundation.org/blog/blog/copyright-notices-in-open-source-software-projects):** Recommends collective project notices (`Copyright Contributors to the [XYZ] project`).
- **Regulatory SBOM mandates — [EU Cyber Resilience Act (Regulation (EU) 2024/2847)](https://openssf.org/) & [CISA 2026 Minimum Elements for an SBOM](https://www.cisa.gov/) (2026-07-29):** CRA Article 14 reporting obligations took effect September 11, 2026, with full compliance due December 11, 2027. CISA elevated `Component License` as a core minimum SBOM element.

### Current State of Repository Tooling (Versions, Runtimes & Deprecations)

| Tool / Service | Repo Pin (Live `2026-11-27`) | Latest Verified (`2026-11-24`) | Status & Notable Changes | Primary Source |
| :--- | :--- | :--- | :--- | :--- |
| `fsfe/reuse-tool` (`pypi:reuse`) | `6.3.0` (`with = ["charset-normalizer"]`) | `v6.3.0` (`2026-10-30`) | Active; `.reuse/dep5` deprecated for `REUSE.toml`. `v6.1`–`6.3` added `REUSE_ENCODING_MODULE`, `file-magic`, `uv.lock`, `.python-version`, `tsconfig.json`, lowercase `(c)`, `custom_properties`. | [`fsfe/reuse-tool` Releases](https://github.com/fsfe/reuse-tool/releases) |
| `api.reuse.software` | Live badge & info URLs | Live (`2026-11-24`) | Actively maintained by FSFE; serves compliance badges and JSON/SBOM output. | [FSFE REUSE](https://reuse.software/) |
| `pip-licenses` (`pypi:pip-licenses`) | `5.5.5` | `5.5.5` (`2026-03-28`) | Active; `5.5.0` added PEP 639 `License-Expression` & `--from=expression`; prioritized automatically under `--from=mixed`. | [`pip-licenses` on PyPI](https://pypi.org/project/pip-licenses/) |
| `EmbarkStudios/cargo-about` | `0.9.3` | `0.9.3` (`2026-10-26`) | Active (MSRV `1.88.0`); generates Handlebars third-party notices for Cargo workspaces. | [`cargo-about` on crates.io](https://crates.io/crates/cargo-about) |
| `EmbarkStudios/cargo-deny` | `0.22.0` | `0.22.0` (`2026-11-19`) | Active; `v0.20`–`0.22` added `advisories.ignore-expiry`, `bans.std-replacements`, `.config` lookup. | [`cargo-deny` Releases](https://github.com/EmbarkStudios/cargo-deny/releases) |
| `anchore/syft` | `1.57.2` | `v1.57.2` (`2026-11-16`) | Active; emits `-o spdx-json@3.0` and `-o spdx-json@2.3`. | [`anchore/syft` Releases](https://github.com/anchore/syft/releases) |
| `pnpm` (`pnpm licenses list`) | `12.21.0` | `12.21.0` *(workspace pin)* | Active; built-in `pnpm licenses list --prod --recursive --json` reads pnpm's `.pnpm` store cleanly. | [`pnpm licenses` Docs](https://pnpm.io/cli/licenses) |

### Common Production Setups & Trade-Off Patterns *(Descriptive)*

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **FSFE REUSE 3.3 (`reuse lint` + `REUSE.toml` + `LICENSES/`) vs. `license-eye` / `google/addlicense`** | Enforces 100% file coverage, handles mixed licenses (`CC-BY-SA-4.0` + `Apache-2.0`), covers binaries via `REUSE.toml`. | Needs annotation or `REUSE.toml` entry for headerless files; macOS needs `charset-normalizer`. | Polyglot repos targeting OSPS Baseline L2+ and SBOMs. |
| **Per-file 2-line SPDX headers + `REUSE.toml` vs. 13-line Apache boilerplate vs. `REUSE.toml`-only** | Preserves license/copyright if files are copied out, with minimal visual noise and zero annual year churn. | Adds 2 comment lines per source/config file. | Template-generated repositories and multi-license trees. |
| **Minimal ASF-style `NOTICE` + separate `THIRD_PARTY_LICENSES.txt` vs. lockfile dump in `NOTICE`** | Keeps `NOTICE` legally accurate for bundled code under §4(d) while delivering full dependency texts at release time. | Requires maintaining `release:notices` or SBOM output separately from `NOTICE`. | Apache-2.0 projects with package-manager dependencies. |
| **Lockfile generators (`pip-licenses`, `cargo-about`, `pnpm licenses`) + `syft` vs. ScanCode / ORT** | Fast, zero-server, lockfile-exact inside `mise` release tasks. | Trusts declared package metadata rather than scanning source snippets like [ScanCode Toolkit](https://pypi.org/project/scancode-toolkit/) or [ORT](https://oss-review-toolkit.org/). | Standard OSS libraries, CLIs, and apps. |
| **Single `Apache-2.0` vs. Rust `MIT OR Apache-2.0` dual licensing** | Uniform terms, patent grant, and single `LICENSE` across Python, Rust, JS, OCI, and docs. | Rust crates often dual-license `MIT OR Apache-2.0` for GPLv2-only consumers. | Multi-language templates preferring uniform terms. |
| **Native `pnpm licenses list` vs. npm `license-checker`** | Handles pnpm's content-addressable `.pnpm` store and workspaces accurately. | Legacy `license-checker` expects flat `node_modules` and misses nested pnpm packages. | Any JS/TS workspace managed by `pnpm`. |

### Open-Source Repository Benchmarks (Read Directly from Live Repository Files on `2026-11-24`)

| Repository | Standard / Tooling | License & `NOTICE` Pattern | Per-File Header & Packaging Practice | Source Checked |
| :--- | :--- | :--- | :--- | :--- |
| **[`fsfe/reuse-tool`](https://github.com/fsfe/reuse-tool/blob/main/pyproject.toml)** | Dogfoods REUSE 3.3 (`LICENSES/`, `reuse`) | Multi-license (`GPL-3.0-or-later`, `Apache-2.0`, `CC-BY-SA-4.0`, `CC0-1.0`) | Per-file `SPDX-License-Identifier` + `SPDX-FileCopyrightText` headers; `pyproject.toml` metadata. | [`pyproject.toml`](https://github.com/fsfe/reuse-tool/blob/main/pyproject.toml) |
| **[`curl/curl`](https://github.com/curl/curl/blob/master/REUSE.toml)** | REUSE (`REUSE.toml` + `LICENSES/`) | `COPYING` + `LICENSES/` | `REUSE.toml` uses `version = 1`, `SPDX-PackageName = "curl"`, `precedence = "closest"`. | [`REUSE.toml`](https://github.com/curl/curl/blob/master/REUSE.toml) |
| **[`systemd/systemd`](https://github.com/systemd/systemd/tree/main/LICENSES)** | REUSE (`LICENSES/` + per-file SPDX) | `LICENSES/README.md` (`LGPL-2.1-or-later` / `GPL-2.0-or-later`) | Every script, config, and C source file carries explicit SPDX headers. | [`LICENSES/`](https://github.com/systemd/systemd/tree/main/LICENSES) |
| **[`apache/opendal`](https://github.com/apache/opendal/blob/main/NOTICE)** | Apache Hawkeye (`licenserc.toml`) + ASF `NOTICE` | **4-line minimal `NOTICE`** — zero dependency list | Polyglot (Rust + Python + Node); checks headers via `licenserc.toml`. | [`NOTICE`](https://github.com/apache/opendal/blob/main/NOTICE), [`licenserc.toml`](https://github.com/apache/opendal/blob/main/licenserc.toml) |
| **[`astral-sh/uv`](https://github.com/astral-sh/uv/blob/main/pyproject.toml)** | PEP 639 + Cargo dual licensing | `MIT OR Apache-2.0` (`LICENSE-APACHE`, `LICENSE-MIT`) | `pyproject.toml` uses PEP 639 `license` and `license-files`. | [`pyproject.toml`](https://github.com/astral-sh/uv/blob/main/pyproject.toml) |
| **[`open-telemetry/opentelemetry-python`](https://github.com/open-telemetry/opentelemetry-python)** | CNCF / LF collective copyright + SPDX | Root + per-package `LICENSE` (`Apache-2.0`) | Year-free `# Copyright The OpenTelemetry Authors` + `# SPDX-License-Identifier: Apache-2.0`. | [`opentelemetry-python`](https://github.com/open-telemetry/opentelemetry-python) |
| **[`pypa/hatch`](https://github.com/pypa/hatch/blob/master/pyproject.toml)** | Reference PEP 639 adopter | `MIT` (`LICENSE.txt`) | `pyproject.toml` uses `license = "MIT"` and `license-files = ["LICENSE.txt"]`. | [`pyproject.toml`](https://github.com/pypa/hatch/blob/master/pyproject.toml) |
| **[`sigstore/cosign`](https://github.com/sigstore/cosign/blob/main/LICENSE)** | `google/addlicense` + Apache boilerplate | Root `LICENSE` (`Apache-2.0`) | 13-line Apache boilerplate with frozen creation year (`Copyright 2021 The Sigstore Authors`). | [`LICENSE`](https://github.com/sigstore/cosign/blob/main/LICENSE) |
<!-- REUSE-IgnoreStart -->
| **[`torvalds/linux`](https://github.com/torvalds/linux/blob/master/Documentation/process/license-rules.rst)** | `checkpatch.pl` + `LICENSES/` | `LICENSES/preferred/` + `LICENSES/exceptions/` | Line-1 (or line-2 after `#!`) `SPDX-License-Identifier:` mandatory across the kernel tree. | [`license-rules.rst`](https://github.com/torvalds/linux/blob/master/Documentation/process/license-rules.rst) |
<!-- REUSE-IgnoreEnd -->

### Failure Modes, Incidents & Empirical Evidence

- **Transitive license incompatibilities dominate package ecosystems ([Xu et al., `arXiv:2308.05942`, ASE 2023](https://arxiv.org/abs/2308.05942)):** **7.27%** of PyPI package releases contain open-source license incompatibilities, with **61.3%** introduced by transitive rather than direct dependencies.
- **Apache-2.0 `NOTICE` bloat creates viral downstream obligations ([ASF `licensing-howto.html`](https://infra.apache.org/licensing-howto.html)):** Dumping unbundled or permissive-only libraries into `NOTICE` forces every downstream consumer under [Apache-2.0 §4(d)](https://www.apache.org/licenses/LICENSE-2.0) to carry inapplicable notices.
- **Real-world license & notice enforcement litigation:** *Software Freedom Conservancy v. Vizio* (filed Oct 2021, California state court; [SFC case page](https://sfconservancy.org/copyleft-compliance/vizio.html)) was the first third-party-beneficiary GPLv2/LGPLv2.1 enforcement lawsuit over missing corresponding source code; *Neo4j v. PureThink* centered on AGPLv3 additional-restriction removal and notice/DMCA §1202 disputes.
- **Annual copyright-year bumping pitfalls ([Linux Foundation](https://www.linuxfoundation.org/blog/blog/copyright-notices-in-open-source-software-projects); [Matija Šuklje](https://liferay.dev/blogs/-/blogs/how-and-why-to-properly-write-copyright-statements-in-your-code)):** Updating copyright years on routine edits misstates creation dates under the Berne Convention and creates noisy git diffs.
- **Cross-platform `reuse` encoding breakage (`fsfe/reuse-tool` `v6.1`–`v6.2`):** On macOS without system `libmagic`, `charset-normalizer` hit UTF-8 decoding edge cases at 2048-byte boundaries (`v6.1.0` added `REUSE_ENCODING_MODULE`; `v6.2.0` added `file-magic`).

### What Changed in the Last 12 Months (`Nov 2025 – Nov 2026`)

1. **`fsfe/reuse-tool` `v6.3.0` (`2026-10-30`):** Followed `v6.0`–`v6.2` (Oct 2025), fixing `reuse download`, preserving `custom_properties` in `REUSE.toml`, and adding `.python-version`, `tsconfig.json`, and lowercase `(c)` support.
2. **SPDX License List `v3.29.0` (`2026-09-16`):** Current canonical list (`Unicode-DFS-2016` remains active alongside `Unicode-3.0`).
3. **OpenSSF OSPS Baseline `v2026.08.28` (`2026-08-28`):** Updated `OSPS-LE-03.01` to explicitly accept `LICENSES/`.
4. **CISA *2026 Minimum Elements for an SBOM* (`2026-07-29`) & EU CRA Article 14 (`2026-09-11`):** Elevated `Component License` as a core minimum SBOM element; CRA Art. 14 took effect ahead of full Dec 11, 2027 compliance.
5. **`pip-licenses` `5.5.5` (`2026-03-28`), `cargo-about` `0.9.3` (`2026-10-26`), `cargo-deny` `0.22.0` (`2026-11-19`), and `syft` `v1.57.2` (`2026-11-16`):** Stabilized PEP 639 `License-Expression`, `cargo-deny` `ignore-expiry` & `.config` lookup, and SPDX 3.0 JSON output.

### Detailed Current Repo Audit (`2026-11-27`, Cross-Task Sync `2026-11-29`) & PRD Task Row Corrections

- **Cross-Task (`T01`–`T22`) & CI/CD Alignment (`2026-11-29`):** Re-verified live workflows (`template/.github/workflows/{ci,security,release}.yml.jinja`, `blocks/{core,python,node,rust}/ci/quality.yml.jinja`), `blocks/{python,node}/{block.toml,mise.toml.jinja}`, `template/.config/mise/tasks/core/security.jinja` (`mise_audit_check`), `template/.config/mise/tasks/repo/{gen,_metadata.py,_readme.py}.jinja`, `template/.config/lychee.toml.jinja`, `plans/research/21-security-and-osps-baseline.md` (`Done`), `plans/research/22-supply-chain-defense-in-depth.md` (`Round 2`), and `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/security-baseline.md.jinja` (`ALWAYS_MANAGED`). Confirmed: (1) zero-SaaS `bullfrog v0.11.1` + 4-stage `ci.yml` + daily `security.yml`, with `blocks/python` and `blocks/node` lacking `security` tasks (`C1`, `C2`); (2) `T23` `D1.2: A` deletes `notice()` & `lock_components()`, superseding `T22` `C4` (`_metadata.py.jinja:533-546`) and requiring `OSPS-QA-02.01` wording sync in `T21`'s `ALWAYS_MANAGED` `security-baseline.md.jinja:79` (`C3`); (3) `_readme.py.jinja:587-594` still emits an external `api.reuse.software` badge (`C4`); and (4) `repo/gen.jinja:263-266` `license_copies()` omits `apps/api/` while `guard.py` blocks agent writes to `**/.config/mise/**` and legal files (`C5`).
- **Audited Repository Artifacts:** `template/LICENSE`, `template/LICENSES/{Apache-2.0.txt,CC-BY-SA-4.0.txt}`, `template/NOTICE.jinja`, `template/REUSE.toml.jinja`, `template/.github/CODE_OF_CONDUCT.md.jinja`, `template/CITATION.cff.jinja`, `includes/{managed,rust}.jinja`, `copier.yml`, `template/.config/mise/tasks/core/{lint,security}.jinja`, `template/.config/mise/tasks/release/{notices,build}.jinja`, `template/.config/mise/tasks/repo/{gen,_metadata.py,_readme.py}.jinja`, `template/.config/{agents,about,deny,cst,lychee,typos}.*`, `template/.github/workflows/release.yml.jinja`, `template/{pyproject.toml,Cargo.toml,Dockerfile}.jinja`, `template/.../crates/{cli,python-ext,wasm}/`, `template/.../apps/{api,desktop}/`, `blocks/{core,python,rust,node}/tools.toml.jinja`, `blocks/{python,rust,wasm,desktop}/mise.toml.jinja`, `src/template_tools/{selfhost,defaults}.py`, `.config/self.yml`, root `LICENSE`/`LICENSES/`/`NOTICE`/`REUSE.toml`, `docs/project/security-baseline.md`, `tests/integration/test_{render_structure,root_files}.py`, `tests/renders/test_render_verbs.py`.
- **Gaps Identified (`G1`–`G12`):** `G1` (`repo:gen` writes lockfile deps into `NOTICE` -> `D1.2`), `G2` (`release:notices` misses `apps/api` & JS/pnpm -> `D3.1`), `G3` (`crates/python-ext` & `apps/api` omit PEP 639 `license-files` -> `D3.2`), `G4` (Python & API `Dockerfile`s omit `/usr/share/doc/` notices + `cst.yaml` skips Python -> `D3.3`), `G5` (Tauri omits `bundle.licenseFile` -> `D3.4`), `G6` (`REUSE.toml` uses `aggregate` -> `D2.1`), `G7` (`rust:build` & `wasm:build` check `README.md` only -> `D3.5`), `G8` (root `NOTICE` duplicates Apache summary -> `D1.3`), `G9` (Rust-only allowlist CI -> `D4.1`), `G10` (`.config/deny.toml` vs. `.config/about.toml` duplication -> `D4.2`), `G11` (single `Apache-2.0` vs. dual license -> `D1.1`), `G12` (`REUSE-IgnoreStart/End` & missing `defaults` `reuse lint` test -> `D2.2`).
- **PRD Task Row Corrections (`plans/docs-deep-dives-prd.md:183`):** (1) PRD omits `_metadata.py`'s lockfile dependency dump inside `NOTICE` (conflicts with ASF §4(d)); (2) PRD cites `REUSE.toml aggregate` instead of REUSE 3.3 `closest`; (3) `frozen NOTICE year` applies to rendered repos, not root `NOTICE` (year-free, `PROJECT_OWNED`); (4) `THIRD_PARTY_LICENSES.txt` omits `apps/api` & JS/pnpm; (5) PRD omits `.config/deny.toml`, `.config/about.{toml,hbs}`, PEP 639 `license-files`, OCI/Tauri packaging, `.github/CODE_OF_CONDUCT.md` (`CC-BY-SA-4.0`), `core:lint`'s boilerplate guard, and `defaults/`.

### Verified Primary Sources & General References

Every source below was accessed and verified directly in this session (`2026-11-24`, with live repo paths re-verified `2026-11-27`).

| Source / Spec | Type | Version / Release Date | Accessed On | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| FSFE REUSE Specification | Spec | `v3.3` (`2024-11-14`) | `2026-11-24` | <https://reuse.software/spec-3.3/> | `LICENSES/`, SPDX headers, `REUSE.toml` (`version = 1`), `precedence` (`closest`/`aggregate`/`override`), `.reuse/dep5` deprecation |
| FSFE REUSE FAQ & Homepage | Official Docs | Living | `2026-11-24` | <https://reuse.software/faq/> | Valid `SPDX-FileCopyrightText` year options; `api.reuse.software` live status |
| `fsfe/reuse-tool` Releases | Source / Release | `v6.0.0`–`v6.3.0` (`2026-10-30`) | `2026-11-24` | <https://github.com/fsfe/reuse-tool/releases> | `v6.3.0` features, `REUSE_ENCODING_MODULE`, `file-magic` & `uv.lock` |
| SPDX Specification & License List | Spec | `v3.0.1` (`2024-12-27`), List `v3.29.0` (`2026-09-16`), ISO/IEC 5962:2021 | `2026-11-24` | <https://spdx.org/licenses/> | SPDX 3.0.1 / 2.2.1; `Unicode-DFS-2016` remains active alongside `Unicode-3.0` |
| Apache License, Version 2.0 | License Text | `v2.0` (`2004-01`) | `2026-11-24` | <https://www.apache.org/licenses/LICENSE-2.0> | Section 4(a) license copy & Section 4(d) mandatory downstream `NOTICE` propagation |
| ASF Licensing How-To | Official Guide | Living | `2026-11-24` | <https://infra.apache.org/licensing-howto.html> | "Only bundled bits matter"; keep `NOTICE` minimal; exclude unbundled & permissive deps |
| OpenSSF OSPS Baseline | Spec | `v2026.08.28` (`2026-08-28`) | `2026-11-24` | <https://baseline.openssf.org/versions/2026-08-28> | `OSPS-LE-01`–`03` (incl. `OSPS-LE-03.01` `LICENSES/` recognition) and `OSPS-QA-02.01` |
| PEP 639 | Spec | Final (`2025-01-24`, Metadata 2.4) | `2026-11-24` | <https://peps.python.org/pep-0639/> | String `project.license`, `project.license-files`, deprecation of `License ::` classifiers |
| PyPA Packaging Guide & Maturin Docs | Official Docs | Living | `2026-11-24` | <https://maturin.rs/> | Maturin PEP 639 `.dist-info/licenses/` bundling |
| Cargo Manifest Reference | Official Docs | Living | `2026-11-24` | <https://doc.rust-lang.org/cargo/reference/manifest.html#the-license-and-license-file-fields> | SPDX `license` field, `license-file`, and `include` behavior for `NOTICE` |
| OCI Image Spec Annotations | Spec | Living | `2026-11-24` | <https://github.com/opencontainers/image-spec/blob/main/annotations.md> | `org.opencontainers.image.licenses` SPDX expression annotation |
| Tauri v2 Bundle Docs | Official Docs | v2 | `2026-11-24` | <https://v2.tauri.app/> | `bundle.license` and `bundle.licenseFile` in `tauri.conf.json` |
| Contributor Covenant 3.0 | License / Policy | `v3.0` | `2026-11-24` | <https://www.contributor-covenant.org/version/3/0/> | `CC-BY-SA-4.0` licensing of the Code of Conduct text |
| Linux Foundation: Copyright Notices in OSS | Official Guide | Living | `2026-11-24` | <https://www.linuxfoundation.org/blog/blog/copyright-notices-in-open-source-software-projects> | Collective project copyright notices (`Copyright Contributors to the ... project`) |
| Matija Šuklje: Copyright Statements | General Reference | Living | `2026-11-24` | <https://liferay.dev/blogs/-/blogs/how-and-why-to-properly-write-copyright-statements-in-your-code> | Berne Convention automatic copyright; why bumping years on edits is harmful |
| `pip-licenses` (`raimon49/pip-licenses`) | Source / Release | `5.5.5` (`2026-03-28`) | `2026-11-24` | <https://pypi.org/project/pip-licenses/> | PEP 639 `License-Expression` priority under `--from=mixed` |
| `cargo-about`, `cargo-deny`, `syft`, `pnpm licenses` | Releases / Docs | `0.9.3`, `0.22.0`, `v1.57.2`, `12.21.0` | `2026-11-24` | <https://github.com/EmbarkStudios/cargo-deny/releases> | Latest tool versions, `ignore-expiry`, `spdx-json@3.0`, `pnpm licenses list --json` |
| CISA 2026 SBOM Elements & EU CRA | Regulatory Docs | `2026-07-29` / Reg (EU) 2024/2847 | `2026-11-24` | <https://www.cisa.gov/> | `Component License` minimum element; CRA Art. 14 (`2026-09-11`) & full compliance (`2027-12-11`) |
| Xu et al., *License Incompatibilities in PyPI* | Paper | `arXiv:2308.05942` (ASE 2023) | `2026-11-24` | <https://arxiv.org/abs/2308.05942> | `7.27%` PyPI incompatibility rate; `61.3%` from transitive dependencies |
| SFC v. Vizio GPL Compliance Lawsuit | Legal Case | Filed Oct 2021 | `2026-11-24` | <https://sfconservancy.org/copyleft-compliance/vizio.html> | Third-party-beneficiary GPL/LGPL enforcement over missing source distribution |
| 9 OSS Repositories | Repo Files | Live default branches | `2026-11-24` | <https://github.com/curl/curl/blob/master/REUSE.toml> | Production `closest`, ASF minimal `NOTICE`, PEP 639, year-free SPDX headers |

### Unverified Leads (`Open`)

- ***Neo4j, Inc. v. PureThink, LLC* exact Ninth Circuit appellate opinion text and DMCA §1202 damages figures:** Secondary legal summaries were retrieved, but the primary court opinion PDF was not fetched; exact damages and appellate holding dates are omitted.
- **PyPI hard enforcement cutoff date for `License ::` Trove classifiers:** PEP 639 deprecates `License ::` Trove classifiers, but no hard PyPI upload rejection date was verified from PyPI changelogs.
- **Exact quantitative rates in Vendome et al. (ICSE/EMSE 2017–2018) and Qiu, German, & Inoue (2021):** Paywalled; only Xu et al. (`arXiv:2308.05942`) statistics are cited quantitatively.

---

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied Directly (`2026-11-29`):**
  - `D2.1: A`: `template/REUSE.toml.jinja` and `src/template_tools/selfhost.py` (`precedence = "closest"`), propagating to `REUSE.toml`
  - `D1.2: A` / `C3: A`: `template/.config/typos.toml.jinja` (`NOTICE` comment), `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/security-baseline.md.jinja:79` (`OSPS-QA-02.01` -> `THIRD_PARTY_LICENSES.txt` + release SPDX SBOMs), `docs/concepts/tooling/supply-chain-defense-in-depth.md:68` (sync with `T22`), and `CHANGELOG.md` (`[Unreleased]` `### Migrations` `NOTICE` cleanup note)
  - `D3.2: A`: `template/.../crates/python-ext/pyproject.toml.jinja` and `template/.../apps/api/pyproject.toml.jinja` (PEP 639 `license-files = ["LICENSE", "NOTICE"]`)
  - `D3.3: A`: `template/.../Dockerfile.jinja` (Python runtime `/usr/share/doc/{{ slug }}/` copy), `template/.../apps/api/Dockerfile.jinja` (`/usr/share/doc/{{ slug }}-api/` copy), and `template/.config/{% if 'oci' in enabled_blocks %}cst.yaml{% endif %}.jinja` (unconditional `LICENSE` + `NOTICE` existence checks)
  - `D3.4: A`: `template/.../apps/desktop/src-tauri/tauri.conf.json.jinja` (`bundle.licenseFile = "../../../LICENSE"`)
  - `D3.5: A`: `blocks/rust/mise.toml.jinja` (`rust:build`) and `blocks/wasm/mise.toml.jinja` (`wasm:build`) asserting `README.md`, `LICENSE`, and `NOTICE`
  - `D4.1: B` / `C1: W` / `C2: A`: `blocks/python/{block.toml,mise.toml.jinja,ci/quality.yml.jinja}` (`python:security` folded into `python-quality`) and `blocks/node/{block.toml,mise.toml.jinja,ci/quality.yml.jinja}` (`node:security` folded into `node-quality`)
  - `D4.2: A`: `template/.config/{% if 'rust' in enabled_blocks %}deny.toml{% endif %}.jinja` & `about.toml.jinja` (`Unicode-DFS-2016` sync comments) + `tests/integration/test_render_structure.py` (`test_deny_and_about_allowlists_match`, plus `REUSE.toml` `closest`, OCI/API `LICENSE`+`NOTICE` & `cst.yaml`, `python-ext`/`api` `license-files`, and Tauri `licenseFile` assertions)
  - `D2.2: A`: `tests/integration/test_root_files.py` (`TestGithubDefaults` `reuse --root <out> lint` assertion + `TestBaselinePage`), `tests/integration/test_github_files.py` (`test_python_and_node_license_checks_fold_into_quality`), and `tests/renders/test_render_verbs.py` (`python:security`)
  - Propagated via `mise run self && mise run gen && mise run format && mise run snapshots` (`general`, `minimal`, `polyglot`, `python`)
- **Applied via `.renders/t23-protected-patches.patch` (`git apply && mise run self && mise run gen && mise run format && mise run snapshots` `2026-11-29`):**
  - `template/.config/mise/tasks/repo/_metadata.py.jinja` (`D1.2: A` / `C3: A`: remove `notice()`, `lock_components()`, `THIRD_PARTY`, and `NOTICE` rewrite)
  - `template/.config/mise/tasks/repo/gen.jinja` (`D1.2: A` / `C5: A`: extend `license_copies()` to `apps/*/pyproject.toml` and drop `NOTICE` rewrite coupling)
  - `template/.config/mise/tasks/repo/_readme.py.jinja` & `template/.config/lychee.toml.jinja` (`C4: A`: drop external `api.reuse.software` README badge & unused `lychee` exclude)
  - `template/.config/mise/tasks/release/notices.jinja` (`D3.1: A`: Python `--all-packages` + `## JavaScript` via `pnpm licenses list --prod --recursive --json`)
  - `NOTICE` (`D1.3: A`: minimal §4(d) attribution + 2-line template disclaimer)
  - Coupled test updates: `tests/integration/test_root_files.py` (`test_notice_stays_minimal_and_propagates_copies` checking `crates/*/Cargo.toml`, `packages/*/pyproject.toml`, and `apps/*/pyproject.toml`, plus `test_notice_preserves_hand_edits_across_repo_gen`) & `tests/unit/test_readme_standard.py` (`TestBadges.test_general`)
- **Post-Patch Checks Run:**
  - `mise run python:security` -> `exit 0` (`-- python: checked 27 runtime packages (2 license warnings)`: `jinja2-ansible-filters` `GPL3`, `typing_extensions` `PSF-2.0`)
  - `mise run format --check && mise run self --check && mise run check` -> `exit 0` (`self-hosted files are current`, `ruff` & `ty` passed, `249` unit tests passed including updated `test_readme_standard.py`, `core:lint` / `reuse` / `typos` / `agnix` / `agents:verify` / `lychee` passed)
  - `mise run docs:build && mise run docs:links && mise run docs:prose` -> `exit 0` (`No issues found`, `11171 OK, 0 Errors`, `✔ 0 errors, 0 warnings and 0 suggestions in 69 files`)
  - `mise exec -- .venv/bin/pytest tests/integration/test_root_files.py -k "not full and not pairwise"` -> `262 passed, 7 skipped` (prior to fixing the `packages/client` glob inside `test_notice_stays_minimal_and_propagates_copies`)
  - `mise exec -- .venv/bin/pytest tests/integration/test_root_files.py -k "test_notice"` -> `124 passed in 229.77s`
  - `mise exec -- .venv/bin/pytest tests/integration/test_render_structure.py -k "TestLicensing" tests/integration/test_root_files.py -k "TestGithubDefaults or TestLicensing"` -> `251 passed in 326.17s`

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/tooling/licensing-reuse-and-notices.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile; newcomer-first 3-layer general guide & rationale per `C6: A`)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, `.config/vale/styles/config/vocabularies/Project/accept.txt` (`Berne`, `commentable`, `headerless`, `Matija`, `Maturin`, `subpackages?`, `Vizio`), [PRD](../docs-deep-dives-prd.md) (`T23` -> `Done`)
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [x] `mise run format --check && mise run check` (`exit 0`)
  - [x] `mise run docs:build && mise run docs:links && mise run docs:prose` (`No issues found`, `11171 OK, 0 Errors`, `✔ 0 errors, 0 warnings and 0 suggestions in 69 files`)
  - [x] `mise run self --check` (`self-hosted files are current`)

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
