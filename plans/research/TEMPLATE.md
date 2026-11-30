<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

<!-- TEMPLATE:research_brief
instructions:
  - Copy this file to `plans/research/<nn>-<slug>.md` (e.g., `plans/research/01-repo-structure.md`).
  - Complete Stage A and Stage B in full, then STOP at the Stage B Reconciliation Decision gate for maintainer/coordinator sign-off before running Stage C or Stage D.
  - Verify every spec, RFC, CVE, incident, and benchmark against its live primary URL (never cite from memory).
  - Delete this comment block when filling in a concrete task brief.
-->

# Research & Reconciliation Brief: `<TNN>` — `<Topic Title>`

- **Task ID:** `<TNN>` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/<group>/<slug>.md`
- **Priority / Scope:** `<P0-P4>` · `<R+B | R+O | Gen | Blk>`
- **Current Stage:** `Research` *(update through `Research` -> `Reconcile` -> `Standardize` -> `Authoring` -> `Done`)*
- **Implementor:** `<name or agent>`
- **Reviewer / Decision Sign-Off:** `<pending>`

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Summarize current (modern) engineering consensus, core concepts, and why teams converge on these patterns.

- **Practice 1:** `<concise statement supported by inline primary link>`
- **Practice 2:** `<concise statement supported by inline primary link>`
- **Practice 3:** `<concise statement supported by inline primary link>`

### Authoritative Specifications, Standards & Frameworks

List canonical specs, RFCs, governance/security baselines, or official framework docs that govern this domain.

- **[Standard / Spec Name](https://example.com):** `<what it specifies and how it applies>`

### Common Production Setups & Trade-Off Patterns

Compare the major approaches used across modern repositories and production ecosystems (e.g., ecosystems, tools, architecture patterns, and where each breaks down).

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| `<Approach A>` | `<strengths>` | `<weaknesses>` | `<when to choose>` |
| `<Approach B>` | `<strengths>` | `<weaknesses>` | `<when to choose>` |

### Failure Modes, Incidents & Empirical Evidence

Document concrete real-world failures, CVEs, studies, or benchmarks verified directly from primary reports (omit if not applicable to the topic).

- **Incident / Study:** `<summary with verified primary source link>`

### Verified Primary Sources & General References

Every source below must be fetched and verified before Stage B. Stage D's doc draws its inline links and closing References directly from this list.

| Source / Spec | Type | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- |
| `<Source Title>` | Spec / Paper / Incident / Docs | `<https://...>` | `<what claim it substantiates>` |

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts

List every file, block, workflow, config, and test inspected in `markurtz/template` (including inactive/optional variants where applicable).

- `template/...`
- `blocks/<block>/...`
- `.config/...` / `.mise/tasks/...` / `tests/...`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| `<Dimension 1>` | `<industry standard>` | `<exact current behavior>` | `<none / minor / major>` | `<cost vs. benefit>` |
| `<Dimension 2>` | `<industry standard>` | `<exact current behavior>` | `<none / minor / major>` | `<cost vs. benefit>` |

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until the reconciliation decisions below are approved.

### Disposition per Gap

| Gap | Proposed Path Forward | Disposition | Rationale |
| :--- | :--- | :--- | :--- |
| `<Gap 1>` | `<exact change or intentional retention>` | `Adopt (Change System)` / `Keep (Document Rationale)` | `<why>` |

### Planned Stage C System Changes *(If Any)*

List the exact source edits needed in `template/`, `blocks/`, root files, and tests — or write `None — current setup approved as-is; proceed directly to Stage D.`

- [ ] `<file path and concise change>`
- [ ] Propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`
- [ ] Pass `mise run check` and `mise run test-int`

### Open Questions for Maintainer Review

- `<Question 1, or "None">`

### Sign-Off Record

- **Decision Status:** `Pending` *(`Pending` | `Approved` | `Changes Requested`)*
- **Approved By:** `<reviewer>`
- **Date:** `<YYYY-MM-DD>`
- **Notes:** `<any scoping notes or conditions>`

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:** `<N/A or PR / commit reference>`
- **Checks Run:** `<commands and pass status>`

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/<group>/<slug>.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, `.config/vale/styles/config/vocabularies/Project/accept.txt`, [PRD](../docs-deep-dives-prd.md) status
- **Verification Results:**
  - [ ] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [ ] `mise run format --check && mise run check`
  - [ ] `mise run docs:links && mise run docs:prose` (`0` Vale errors)
  - [ ] `mise run self --check` *(if Stage C modified templates/blocks)*

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
