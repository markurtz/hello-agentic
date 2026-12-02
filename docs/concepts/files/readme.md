---
title: "Designing README.md: First Contact and Managed Regions"
description: "How to structure a README for 30-second evaluation, multi-registry rendering, and drift-free template updates."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Designing `README.md`: First Contact and Managed Regions

Most repositories treat `README.md` as static prose written once on day one and patched by hand forever after. Within months, build badges point at broken feature branches, install snippets omit new distribution channels, BibTeX entries lag behind releases, and template updates collide with custom project descriptions. Separating volatile, machine-derivable sections from project-owned prose keeps `README.md` trustworthy across GitHub and package registries without taking editorial voice away from maintainers.

- **Design for 30-second first contact:** Put purpose, runnable proof, and honest scope boundaries ahead of reference links while leaving all narrative sections under project ownership.
- **Author inside a publish-safe subset:** Write one Markdown and HTML dialect that renders reliably on GitHub, PyPI, crates.io, and npm without fragile build-time rewrites.
- **Derive volatile metadata at generation time:** Splice headers, grouped badges, navigation links, install channels, package tables, policy pointers, and BibTeX citations straight from project manifests and `CITATION.cff`.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Engineers evaluating `markurtz/hello-agentic`, platform teams building multi-language project templates, and contributors extending rendered repositories.
> - **Core Pattern:** Hybrid marker-delimited `README.md` generation paired with shared per-package macros, single-source docs integration, and automated publish-safety checks.
> - **Related Standards:** OpenSSF OSPS Baseline `v2026.08.28` (`OSPS-DO-01`, `OSPS-DO-02`), Citation File Format `1.2.0`, GitHub Flavored Markdown, and PyPI/crates.io/npm renderers.

## Why READMEs Break Down Across Readers and Registries

