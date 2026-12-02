---
title: "Generator Lifecycle, Migrations, and Self-Hosting"
description: "How a repository template stays updatable from day-zero scaffolding through schema migrations, brownfield adoption, and self-hosting."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Generator Lifecycle, Migrations, and Self-Hosting

Most repository templates optimize only for day-zero creation: they render a folder once and walk away. Within weeks, CI workflows age out, linters change configuration schemas, and every generated repository becomes a bespoke fork that maintainers must patch by hand. Treating a template as a **continuous lifecycle engine** closes that loop across creation, three-way updates, versioned migrations, brownfield adoption, and self-hosting.

- **Reconcile upstream fixes via Git three-way merges:** Recording prompt answers alongside the template commit lets future updates diff old against new renders and preserve local edits instead of overwriting them.
- **Keep extensions phase-aware and migrations dependency-free:** Guarding template hooks by execution phase and writing updates with standard-library Python lets templates run inside isolated runners and automated dependency bots.
- **Verify every render path through overlay self-hosting:** Generating the template repository from its own template turns everyday maintenance into a continuous end-to-end integration test.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Engineers building internal platform templates, maintainers designing multi-project scaffolding, and contributors working on `markurtz/hello-agentic`.
> - **Core Pattern:** [Copier](https://github.com/copier-org/copier/releases/tag/v9.19.1) three-way updates, phase-gated context hooks, standard-library version migrations, non-destructive brownfield adoption, and overlay-based self-hosting.
> - **Related Architecture:** Builds on [Declarative Block Composition](blocks-and-composition.md) and [The Four-Tier File Ownership Model](generated-and-owned-files.md).

## Why One-Shot Scaffolding Fails Day-Two Operations

Static starters break as soon as an engineering organization owns more than a handful of repositories:

- **One-shot generators sever upstream history:** Copying a starter repository or running a one-way scaffolder such as [Cookiecutter](https://github.com/cookiecutter/cookiecutter/releases/tag/v2.7.1) leaves downstream teams with zero record of which template revision created a file. Security fixes, workflow hardening, and tool pin upgrades must be ported manually repository by repository, while wrapper tools such as [Cruft](https://github.com/cruft/cruft/releases/tag/2.16.0) (`2.16.0`) lag behind native update engines.
- **Destructive overwrites erase team customizations:** Pure synthesis frameworks maintain control by locking generated files against human edits and regenerating them cleanly on every run, which frustrates teams whenever a project legitimately needs custom CI steps, dependencies, or repository docs.
- **Hidden coupling breaks automated updates:** Templates that import heavyweight third-party dependencies inside hooks, skip explicit commit tags, or hardcode shorthand slugs instead of canonical URLs fail silently when run inside headless CI environments and automated bot updates.

## How the Continuous Template Lifecycle Works

A durable template treats generation not as a single file copy, but as an ongoing state machine spanning five connected stages:

```mermaid
flowchart LR
    copy["Provision and Lock"] --> answers["Answers Baseline"]
    answers --> update["Three-Way Update"]
    update --> migrate["Stdlib Migrations"]
    migrate --> answers
    legacy["Existing Repository"] --> adopt["Non-Destructive Adopt"]
    adopt --> answers
    source["Template Source"] --> self["Self-Hosted Dogfooding"]
    self --> source
```

In `markurtz/hello-agentic`, every stage obeys clear ownership boundaries and isolates template logic from downstream runtime dependencies.

### 1. Provisioning, Dynamic Answers, and Strict Contexts

Every generated project records both *what the user chose* and *which revision rendered it* inside `.copier-answers.yml`. Placing the answers template under `template/{% raw %}{{ _copier_conf.answers_file }}{% endraw %}.jinja` at the template root follows [Copier's configuration contract](https://copier.readthedocs.io/en/stable/configuring/) so teams can rename answers files or compose multiple templates without collisions.

- **Clean separation between scaffolding and lockfiles:** Rendering stays offline and fast because post-render tasks generate lockfiles (`uv lock`, `cargo generate-lockfile`, `pnpm install --lockfile-only`, `mise lock`) after template copy completes, followed by regeneration of derived metadata so attribution files match concrete lockfile versions.
- **Fail fast on missing variables:** Configuring `_envops` with `jinja2.StrictUndefined` (paired with [Jinja2](https://github.com/pallets/jinja/releases/tag/3.1.6)) catches typos, missing question defaults, and stale variable names at render time rather than silently emitting blank values into shell scripts or YAML configs.
- **Treat answers files as machine-owned baselines:** As documented in [Copier's update guide](https://copier.readthedocs.io/en/stable/updating/), editing `.copier-answers.yml` by hand corrupts the three-way merge ancestor; legitimate answer changes happen through explicit updates (`copier update --defaults --data ...` or `--vcs-ref :current:`).

### 2. Phase-Aware, Self-Contained Extensions

Complex templates often compute derived mappings—such as topological block order and folder layouts—that exceed plain Jinja expressions. Using [`copier-template-extensions`](https://raw.githubusercontent.com/copier-org/copier-template-extensions/main/README.md) keeps small Python `ContextHook` classes and Jinja filter modules right inside the generator repository (`extensions/`) rather than requiring users to pre-install a separate PyPI package.

- **Guard hooks with `_copier_phase`:** Copier invokes context hooks across multiple lifecycle phases—prompting, rendering, post-render tasks, and migrations—and potentially once per file. Checking `_copier_phase` early so expensive computation runs only during `"render"` (alongside module-level caching) keeps prompt responsiveness high and avoids redundant work during migrations.
- **Mutate context in place and stay portable:** Updating the passed context dictionary in place without returning a new mapping satisfies modern `copier-template-extensions` behavior while keeping each extension module self-contained with only Python standard-library imports and sibling helpers.
- **Respect the trust boundary:** Templates that execute custom extensions, tasks, or migrations require `--trust`. Enforcing `_min_copier_version` above patched releases guards against known traversal and symlink issues ([`GHSA-85v3-4m8g-hrh6`](https://github.com/copier-org/copier/security/advisories/GHSA-85v3-4m8g-hrh6) and [`GHSA-rg63-g45r-jc58`](https://github.com/copier-org/copier/security/advisories/GHSA-rg63-g45r-jc58)) whenever templates run on developer laptops or CI runners.

### 3. Version-Gated Stdlib Migrations and Merge Hygiene

Three-way merges update files that changed in the template, yet structural changes—renaming directories, retiring obsolete config files, or bumping minimum tool pins without overwriting newer project overrides—require imperative logic.

- **Use `version:` and `command:` with `{% raw %}{{ _copier_python }}{% endraw %}`:** Modern `_migrations` declare an explicit [PEP 440](https://peps.python.org/pep-0440/) `version:` and invoke a repository script via `{% raw %}{{ _copier_python }}{% endraw %}` so each step executes automatically if and only if an update crosses that version threshold (`new >= declared > old`).
- **Write migrations strictly with Python's standard library:** During `copier update` or automated bot runs, the generator package itself (`hello_agentic`) is not installed inside Copier's ephemeral environment. Keeping migration helpers self-contained under `src/hello_agentic/migrations/` using only `pathlib`, `re`, and `json` guarantees scripts work under bare Python (`python -I`) anywhere.
- **Make inline conflicts and automated bots safe by default:** Inline conflict markers keep `copier update` interactive and lossless even when local edits clash with template changes, but Copier intentionally leaves Git outside a real merge state. Enabling `args: [--assume-in-merge]` on pre-commit's conflict hook catches leftover `<<<<<<<` markers reliably. For automated updates through [Renovate's Copier manager](https://raw.githubusercontent.com/renovatebot/renovate/main/lib/modules/manager/copier/readme.md), recording canonical HTTPS URLs (validated by Renovate's [schema rules](https://raw.githubusercontent.com/renovatebot/renovate/main/lib/modules/manager/copier/schema.ts)) and executing with self-hosted script permissions ensures PRs apply template migrations end to end.

### 4. Non-Destructive Brownfield Adoption

Existing projects need an on-ramp into Copier management without risking automated rewrites of hand-crafted source code. A separate `adopt` workflow bridges brownfield repositories cleanly:

1. **Infer answers safely from disk:** Inspect manifests (`pyproject.toml`, `Cargo.toml`, `package.json`), git remotes, and CI workflows to prefill `.copier-answers.yml` inputs and render a clean comparison tree in a scratch directory.
2. **Automate structural cleanup and surface diffs as `.rej` patches:** Execute safe layout moves, add missing standard files, and emit unified `.rej` patch files beside conflicting root configs so maintainers review overlapping rules deliberately.
3. **Report source code findings without AST codemods:** Static AST inspection lists legacy imports or logger calls inside a checklist PR body without rewriting application modules automatically, eliminating third-party parser dependencies and silent behavior changes in user code.

Once `.copier-answers.yml` lands on the adoption branch, the repository transitions directly to standard incremental updates.

### 5. Lossless Self-Hosting Through Overlays and Seeds

Maintaining a template repository separately from the infrastructure it stamps out invites "do as I say, not as I do" drift. **Self-hosting** renders the generator's own template into a scratch directory, rewrites managed notices to point back to the template source, and synchronizes managed files into the generator repository itself:

- **Overlays tailor the generator's own exceptions:** A small declarative table adjusts specific generated files where the generator differs from downstream projects—extending ignores, disabling unnecessary release tasks, or setting deeper Git fetch history (`fetch-depth: 0`) so lifecycle tests in CI can read every version tag cleanly (a requirement highlighted in [Copier's FAQ](https://copier.readthedocs.io/en/stable/faq/)).
- **Seed-once files and dynamic regions preserve human prose:** Project-owned files write only when missing, while managed headers and anchored regions survive template rewrites untouched.
- **Orphan sweeps prevent stale artifact accumulation:** When a managed workflow or config is renamed or retired in the template, scanning managed directories for previously stamped notice headers flags and cleans up orphaned files automatically during `self --check` and `self` without touching project-owned files.

## Trade-Offs, Rejected Alternatives, and Scope Boundaries

| Design Decision | Chosen Pattern | Alternative | Trade-Off and Rationale |
| :--- | :--- | :--- | :--- |
| **Update engine** | Copier three-way Git merge | Cookiecutter or Cruft patches | Copier integrates versioned migrations, answers state, and inline conflict handling natively without wrapper patch drifts. |
| **Config ownership** | Human-editable files + `.rej` diffs | Synthesized read-only files ([Projen](https://github.com/projen/projen)) | Trades stricter lock-out guarantees for practical human editing in Python, Rust, and web projects without requiring a synthesis runtime. |
| **Extension packaging** | Self-contained `extensions/` folder | External PyPI extension package | Avoids separate package release coordination at the cost of enforcing stdlib/isolated imports and `--trust`. |
| **Brownfield source upgrades** | Read-only AST report checklist | Automated AST refactoring ([Nx](https://github.com/nrwl/nx) or codemods) | Keeps adoption predictable and zero-risk for application code; maintainers port reported framework calls manually. |
| **Repository auditing** | Template-native `self --check` + tasks | Plugin validators ([`sp-repo-review`](https://raw.githubusercontent.com/scientific-python/repo-review/main/README.md)) | Ties checks directly to live rendered output instead of maintaining duplicate rule plugins, assuming Copier remains the source of truth. |

> [!WARNING]
> **When Not to Use This Pattern**
>
> Skip self-hosting overlays, multi-phase hooks, and migration runners if your template targets a single ecosystem with rare structural changes, or if downstream teams expect immutable generated configs compiled by a central CLI (where read-only programmatic synthesis removes drift entirely).

## Applying and Extending Lifecycle Management

### Reusing These Principles in Other Templates

Teams designing internal platform templates can adopt the architecture incrementally with five lightweight practices:

- **Make day zero reproducible:** Put `{% raw %}{{ _copier_conf.answers_file }}{% endraw %}.jinja` at template root, set `jinja2.StrictUndefined`, and defer lockfile resolution to post-render initialization scripts.
- **Keep migrations runnable anywhere:** Trigger upgrades on PEP 440 tags using `{% raw %}{{ _copier_python }}{% endraw %}` and standard-library-only scripts so bare CI runners and bots succeed without extra installs.
- **Pair conflict markers with commit hooks:** Configure `check-merge-conflict --assume-in-merge` alongside inline conflicts so half-resolved updates never enter `main`.
- **Keep brownfield onboarding honest:** Emit `.rej` diffs and report-only checklists rather than risky whole-file overwrites or implicit code rewrites.
- **Exercise full upgrade paths in CI:** Test tagged releases across versions (`vX.Y.Z` to head) with full Git history (`fetch-depth: 0`) rather than testing only fresh day-zero copies.

### Working Inside `markurtz/hello-agentic`

Contributors and maintainers manage the full lifecycle using standard `mise` tasks and guides:

- **Initialize or update repositories:** Follow [Handling Template Updates](../../guides/updates.md), [Adopting an Existing Repository](../../getting-started/adopting.md), and [Troubleshooting](../../guides/troubleshooting.md) for day-two upgrades, block switches, and adoption workflows.
- **Keep the generator aligned:** Edit files inside `template/`, `blocks/`, `extensions/`, or `src/hello_agentic/`, run `mise run self` and `mise run snapshots` to propagate rendered outputs, and verify end-to-end upgrade paths with `mise run test-renders -k lifecycle`.

## See Also and References

- **Architecture and guides:** [Anatomy of the Repository Structure](repo-structure.md) · [Declarative Block Composition](blocks-and-composition.md) · [Four-Tier File Ownership Model](generated-and-owned-files.md) · [Handling Template Updates](../../guides/updates.md)
- **External specifications:** [Copier Documentation](https://copier.readthedocs.io/en/stable/creating/) · [`copier-template-extensions`](https://github.com/copier-org/copier-template-extensions)
