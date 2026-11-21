---
title: "CI & Coverage Reports"
description: "Automated CI stage summaries and coverage reports from the latest pipeline run."
---

# CI & Coverage Reports

Stage 1-4 execution summaries from `ci.yml` and full-suite coverage baselines kept current by `nightly.yml`.

## CI Stage Summaries

No `.reports/*.json` artifacts were present during this build; CI populates this table when `docs-build` downloads Stage 1-4 `report-*` artifacts.

## Coverage Reports

No `.reports/coverage/*.json` artifacts or `.coverage-baseline.json` entries were present during this build; `nightly.yml` keeps `.coverage-baseline.json` current.
