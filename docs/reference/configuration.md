---
title: "Configuration"
description: "Every environment key the repository reads, with its default."
---

# Configuration

mise loads a gitignored `.env` file for every task. Copy `.env.example` to `.env` and set the keys you need; CI sets the same keys from repository variables or secrets.

## Environment Keys

| Key | Default | Description |
| :-- | :-- | :-- |
| `CHANGED_ONLY` | `0` | 1 limits per-file formatters and linters to files changed since CHANGED_BASE (type checks stay whole-project). |
| `CHANGED_BASE` | `origin/main` | Base ref for CHANGED_ONLY. |
| `SECURITY_OFFLINE` | `0` | 1 skips mise audit, osv-scanner and trivy, and runs zizmor offline. |
| `LINKS_OFFLINE` | `0` | 1 makes the link check skip remote links. |
| `GH_TOKEN` | *(unset)* | GitHub token for zizmor's online audits and the gh CLI (read-only is enough). |
| `TEMPLATE_OFFLINE` | `1` | 1 skips the registry name checks in renders (set in generator.toml). |
