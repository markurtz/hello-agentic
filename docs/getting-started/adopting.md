---
title: "Adopting an Existing Repo"
description: "Bring an existing repository onto markurtz/template in one reviewable pull request with template:adopt."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Adopting an Existing Repo

copier cannot update a repo it did not create, so an existing repo needs one adoption PR. After that it gets the weekly `copier update` PR like any rendered repo.

Run it from the generator, against a local clone:

```bash
mise run template:adopt ../my-repo                              # plan only; the repo is not touched
mise run template:adopt ../my-repo --answers answers.yml --apply  # do it on a template/adopt branch
```

## What adoption does

1. **Infers answers** from the repo: name, description and authors from `pyproject.toml`, owner and repo name from the git remote, the year from `LICENSE` or `NOTICE`, blocks from the files present (a docs site, `pyproject.toml`, a `Dockerfile` or compose file, a Cargo workspace and its clap, PyO3 or wasm-bindgen crates, a Next.js or Astro app's `package.json`), registries and Pages from the workflows (`cargo publish` and `npm publish` included). A repo with Rust or a web app gets the polyglot size. Without a `pyproject.toml`, the name, description and author come from `Cargo.toml`. It writes `answers.yml` to `.renders/adopt/<repo>/`, each answer commented with where it came from. Check it, then pass it back with `--answers`.
1. **Renders the template** with those answers into a scratch folder, without the text-stats demo (the repo has its own code), and sorts every file into new, identical or conflicting.
1. **Plans the moves** for older layouts: `tests/python/<tier>` to `tests/<tier>`, `docs/scripts/` and `docs/.gen/` to `docs/.scripts/`, and the removal of files the standard replaces (`mkdocs.yml`, `docker-compose.yml`, root tool configs, `scripts/`). An existing `llms.txt` stays where it is and, when it differs from the template's, gets a `.rej` diff like any other conflicting file.
1. **Lists any `loguru` usage** (`import`, `success`, `trace`, `add`, `bind`, etc.) with each module's line numbers in `plan.md` so a person or coding agent can port them cleanly to stdlib `logging` without unintended source rewrites.
1. **Writes `plan.md`**, the draft PR body: the answers, the moves, every conflicting file, the `loguru` checklist, workflows the template does not ship, and the PyPI trusted publishers to re-point.

With `--apply`, on a new `template/adopt` branch (the repo must be clean), it makes the moves, writes every new file and `.copier-answers.yml`, and leaves each conflicting file as it was with the template's version as a diff in `<file>.rej` (leaving Python source files untouched). Nothing is committed: review, resolve the `.rej` files, port any listed `loguru` uses, run `mise run setup`, `mise run gen` and `mise run check`, then open the PR with `plan.md` as its body.
