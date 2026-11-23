---
title: "Verify a Release"
description: "Check that a downloaded template-python release was built by this repository's CI."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-python project
-->

# Verifying Releases

Each template-python release is built in GitHub Actions from a tag on `main`, and every asset it publishes can be traced back to that build. This guide shows how to check that what you downloaded is what the release workflow built.

## Release Assets

The [GitHub release](https://github.com/markurtz/template-python/releases) lists every asset, an SPDX 3.0 SBOM for each one (`<asset>.spdx.json`) and a `SHA256SUMS` file. Each asset has a [build provenance attestation](https://docs.github.com/actions/security-for-github-actions/using-artifact-attestations) signed by the release workflow. With the [GitHub CLI](https://cli.github.com):

```bash
gh release download --repo markurtz/template-python vX.Y.Z
sha256sum --check --ignore-missing SHA256SUMS
gh attestation verify <file> --repo markurtz/template-python
```

`gh attestation verify` checks the signature and that the file was built by a workflow in `markurtz/template-python`; add `--signer-workflow markurtz/template-python/.github/workflows/release.yml` to also pin the workflow.

## Python Packages

Wheels and source distributions are uploaded with trusted publishing, and TestPyPI stores a [PEP 740 attestation](https://docs.pypi.org/attestations/) for each file, shown under "Provenance" on the file's page. The same files are on the GitHub release, so the steps above verify them too.

## Container Images

Images on `ghcr.io/markurtz/template-python` carry an SBOM, provenance and a GitHub attestation:

```bash
gh attestation verify oci://ghcr.io/markurtz/template-python:X.Y.Z --repo markurtz/template-python
```

## Reporting a Problem

If an asset fails verification, do not use it, and report it privately as described in the [security policy](../community/security.md).
