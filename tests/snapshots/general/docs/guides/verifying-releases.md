---
title: "Verify a Release"
description: "Check that a downloaded template-apache2.0 release was built by this repository's CI."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-apache2.0 project
-->

# Verifying Releases

Each template-apache2.0 release is built in GitHub Actions from a tag on `main`, and every asset it publishes can be traced back to that build. This guide shows how to check that what you downloaded is what the release workflow built.

## Release Assets

The [GitHub release](https://github.com/markurtz/template-apache2.0/releases) lists every asset, an SPDX 3.0 SBOM for each one (`<asset>.spdx.json`) and a `SHA256SUMS` file. Each asset has a [build provenance attestation](https://docs.github.com/actions/security-for-github-actions/using-artifact-attestations) signed by the release workflow. With the [GitHub CLI](https://cli.github.com):

```bash
gh release download --repo markurtz/template-apache2.0 vX.Y.Z
sha256sum --check --ignore-missing SHA256SUMS
gh attestation verify <file> --repo markurtz/template-apache2.0
```

`gh attestation verify` checks the signature and that the file was built by a workflow in `markurtz/template-apache2.0`; add `--signer-workflow markurtz/template-apache2.0/.github/workflows/release.yml` to also pin the workflow.

## Reporting a Problem

If an asset fails verification, do not use it, and report it privately as described in the [security policy](../community/security.md).