In a study of 4,226 sections across 393 GitHub repositories ([Prana et al., 2019](https://arxiv.org/abs/1802.06997)), researchers observed that projects routinely explain *what* software does and *how* to run it, yet omit *why* it exists and what its maturity status is; adding explicit section headings measurably improved information discovery for 20 surveyed developers. Empirical analysis of npm repository badges ([Trockman et al., 2018](https://doi.org/10.1145/3180155.3180209)) similarly demonstrates that evaluators read status badges as rapid quality and maintenance signals alongside the [OpenSSF OSPS Baseline](https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-DO.yaml) requirements for user guides (`OSPS-DO-01.01`) and defect-reporting pointers (`OSPS-DO-02.01`).

Problems compound when the same `README.md` acts as a package landing page. GitHub builds an automatic outline, resolves relative paths against the checked-out commit ([About READMEs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes)), proxies external SVG badges through [Camo](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/about-anonymized-urls) so external hosts cannot track visitor IP addresses, and supports theme-aware `<picture>` elements and five GFM alert kinds ([GitHub formatting syntax](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax)). Package registries sanitize that same input very differently:

| Platform / Renderer | Parser & Sanitizer | Relative Links & Images | `<picture>` & `<source>` | Alerts & Diagrams |
| :--- | :--- | :--- | :--- | :--- |
| **GitHub** | GFM + Camo proxy | Resolved against branch or tag | Full `<picture>` + `<source>` | 5 alerts, Mermaid, and math |
| **PyPI** ([`readme_renderer` `46.0`](https://github.com/pypa/readme_renderer/releases/tag/46.0)) | `comrak` + `nh3` (`twine check --strict`) | **Never rewritten** (`#anchor` only) | Keeps `<picture>`, **strips `<source>`** | Semantic alerts; no Mermaid or math |
| **crates.io** ([`crates_io_markdown`](https://github.com/rust-lang/crates.io/blob/main/crates/crates_io_markdown/src/lib.rs)) | `comrak` + `ammonia` | Rewrites GitHub/GitLab/Bitbucket paths to `HEAD` | Keeps `<picture>` and `<source>` | Semantic alerts; no Mermaid rendering |
| **npm** ([package README docs](https://github.com/npm/documentation/blob/main/content/packages-and-modules/contributing-packages-to-the-registry/about-package-readme-files.mdx)) | GitHub REST Markdown API | Resolved from `package.json` `repository` | GitHub GFM support on publish | Matches GitHub API on publish |

Three recurring failure modes fall straight out of this matrix:

- **Broken registry links and images:** A relative link like `.github/CONTRIBUTING.md` works on GitHub, fails with a 404 on PyPI, and rewrites against `HEAD` on crates.io (breaking historical crate versions whenever repository files later move).
- **Theme-broken logos:** Because PyPI allows `<picture>` while stripping `<source>` and `srcset`, any dark-only fallback `<img>` inside `<picture>` disappears on PyPI's light background.
- **Branch-noisy build badges:** Default GitHub workflow badges reflect whichever branch or pull request ran most recently; pinning `?branch=main` ([workflow status badges](https://docs.github.com/en/actions/how-tos/monitor-workflows/add-a-status-badge)) keeps experimental feature failures from painting the landing page red.

## Designing a Maintainable README Architecture

Instead of choosing between brittle one-shot boilerplate and rigid locked generation, a hybrid README architecture splits one file cleanly by rate of change: deterministic metadata regions regenerate from live repository manifests, while narrative sections remain plain hand-written Markdown.

```mermaid
flowchart LR
    cfg["Config in readme.toml and agents.toml"] --> gen["Generator repo:gen and _readme.py"]
    manifests["Manifests, CITATION.cff and ROADMAP.md"] --> gen
    gen --> validate["Validate balanced markers and render 11 regions"]
    prose["Project prose and starter hello-agentic:demo"] --> validate
    validate --> splice["Splice derived regions into README.md"]
    gen --> macros["Shared package READMEs and docs install_tabs"]
    splice --> checks["Publish, budget, rumdl and lychee gates"]
    macros --> checks
```

### 1. Separating Derived Regions from Human Prose

A newly rendered `README.md` seeds balanced comment pairs (`<!-- >>> hello-agentic:<name> -->` and `<!-- <<< hello-agentic:<name> -->`) around volatile sections while leaving `## Overview`, `## Why Use ...?`, and `## Comparisons` outside the markers. Running `mise run repo:gen` invokes `_readme.py` (standard library only, so it runs before tool setup) to validate markers and replace only the content between pairs:

| Ownership Zone | Regions or Headings | Live Inputs | Behavior When Unset or Disabled |
| :--- | :--- | :--- | :--- |
| **Managed** | `header`, `badges`, `links`, `status` | `.config/readme.toml`, `.config/agents.toml`, workflows, `ROADMAP.md`, Discussions | Centered title or `<picture>`, compact badge rows, dynamic links |
| **Author + Demo** | `## Overview`, `<!-- >>> hello-agentic:demo -->`, `## Why Use`, `## Comparisons` | Hand-written prose + active primary runtime | `mise run hello-agentic:strip` removes starter `## Example`; omitted in `minimal` |
| **Managed** | `install`, `packages` | Root/crate/package/app manifests, `publish`, `primary`, `apps/desktop/` | Sorted primary-first; `packages` empty below 2 packages |
| **Managed** | `docs`, `contributing`, `support`, `license`, `citation` | `zensical.toml` (`llmstxt`), `examples/`, `.github/*`, `LICENSE`, `CITATION.cff` | Links only files/features present in the checkout |

To ensure truncated comments or accidental edits never corrupt `README.md` silently, `_validate_markers()` checks before splicing that every `hello-agentic:<name>` tag outside code fences is balanced, non-nested, and unique (allowing repeated removal markers only for `demo`). Meanwhile, `src/hello_agentic/selfhost.py` restricts its own region-skipping rule to actual comment lines so docstrings and regex definitions naming markers remain synchronized during template self-hosting.

### 2. First-Contact Flow, Headers, Badges, and Citations

Every structural detail optimizes for fast scanning and cross-platform correctness:

- **Immediate value plus runnable proof:** Non-minimal renders place a concrete `## Example` right below `## Overview` tailored to the repository's primary runtime—`python` (`uv run` CLI plus Sybil-tested snippet), `rust` (doctest linked via `include_str!` plus optional `cargo run`), or `web` (`mise run web:serve` and `web:build`). When a team replaces the starter with real documentation, `mise run hello-agentic:strip` deletes the `<!-- >>> hello-agentic:demo -->` block cleanly.
- **Accessible headers with light-safe logos:** Plain projects emit `<h1 align="center">`. When a light/dark logo pair (`logo_light`/`logo_dark`) is configured in `.config/readme.toml`, wrapping `<picture>` directly inside `<h1 align="center">` preserves an accessible level-one heading (satisfying Markdown rule `MD041` without duplicating title text visually), while configuration comments remind authors that PyPI falls back strictly to `logo_light`.
- **Semantic, size-aware badges and live links:** Badges organize into three rows—*package* (PyPI, crates.io, npm, or GitHub Release), *quality* (branch-pinned `?branch=main` workflow status, OpenSSF Scorecard, Best Practices, `Agent-ready`), and *community* (extensionless Apache 2.0 and REUSE compliance)—automatically collapsing onto a single row when three or fewer badges apply, and warning past `9` badges or `300` lines. Top navigation links automatically route `Roadmap` to `{docs}/project/roadmap/` or the `ROADMAP.md` blob URL whenever `ROADMAP.md` exists rather than always pointing to `/milestones`.
- **Single-source BibTeX parity:** Parsing [`CITATION.cff` `1.2.0`](https://github.com/citation-file-format/citation-file-format/blob/main/schema-guide.md) (both inline JSON objects and multi-line YAML) lets `citation()` emit `@software` with `version` and `doi`, or map `preferred-citation` types (`@article`, `@inproceedings`, `@book`, `@misc`) consistently with [GitHub's `ruby-cff` Citation widget](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-citation-files).

### 3. Multi-Package Workspaces and Docs Integration

Consistent with the primary-at-root workspace model, the primary package sits at `.` (`README.md`) while secondary packages, crates, and apps live in workspace directories (`packages/python/`, `crates/*`, `apps/*`, `notebooks/`). Because PyPI, crates.io, and npm display the README inside each published package folder rather than at the repository root, shared macros in `includes/package_readme.jinja` give published packages (`packages/python/`, non-root `rust` crates, `crates/cli`, `crates/python-ext`, `crates/wasm`) uniform registry badges, absolute `links.blob` back-links, docs pointers, and license notes. Private workspace and app folders (`packages/client/`, `apps/api/`, `apps/web/`, `apps/desktop/`, `notebooks/`) stay concise without misleading release badges.

To guarantee install snippets never drift between `README.md` and the documentation site, `docs/.scripts/macros.py` imports `_readme._channels()` directly at build time when generating Zensical `install_tabs()`.

### 4. Automated Safety Gates and Update Survival

Three mechanical checks enforce publish safety and prevent template-update regressions:

- **`core:readme` static checks (wired into `core:lint`):** Inspects every published README (`README.md` whenever root `pyproject.toml`, `Cargo.toml`, or a non-private `package.json` exists, plus `crates/*/README.md` and `packages/*/README.md`) to reject relative links, relative `<img>` `src` or comma-separated `srcset` candidates, `mermaid` fences, and `$$` math blocks; fails when root manifest taglines diverge; and warns past `300` lines or `9` badges.
- **Registry artifact verification:** `python:build` runs `twine check --strict` ([Twine `7.0.0`](https://github.com/pypa/twine/releases/tag/7.0.0)), `rust:build` asserts `README.md` is packed in `cargo package --list`, and `wasm:build` verifies `package/README.md` inside every npm `.tgz` tarball.
- **Drift and update protection:** CI enforces `mise run gen --check` so stale regions fail loudly, and integration tests (`tests/integration/test_update.py`) verify custom prose outside markers survives `copier update` untouched.

## Trade-Offs and Rejected Alternatives

| Approach | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Managed HTML-comment regions** *(this architecture)* | Stdlib-only; works uniformly across Python, Rust, npm, and Copier three-way merges | Visible HTML comment markers in raw Markdown; requires running `repo:gen` | Standardized multi-language templates and evolving repo suites |
| **[`hatch-fancy-pypi-readme`](https://github.com/hynek/hatch-fancy-pypi-readme/releases/tag/25.1.0)** | Rewrites relative links and slices sections cleanly for PyPI at wheel build time | Python/Hatch-only; GitHub README and PyPI description diverge | Pure-Python libraries committed to relative GitHub links |
| **[`cargo-rdme`](https://github.com/orium/cargo-rdme/releases/tag/v2.2.3)** | Generates crate READMEs straight from `rustdoc` `//!` comments and resolves intralinks | Rust-only; requires nightly Rust for resolving intralinks | Standalone Rust library crates driven by API docs |
| **[`cogapp`](https://pypi.org/project/cogapp/)** | Evaluates embedded Python scripts inside comment markers in any text file | Mixes executable Python into `README.md`; adds a tool dependency | Standalone repos generating ad-hoc CLI/table snippets |
| **[`standard-readme`](https://github.com/RichardLitt/standard-readme/blob/main/spec.md)** | Strict, predictable headings and `<120`-char tagline across many small repos | Rigid outline leaves little room for comparisons or custom product framing | Suites of uniform single-package libraries |
| **Root symlink to package README** | Single source file shared between repository root and primary registry | Windows symlink friction; cannot index multi-package workspaces | Single-package npm or Rust monorepos |

> [!WARNING]
> **When Not to Use Managed README Regions**
> For a standalone application or one-off repository that never accepts upstream template updates and publishes to no package registry, plain hand-written Markdown (guided by a one-time checklist like [Make a README](https://github.com/dguo/make-a-readme)) avoids marker comments and generator scripts entirely.

## Applying and Extending This Pattern

### Adopting Outside `markurtz/hello-agentic`

Any multi-package repository or project template can capture most of these benefits with three lightweight practices:

1. **Validate registry safety in lint:** Reject relative URLs (including every URL inside `srcset`), Mermaid fences, and math blocks in any shipped README before release, and run `twine check --strict` or tarball packaging checks in CI.
2. **Pin workflow badges and design light-safe `<picture>` fallbacks:** Append `?branch=main` to Actions status badges and test logos with `<source>` stripped so PyPI renders legibly.
3. **Derive citations and install blocks from manifests:** Parse `CITATION.cff` and package manifests instead of maintaining duplicated BibTeX and install snippets by hand.

### Using and Expanding Inside `markurtz/hello-agentic`

Maintainers customize derived README behavior without touching template code:

- **Configure inputs in `.config/readme.toml`:** Set `logo_light`/`logo_dark`, open OpenSSF Best Practices IDs, release status notes, publish targets, or custom `[[readme.extra_badges]]` rows, then run `mise run repo:gen` (`mise run gen` at repo root).
- **Replace the starter demo:** When you are ready to write product-specific examples, run `mise run hello-agentic:strip` (or edit `## Example` outside markers after stripping `hello-agentic:demo`)—subsequent `repo:gen` and `copier update` runs will leave your narrative completely untouched.
- **Extend managed regions cleanly:** Add new region keys to `REGIONS` and `render()` in `.config/mise/tasks/repo/_readme.py` (via `template/.config/mise/tasks/repo/_readme.py.jinja`), seed empty markers in `template/README.md.jinja`, and add unit assertions in `tests/unit/test_readme_standard.py`.

## See Also and References

- **Concept deep dives:** [Concepts Hub](../index.md) · [Anatomy of the Repository Structure](../architecture/repo-structure.md) · [Blocks, Not Forks: Declarative Composition](../architecture/blocks-and-composition.md) · [The Four-Tier File Ownership Model](../architecture/generated-and-owned-files.md) · [Designing `DEVELOPING.md`](developing.md) · [Designing `CONTRIBUTING.md`, Issue Forms, and PRs](contributing-and-pr-experience.md)
- **Additional external references:** [Shields.io](https://github.com/badges/shields/blob/master/README.md) · [`astral-sh/ruff` README](https://github.com/astral-sh/ruff/blob/main/README.md) · [`astral-sh/uv` README](https://github.com/astral-sh/uv/blob/main/README.md) · [`jdx/mise` README](https://github.com/jdx/mise/blob/main/README.md) · [`pydantic/pydantic` README](https://github.com/pydantic/pydantic/blob/main/README.md) · [`biomejs/biome` package README](https://github.com/biomejs/biome/blob/main/packages/%40biomejs/biome/README.md)
