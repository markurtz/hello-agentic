<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Parallel-Worker Handoff Protocol (Phase 3 Deep-Dive Docs)

This runbook defines the end-to-end contract for implementors (humans or coding agents) executing individual tasks (`T01`–`T45`) from the [Deep-Dive Documentation PRD](docs-deep-dives-prd.md) in parallel without stepping on each other's work.

## 1. Prerequisites & Required Reading

1. Set up the repo once per worktree: `mise trust && mise run setup`.
2. Read your assigned task row (`T01`–`T45`) in [docs-deep-dives-prd.md](docs-deep-dives-prd.md).
3. Read [`.config/docs/doc-template.md`](../.config/docs/doc-template.md) (authoring standard), [research/TEMPLATE.md](research/TEMPLATE.md) (research & reconciliation brief), and [AGENTS.md](../AGENTS.md) (repo boundaries and conventions).

## 2. The 4-Stage Per-Task Contract

Every active task executes four sequential stages. **Never skip Stage A or Stage B**, and **never begin Stage C or Stage D before Stage B is approved**.

### Stage A — Exhaustive Background Research

- Copy [research/TEMPLATE.md](research/TEMPLATE.md) to `plans/research/<nn>-<slug>.md` (for example, `T01` -> `plans/research/01-repo-structure.md`).
- Exhaustively research modern best practices, canonical specifications/RFCs, industry standards, common setups, and empirical evidence or incidents for the topic.
- **Primary Source Gate:** Verify every spec, CVE, benchmark, and incident directly against its primary URL. Never cite numbers, dates, or CVE IDs from memory.

### Stage B — Current Setup Audit & Reconciliation *(Hard Sign-Off Gate)*

- Inspect every relevant file in `template/`, `blocks/`, root configs, workflows, `.mise/tasks/`, and `tests/` (including inactive/optional block variants for `R+O` / `Blk` tasks).
- Fill out the Comparison Matrix and Reconciliation Decision in `plans/research/<nn>-<slug>.md`, proposing either **Adopt (Change System)** or **Keep (Document Rationale)** for each gap.
- **STOP and hand off Stage B for approval.** Wait for maintainer/coordinator sign-off before making any system changes or writing the final doc.

### Stage C — System Standardization *(Only When Stage B Approves Changes)*

- Edit template and block sources (`template/`, `blocks/`, `includes/`, `extensions/`) first — never edit self-hosted generated copies directly.
- Propagate changes with `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`.
- Verify `mise run check`, `mise run self --check`, and `mise run test-int` pass before moving to Stage D.
- If Stage B approves the current setup as-is, mark Stage C `N/A` and move directly to Stage D.

### Stage D — Author & Verify the Concept Doc

- Copy [`.config/docs/doc-template.md`](../.config/docs/doc-template.md) to `docs/concepts/<group>/<slug>.md` and apply its `technical` profile (remember: beats and word-count ranges are flexible guidelines, not rigid quotas).
- Ground every architectural claim in the reconciled standard from Stages B–C, link selectively inline to verified Stage A primary sources (descriptive anchor text, no duplicate target URLs per page), and close with a concise "See Also & References" section.
- **Portable Markdown rules:**
  - Zero generator-only syntax (`!!!`, `???`, `===`, `# (N)!`). Use GFM alerts (`> [!NOTE]`, `> [!WARNING]`), plain blockquotes, or tables where helpful.
  - Prefer custom exported SVG/PNG visuals (`docs/assets/concepts/<slug>/`) or tables; if using Mermaid as a fallback, restrict to core `flowchart LR` with plain quoted labels (`id["Plain Text"]`) and `-->` edges (no `<br/>`, parentheses, `&`, or quoted pipe labels).
  - Strip every `<!-- TEMPLATE:* -->` comment (`core:lint` fails on any remaining marker under `docs/**/*.md`).
  - Keep the two-line Apache-2.0 SPDX header and matching YAML `title` / `description` frontmatter.
  - Guard illustrative Python snippets with `<!-- skip: next -->` if they are not meant to execute under Sybil.
  - Frame the narrative so it works cleanly both for repo evaluators and as standalone engineering blog source material.

## 3. Parallel Isolation & Shared-File Merge Rules

To avoid merge conflicts and snapshot collisions when multiple implementors run concurrently, separate **worker-owned files** from **shared integration files**:

| Ownership | Paths | Parallel Rule |
| :--- | :--- | :--- |
| **Worker-owned** *(zero conflict)* | `plans/research/<nn>-<slug>.md`, `docs/concepts/<group>/<slug>.md`, `docs/assets/concepts/<slug>/*` | Safe to author freely in parallel across isolated branches or git worktrees. |
| **Shared site index files** | `zensical.toml` (`nav`), `docs/concepts/index.md`, `.config/vale/styles/config/vocabularies/Project/accept.txt`, `plans/docs-deep-dives-prd.md` | Keep edits minimal (1 line per file) and rebase right before merge — or leave shared-file snippets in your handoff summary for the coordinator to integrate. |
| **Shared generator & snapshot files** *(Stage C only)* | `template/**`, `blocks/**`, `tests/snapshots/**`, self-hosted root files, `llms.txt`, `llms-full.txt` | Land Stage C system changes in dedicated, sequentially rebased PRs so `mise run self` and `mise run snapshots` never race across workers. |

**Recommended parallel cadence:**

1. **Fan out Stages A + B freely** across any number of workers (each touches only `plans/research/<nn>-<slug>.md` — zero conflict).
2. **Batch Stage B reviews** with the maintainer, then **sequence any Stage C system PRs** cleanly on `main`.
3. **Fan out Stage D authoring** once each topic's Stage B/C is settled; note that adding nested `docs/concepts/*/*.md` pages does **not** touch `llms.txt` or `llms-full.txt` (`Concepts = ["concepts/index.md"]`).

## 4. Verification Checklist (Definition of Done)

Run and confirm every applicable check before opening a PR or returning control to the coordinator:

```bash
mise run format
mise run check            # format --check, core:lint (incl. reuse & C7 guard), python:lint, types, unit tests, gen --check
mise run docs:links       # strict Zensical build + offline lychee across site/
mise run docs:prose       # Vale prose check — target 0 errors (add valid domain terms to accept.txt)
```

If **Stage C** modified `template/`, `blocks/`, `includes/`, or `extensions/`, also run:

```bash
mise run self --check
mise run test-int
```

Before hand-back, verify:

- [ ] Stage A primary URLs were fetched and checked (zero memory citations).
- [ ] Stage B reconciliation sign-off is recorded in `plans/research/<nn>-<slug>.md`.
- [ ] All `<!-- TEMPLATE:* -->` markers are stripped from `docs/concepts/<group>/<slug>.md`.
- [ ] Every commit ends with `Assisted-by: <Tool>:<model-id>` (never `Co-authored-by:` for an AI tool, never `Signed-off-by:`), and the PR includes the filled "Agent Work" section (commands run, results, files touched, open questions).
- [ ] Respect all [AGENTS.md](../AGENTS.md) boundaries: never push to `main`, merge PRs, create tags, weaken checks, or edit maintainer-protected files without explicit approval.
