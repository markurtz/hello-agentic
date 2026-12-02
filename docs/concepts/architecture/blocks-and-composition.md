---
title: "Blocks, Not Forks: Declarative Composition"
description: "Why markurtz/hello-agentic composes repositories from declarative block manifests, thin Jinja shells, and derived plumbing instead of per-stack template forks."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Blocks, Not Forks: Declarative Composition

Multi-stack project templates almost always fail in one of two ways: teams fork separate starter repositories for Python, Rust, web, and containers until CI workflows drift apart, or they pack every option into one monolithic template whose inline conditionals collapse after three stacks. **Declarative block composition** offers a third pattern: declare each language, tool, and application surface once as a **block** with a self-describing manifest, compose shared files through thin template shells, and derive repository plumbing from one resolved build contract.

- **Declare capabilities once, derive automation everywhere:** One canonical capability name drives task namespaces, CI filters, PR labels, ownership rules, and commit scopes, while decoupling logical capability names from physical directories.
- **Separate build prerequisites from code usage:** Distinguishing structural dependencies, optional code imports, and shared infrastructure keeps topological ordering deterministic without forcing unrelated stacks together.
- **Compose plain text safely to stay reversible:** Pairing thin template shells with typed formatting helpers and full-render parse tests keeps rendered files idiomatic, hand-editable, and easy to update later via three-way Git merges.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Engineers designing reusable project templates, platform teams standardizing polyglot repositories, and adopters evaluating or extending `markurtz/hello-agentic`.
> - **Core Pattern:** Declarative capability manifests, thin Jinja template shells, and derived repository automation backed by reversible template updates.
> - **Key Tooling:** [Copier `v9.19.1`](https://github.com/copier-org/copier/releases/tag/v9.19.1), [`copier-template-extensions` `0.3.4`](https://github.com/copier-org/copier/releases/tag/v0.3.4), [Jinja2 `3.1.6`](https://github.com/pallets/jinja/releases/tag/3.1.6), and `mise`.

## Why Template Forks and Conditional Monoliths Break Down

Most repository scaffolding ecosystems converge on either fork-based starters or inline conditional monoliths, and both break down as soon as a team supports multiple languages and strict CI controls:

- **Template forks rot immediately:** GitHub template repositories such as [`fastapi/full-stack-fastapi-template`](https://github.com/fastapi/full-stack-fastapi-template/blob/master/README.md) optimize for zero abstraction on day one ("Use this template"), and [Cookiecutter](https://github.com/cookiecutter/cookiecutter/releases/tag/v2.7.1) treats generation as a one-shot copy. Downstream teams must adopt the fixed stack or delete parts by hand, losing any clean way to pull upstream CI or security fixes. Update wrappers such as [`cruft`](https://github.com/cruft/cruft/releases/tag/2.16.0) (`2.16.0`, released December 2024 with no releases in the past year) have lagged behind Copier's native update model.
- **Inline `if/elif` monoliths do not scale:** Single-ecosystem templates such as [`scientific-python/cookie`](https://github.com/scientific-python/cookie/blob/main/copier.yml) and [`pawamoy/copier-uv`](https://github.com/pawamoy/copier-uv/blob/main/copier.yml) show how effective Copier is for Python libraries, yet putting every option directly inside shared files leads to deeply nested branches in manifests, workflows, and task runners. Repeating those branches across a dozen stacks causes silent drift between tasks, labels, and CI triggers.
- **Raw text templating fails silently on structured config:** As documented by [`carvel-dev/ytt`](https://github.com/carvel-dev/ytt/blob/develop/README.md), composing YAML, TOML, or JSON as raw text invites broken indentation, trailing-whitespace errors, and unescaped strings unless serialization helpers and syntax checks guard the output.
- **Template engines and CI filters are supply-chain boundaries:** Between August 2025 and October 2026, Copier published 15 security advisories covering `_subdirectory` traversal ([`CVE-2026-34726`](https://github.com/copier-org/copier/security/advisories/GHSA-85v3-4m8g-hrh6)), symlink escapes in Jinja includes ([`GHSA-rg63-g45r-jc58`](https://github.com/copier-org/copier/security/advisories/GHSA-rg63-g45r-jc58)), and Git argument injection ([`GHSA-g3fv-fhjg-54xh`](https://github.com/copier-org/copier/security/advisories/GHSA-g3fv-fhjg-54xh)), while the March 2025 compromise of `tj-actions/changed-files` ([`CVE-2025-30066`](https://github.com/advisories/GHSA-mrrh-fwg8-r2c3)) leaked secrets across more than 23,000 repositories via mutable action tags. Modular composition stays safe only when templates require explicit `--trust`, enforce minimum engine versions above patched releases, and lock CI filter actions by full commit SHA.

## How Declarative Block Composition Works

Instead of burying feature logic inside every template file or splitting stacks into separate repositories that fight over shared root files, declarative composition separates **what a capability is** from **where its pieces splice** and **what automation derives from it**:

```mermaid
flowchart LR
    manifests["Capability Manifests"] --> resolver["DAG Resolver and Context"]
    resolver --> shells["Thin Template Shells"]
    resolver --> resolved["Resolved Manifest"]
    shells --> repo["Rendered Repository"]
    resolved --> gen["Derived Plumbing Generator"]
    gen --> automation["CI Filters Labels Owners Scopes"]
    day2["Day-Two Add or Remove"] --> resolver
```

In `markurtz/hello-agentic`, those three layers map to declarative manifests under `blocks/`, thin Jinja shells under `template/`, and generated repository automation under `mise run gen`.

### 1. Self-Describing Manifests and a Typed Dependency Graph

Rather than hardcoding dependencies inside prompts or scripts, each stack declares its metadata contract once in `blocks/<block>/block.toml`, adapting the declarative DAG philosophy of [Dev Container Features](https://github.com/devcontainers/spec/blob/main/docs/specs/devcontainer-features.md) to full-repository generation:

- **Strict validation on load:** `extensions/blocks.py` parses every manifest with Python's stdlib `tomllib` (staying on TOML 1.0.0 syntax compatible with Python 3.11+ even after [`TOML 1.1.0`](https://github.com/toml-lang/toml/releases/tag/1.1.0)) and rejects unknown keys, mismatched names, invalid types, and dependency cycles before any file renders.
- **Structural prerequisites (`requires`) vs. code usage (`uses`):** Hard prerequisites (`requires`) resolve in deterministic topological order so foundational layers set up first, while code or packaging edges (`uses`) record cross-stack relationships—such as a web app importing a WASM module or typed API client—without forcing two blocks into the same mandatory build dependency.
- **Hidden workspace infrastructure (`internal`):** Shared runtime glue (such as the `node` block owning root `pnpm` workspace config) sets `internal = true` so it never clutters interactive selection prompts and turns on automatically whenever an enabled block requires it.
- **Root vs. workspace layout overrides (`[root]`):** Capabilities that can serve as a repository's primary stack (`python`, `rust`, `web`) declare their secondary workspace paths at top level and root-anchored `paths` and `ignore` overrides under `[root]`, keeping one manifest accurate across every repository size and primary language.

### 2. Thin Template Shells and Format-Safe Text Composition

Because Copier renders only its configured template root (`template/`), files owned exclusively by one block live in `template/` behind conditional filenames. Shared root files—task configuration, `.gitignore`, environment examples, and workflows—stay thin Jinja shells that iterate over the resolved `enabled_blocks` list and include each block's fragment if present:

```jinja
{% raw %}{% for b in enabled_blocks %}
{% set fragment %}{% include 'blocks/' ~ b ~ '/mise.toml.jinja' ignore missing %}{% endset %}
{% if fragment | trim %}
{{ fragment | trim }}
{% endif %}
{% endfor %}{% endraw %}
```

To overcome the structural fragility of text templating without locking generated files against human edits, `extensions/fmt.py` supplies format-aware Jinja serialization helpers (`toml_value`, `indent_block`, `json_doc`, `yaml_list`, `job_ids`), and full-render integration tests parse every generated TOML, YAML, JSON, and workflow file across template variants. In the CI workflow shell, `job_ids` dynamically gathers rendered job identifiers per stage so the final status gate automatically covers whatever blocks a repository enables.

### 3. Unified Logical Identity with Decoupled Physical Paths

A single block name ties together both developer workflows and repository automation so lists never drift out of sync:

- **One resolved contract for derived plumbing:** At render time, enabled blocks and effective paths resolve into `.config/blocks.toml`. Running `mise run gen` reads that single file to generate `CODEOWNERS`, PR path labels ([`actions/labeler`](https://github.com/actions/labeler/releases/tag/v7.0.0)), `.github/filters.yml`, dependency updater config (`.github/renovate.json5` or `.github/dependabot.yml` when enabled), repository settings labels, secrets docs, and `.gitignore` sections.
- **Consistent commit scopes and architecture maps:** Conventional Commit scopes in [`amannn/action-semantic-pull-request`](https://github.com/amannn/action-semantic-pull-request/releases/tag/v6.1.3) derive straight from enabled blocks, and contributor docs generate package-relationship diagrams directly from `uses` edges.
- **Single-owner CI path filtering:** Computing transitive `requires` path closures once into `.github/filters.yml` (for SHA-pinned [`dorny/paths-filter`](https://github.com/dorny/paths-filter/releases/tag/v4.0.3)) lets per-block workflow fragments avoid repeating upstream prerequisites, declaring only their own block plus non-structural `uses` or cross-block triggers.
- **Decoupled directory resolution (`block_folders`):** Unified logical naming does not require rigid folder layouts. Infrastructure blocks (`core`, `oci`, `node`) stay at the repository root while code blocks resolve dynamically through `block_folders` depending on template size and `primary` choice (for example, `.` when serving as the repository's primary language vs. `crates/core` or `packages/python` as a secondary workspace package).

### 4. Reversible Day-Two Lifecycle and Clear File Ownership

Modular composition only fulfills its promise if teams can change their mind after day zero without losing local customizations:

- **Incremental block changes via three-way merge:** Running `mise run hello-agentic:blocks --add <block>` or `--remove <block>` invokes [`copier update`](https://github.com/copier-org/copier/blob/v9.19.1/docs/updating.md) against the repository's current template tag (`--vcs-ref :current:`), merges template additions or removals cleanly with local edits via Git, and regenerates derived plumbing with strict exit-code propagation.
- **Transparent ownership boundaries for tool pins:** Per-block tool pin files in `template/.config/mise/conf.d/` remain explicit conditional files inside `_skip_if_exists` rather than a dynamic `{% raw %}{% yield %}{% endraw %}` loop so downstream teams see clean, predictable diffs while dependency bots own version updates after initial creation.

### 5. Executable Fallback Metadata

Templates that ship fast-moving pre-1.0 tools often maintain fallback alternatives in case a tool breaks on a target platform. Declaring those fallbacks once in structured `[[swap]]` manifest metadata—rather than leaving dead comments or separate CI matrices—lets scheduled weekly workflows exercise every fallback directly through standard `<block>:<verb>` tasks, keeping fallback paths verified rather than forgotten.

## Trade-Offs, Rejected Alternatives, and Scope Boundaries

| Pattern | Strongest Advantage | Why Rejected Here |
| :--- | :--- | :--- |
| **Programmatic synthesis ([`projen`](https://github.com/projen/projen/blob/main/src/component.ts))** | Typed component graph (`ObjectFile`, `JsonPatch`, `deepMerge`) merges shared JSON/YAML structurally with zero text-formatting bugs. | Generated files are locked against hand edits, and synthesis requires a Node/TypeScript runtime even in pure-Python or pure-Rust repos. |
| **Virtual `Tree` and AST codemods ([`Nx`](https://github.com/nrwl/nx/blob/master/nx.json))** | `@nx/devkit` performs AST-safe edits on existing codebases and pairs with `namedInputs` build caching. | Couples repositories to a JS/TS toolchain and adds heavy generator complexity for small or single-language templates. |
| **Structural config tools (`ytt`, [`CUE`](https://github.com/cue-lang/cue/releases/tag/v0.18.0), [`flake-parts`](https://github.com/hercules-ci/flake-parts/blob/main/README.md))** | Format-native overlays and type unification prevent indentation or schema errors at evaluation time. | Limited to structured config formats (YAML, JSON, Nix); cannot compose shell scripts, Markdown, Python, and Rust uniformly without a second engine. |
| **Layered independent Copier templates (`_external_data`)** | Each stack template ships on an independent release cycle with isolated ownership (documented in [Copier configuration](https://github.com/copier-org/copier/blob/v9.19.1/docs/configuring.md)). | Overlapping root files (`config.toml`, `ci.yml`, `.gitignore`) overwrite or conflict across layers, and cross-template DAG checks break down. |
| **Enterprise IDP platforms ([`Backstage`](https://github.com/backstage/backstage/releases/tag/v1.57.1))** | Central software catalog, RBAC, and org-wide cloud resource provisioning. | Requires operating a persistent web service and still relies on an underlying file renderer for repository contents. |

> [!WARNING]
> **When Not to Use This Pattern**
>
> Skip declarative multi-block machinery if you maintain a single-language template with one or two small switches (inline conditionals plus a single template directory are simpler), or if your organization forbids hand-editing generated config files altogether (where programmatic synthesis such as `projen` prevents drift structurally).

## Applying and Extending Declarative Composition

### Adopting This Pattern in Other Systems

You can lift the core architecture into any multi-stack generator or internal platform template with four rules:

- **One schema-validated manifest per capability:** Keep names, prerequisite DAG edges (`requires`), optional usage edges (`uses`), and physical path mappings in one place checked at load time.
- **Thin shells plus format helpers:** Let shared files iterate enabled capabilities and splice fragments through typed serializers rather than embedding conditionals inside application files.
- **Generate downstream plumbing from the resolved list:** Drive CI filters, ownership files, labels, and bots from one resolved build contract instead of hand-maintaining parallel capability lists.
- **Test syntax and day-two mutations together:** Parse every rendered config format in CI and exercise adding and removing capabilities via three-way updates, not just fresh renders.

### Using and Extending Blocks Inside `markurtz/hello-agentic`

Downstream adopters switch stacks on existing repositories with `mise run hello-agentic:blocks`, while template contributors registering a new capability follow the step-by-step checklist in [Adding a Block](../../guides/adding-a-block.md). Four continuous verification layers uphold these guarantees across changes:

- **Manifest and DAG validation:** Checks schema allowlists, types, `[[swap]]` and `[root]` fields, and cycle freedom at load time.
- **Rendered syntax and task parity:** Parses every generated config and workflow file across template sizes and verifies every declared verb and tool-pin file exists when enabled.
- **CI filter and fallback parity:** Enforces single-owner CI path triggers (`filters.yml` for `requires`, fragment conditions for `uses`) and 1:1 coverage between `[[swap]]` manifests and weekly CI runs.
- **End-to-end day-two lifecycle:** Exercises adding and removing blocks on rendered repositories with zero merge conflicts and passing checks.

## See Also and References

- **Repository guides and reference:** [How Blocks Compose](../../guides/blocks.md) · [Block Catalog](../../reference/blocks.md) · [Anatomy of the Repository Structure](repo-structure.md) · [The Four-Tier File Ownership Model](generated-and-owned-files.md)
- **External specifications and tooling:** [Copier FAQ](https://github.com/copier-org/copier/blob/v9.19.1/docs/faq.md) · [`mise` `v2026.11.14`](https://github.com/jdx/mise/releases/tag/v2026.11.14)
