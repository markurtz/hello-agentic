<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-apache2.0 project
-->

# Security Policy for template-apache2.0

We take the security of template-apache2.0 seriously. This document outlines our security policies, supported versions, and how to responsibly disclose a vulnerability.

## Supported Versions

Security fixes land on `main` and ship in the next release. Only the latest release line receives them.

| Version                 | Supported          |
| :---------------------- | :----------------- |
| Latest release          | :white_check_mark: |
| Older releases          | :x:                |

## Reporting a Vulnerability

> [!IMPORTANT]
> **Please do not report security vulnerabilities through public GitHub issues, discussions, or pull requests.**

If you discover a security vulnerability, please bring it to our attention right away using one of the following methods:

1. **GitHub Security Advisories (Preferred):** Use the "Report a vulnerability" button on the **[Security tab](https://github.com/markurtz/template-apache2.0/security/advisories/new)** of this repository. This keeps the report private until a fix is released.
1. **Private channel:** If you cannot use advisories, contact a maintainer listed in [MAINTAINERS.md](MAINTAINERS.md) through a contact on their GitHub profile and ask for a private channel. Do not open an issue.

### What to Include in Your Report

To help us resolve the issue quickly, please include the following information:

- **Type of vulnerability** (e.g., arbitrary code execution, path traversal, injection, secret exposure).
- **Detailed description** of the vulnerability and its potential impact.
- **Step-by-step instructions** to reproduce the issue.
- **Proof of Concept (PoC)** code or screenshots, if available.
- **Environment details** (e.g., version of template-apache2.0, OS, runtime versions, relevant configuration).

## Triage and Resolution Process

We will handle your report with strict confidentiality. Our process is as follows:

1. **Acknowledgment:** We will respond to your report as soon as possible, usually within a few business days.
1. **Triage:** We will investigate the issue and determine its validity and severity. We may contact you for further clarification.
1. **Fix:** If the vulnerability is verified, we will develop and test a patch in a private fork of the advisory.
1. **Disclosure:** We will coordinate with you to publish the advisory once a fix is released, and credit your responsible disclosure if you wish.

## How This Repository Stays Secure

Every change runs the same scans locally (`mise run security`) and in CI:

- **Secrets:** [gitleaks](https://github.com/gitleaks/gitleaks) on staged changes as a git hook, on every pull request, and over the full history nightly, plus GitHub secret scanning with push protection.
- **Dependencies:** [OSV-Scanner](https://google.github.io/osv-scanner/) over every lockfile, with ignores that need a reason and an expiry date (`.config/osv-scanner.toml`), and Dependabot security updates.
- **Configuration:** [Trivy](https://trivy.dev/) for Dockerfiles, compose files and infrastructure as code, and [zizmor](https://docs.zizmor.sh/) for GitHub Actions workflows.
- **Supply chain:** actions pinned to full commit SHAs, `permissions: {}` at the top of every workflow, and release artifacts with SBOMs and build provenance attestations.

## Scope

**In Scope:**

- Vulnerabilities within the template-apache2.0 codebase and its released artifacts.
- Security issues resulting from our default configurations, workflows, or execution paths.

**Out of Scope:**

- Theoretical issues without a reproducible PoC.
- Vulnerabilities in third-party dependencies that are not exploitable through template-apache2.0. Please report those upstream.
- Issues that require an attacker to already control the machine, the repository, or the maintainer's accounts.

> [!NOTE]
> We currently do not operate a bug bounty program. Disclosures are greatly appreciated but are not eligible for financial rewards at this time.
