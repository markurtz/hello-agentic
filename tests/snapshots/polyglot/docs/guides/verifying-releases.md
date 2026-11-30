---
title: "Verify a Release"
description: "Check that a downloaded template-polyglot release was built by this repository's CI."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
-->

# Verifying Releases

Each template-polyglot release is built in GitHub Actions from a tag on `main`, and every asset it publishes can be traced back to that build. This guide shows how to check that what you downloaded is what the release workflow built.

## Release Assets

[GitHub Immutable Releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases) lock published release assets and the `vX.Y.Z` Git tag once published, so files cannot be swapped or deleted after release. Each [GitHub release](https://github.com/markurtz/template-polyglot/releases) lists every asset, an SPDX 3.0 SBOM sidecar for every asset (`<asset>.spdx.json`), a release-wide SPDX 2.3 SBOM (`template-polyglot-X.Y.Z-release-spdx2.spdx.json`), and a `SHA256SUMS` file covering all release files. Every built asset and `SHA256SUMS` carries a [build provenance attestation](https://docs.github.com/actions/security-for-github-actions/using-artifact-attestations), and both the source archive and every built release asset carry an attested SPDX 2.3 SBOM predicate. With the [GitHub CLI](https://cli.github.com):

```bash
gh release download --repo markurtz/template-polyglot vX.Y.Z
sha256sum --check --ignore-missing SHA256SUMS
gh attestation verify <file> --repo markurtz/template-polyglot \
  --signer-workflow markurtz/template-polyglot/.github/workflows/release.yml \
  --source-ref refs/tags/vX.Y.Z \
  --deny-self-hosted-runners
gh attestation verify <file> --repo markurtz/template-polyglot \
  --signer-workflow markurtz/template-polyglot/.github/workflows/release.yml \
  --source-ref refs/tags/vX.Y.Z \
  --deny-self-hosted-runners \
  --predicate-type https://spdx.dev/Document/v2.3
```

`gh attestation verify` checks the Sigstore signature, the repository workflow (`--signer-workflow`), the release tag ref (`--source-ref`), and that the build ran on a GitHub-hosted runner (`--deny-self-hosted-runners`).

## Python Packages

Wheels and source distributions are uploaded with trusted publishing, and TestPyPI stores a [PEP 740 attestation](https://docs.pypi.org/attestations/) for each file, shown under "Provenance" on the file's page. The same files are on the GitHub release, so the steps above verify them too.

## npm Packages

npm packages are published with [provenance](https://docs.npmjs.com/generating-provenance-statements). After installing, check the signatures and provenance of everything in your lockfile:

```bash
npm audit signatures
```

## Rust Crates

crates.io has no provenance attestations yet. Each release's source archive is attested like any other asset, and `cargo` checks every downloaded crate against the checksum in `Cargo.lock`.

## Container Images

Images on `ghcr.io/markurtz/template-polyglot` carry an SBOM, provenance and a GitHub attestation:

```bash
gh attestation verify oci://ghcr.io/markurtz/template-polyglot:X.Y.Z \
  --repo markurtz/template-polyglot \
  --signer-workflow markurtz/template-polyglot/.github/workflows/release.yml \
  --source-ref refs/tags/vX.Y.Z \
  --deny-self-hosted-runners
```

## Reporting a Problem

If an asset fails verification, do not use it, and report it privately as described in the [security policy](../project/security.md).
