<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the minimal-example project
-->

<!-- >>> template:header -->
<h1 align="center">minimal-example</h1>

<p align="center">
  <em>Smallest render of the standard, core block only</em>
</p>
<!-- <<< template:header -->

<!-- >>> template:badges -->
<p align="center">
  <a href="https://github.com/markurtz/minimal-example/releases">
    <img src="https://img.shields.io/github/v/release/markurtz/minimal-example?label=Release" alt="GitHub Release">
  </a>
  <a href="https://github.com/markurtz/minimal-example/actions/workflows/main.yml">
    <img src="https://github.com/markurtz/minimal-example/actions/workflows/main.yml/badge.svg?branch=main" alt="CI">
  </a>
  <a href="https://github.com/markurtz/minimal-example/blob/main/LICENSE">
    <img src="https://img.shields.io/badge/License-Apache%202.0-blue" alt="License: Apache 2.0">
  </a>
</p>
<!-- <<< template:badges -->

<!-- >>> template:links -->
<p align="center">
  <a href="https://github.com/markurtz/minimal-example#readme">Documentation</a> |
  <a href="https://github.com/markurtz/minimal-example/tree/main/examples">Examples</a> |
  <a href="https://github.com/markurtz/minimal-example/blob/main/CHANGELOG.md">Changelog</a> |
  <a href="https://github.com/markurtz/minimal-example/milestones">Roadmap</a> |
  <a href="https://github.com/markurtz/minimal-example/issues">Issues</a>
</p>
<!-- <<< template:links -->

<!-- >>> template:status -->
<!-- <<< template:status -->

## Overview

<!-- Describe what this project does and who it is for in two or three sentences. -->

`minimal-example`: Smallest render of the standard, core block only.

<!-- >>> template:install -->
<!-- <<< template:install -->

<!-- >>> template:packages -->
<!-- <<< template:packages -->

<!-- >>> template:docs -->
## Documentation

- [Developing](https://github.com/markurtz/minimal-example/blob/main/DEVELOPING.md): the tools and every `mise run` task.
- [Examples](https://github.com/markurtz/minimal-example/tree/main/examples): runnable examples, tested in CI.
- [Changelog](https://github.com/markurtz/minimal-example/blob/main/CHANGELOG.md): what changed in each release.
<!-- <<< template:docs -->

<!-- >>> template:contributing -->
## Contributing

Contributions are welcome: [CONTRIBUTING.md](https://github.com/markurtz/minimal-example/blob/main/.github/CONTRIBUTING.md) covers the workflow and [DEVELOPING.md](https://github.com/markurtz/minimal-example/blob/main/DEVELOPING.md) the tools. Set up a checkout with [mise](https://mise.jdx.dev), which installs every pinned tool:

```bash
git clone https://github.com/markurtz/minimal-example.git
cd minimal-example
mise trust && mise run setup
```

Sign off every commit (`git commit -s`) under the [Developer Certificate of Origin](https://developercertificate.org). AI-assisted contributions follow [AI_POLICY.md](https://github.com/markurtz/minimal-example/blob/main/.github/AI_POLICY.md). Everyone follows the [Code of Conduct](https://github.com/markurtz/minimal-example/blob/main/.github/CODE_OF_CONDUCT.md).
<!-- <<< template:contributing -->

<!-- >>> template:support -->
## Support & Security

- Questions and help: [SUPPORT.md](https://github.com/markurtz/minimal-example/blob/main/.github/SUPPORT.md).
- Report a vulnerability privately through [GitHub](https://github.com/markurtz/minimal-example/security/advisories/new), never in a public issue; [SECURITY.md](https://github.com/markurtz/minimal-example/blob/main/.github/SECURITY.md) has the policy.
<!-- <<< template:support -->

<!-- >>> template:license -->
## License

Licensed under the Apache License 2.0. See the [LICENSE](https://github.com/markurtz/minimal-example/blob/main/LICENSE) and [NOTICE](https://github.com/markurtz/minimal-example/blob/main/NOTICE) files for details. Every file carries SPDX license and copyright tags, or an entry in [REUSE.toml](https://github.com/markurtz/minimal-example/blob/main/REUSE.toml), following the [REUSE specification](https://reuse.software). Each release attaches `THIRD_PARTY_LICENSES.txt`, the licenses of the runtime dependencies.
<!-- <<< template:license -->

<!-- >>> template:citation -->
## Citation

If you use minimal-example in your research, please cite it (GitHub's "Cite this repository" button reads the same [CITATION.cff](https://github.com/markurtz/minimal-example/blob/main/CITATION.cff)):

```bibtex
@software{minimal_example,
  author = {Kurtz, Mark},
  title = {minimal-example},
  year = {2026},
  url = {https://github.com/markurtz/minimal-example}
}
```
<!-- <<< template:citation -->
