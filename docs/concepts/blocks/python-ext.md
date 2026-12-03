---
title: "The python-ext Block: PyO3, Maturin, and abi3"
description: "How Rust-backed Python extensions combine a split native core, PEP 384/803 stable ABI compression, deterministic uv editable rebuilds, drift-checked type stubs, and audit-then-strip wheel releases."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# The `python-ext` Block: PyO3, Maturin, and `abi3`

Shipping Rust inside a Python package solves compute bottlenecks while creating a cross-toolchain boundary where small packaging mistakes break installations or static analysis: unbuilt source trees shadow installed wheels, `uv` skips Rust recompilation after Cargo lockfile updates, CPython fails to validate `Py_LIMITED_API` promises at compile time, and Linux release containers accidentally bind extensions to end-of-life base images. A clean Rust-to-Python architecture bridges Cargo and PEP 517 tooling behind one shared workspace contract so local development, type checking, multi-platform builds, and registry releases run with the same predictability as pure Python.

- **Separate package identity with graceful fallback:** Keeping the compiled binding in an optional `-core` distribution (`<pkg>_core._native`) with a clean pure-Python fallback protects users on unsupported architectures while sharing one Rust core across CLI, WebAssembly, and Python targets.
- **Compressed, forward-compatible binaries ready for free-threading:** Targeting PEP 384 `abi3` alongside PEP 803 `abi3t` readiness collapses N Python minor versions times M architectures down to one wheel per platform and prepares extensions for no-GIL Python `3.15+`.
- **Parity-checked types and audit-then-strip wheel gates:** Committing build-checked `.pyi` stubs beside PEP 561 `py.typed` markers preserves full IDE and type-checker support, while auditing unstripped wheels with `abi3audit --strict` before stripping symbols catches non-`abi3` leaks without shipping bloated binaries.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Contributors, maintainers, and Python/Rust engineers learning how native extension packaging works end to end, adopting these patterns in an external project, or extending the polyglot stack internally.
> - **Reference Surface:** `crates/python-ext/{Cargo.toml,pyproject.toml,src/lib.rs,src/bin/stub_gen.rs,python/<pkg>_core/,tests/test_binding.py}`, `Cargo.toml`, root `pyproject.toml`, `blocks/python-ext/`, `.config/mise/conf.d/python-ext.toml`, `.github/workflows/{ci,release}.yml`, `includes/ci.jinja`, `Dockerfile`, and `<py>/src/<pkg>/stats.py`.
> - **Standards & Specifications:** [PEP 384 (`abi3`)](https://github.com/python/peps/blob/main/peps/pep-0384.rst), [PEP 561 (`py.typed`)](https://github.com/python/peps/blob/main/peps/pep-0561.rst), [PEP 600 (`manylinux`)](https://github.com/python/peps/blob/main/peps/pep-0600.rst), [PEP 639 (`license-files`)](https://github.com/python/peps/blob/main/peps/pep-0639.rst), [PEP 656 (`musllinux`)](https://github.com/python/peps/blob/main/peps/pep-0656.rst), [PEP 770 (Wheel SBOMs)](https://github.com/python/peps/blob/main/peps/pep-0770.rst), [PEP 779](https://github.com/python/peps/blob/main/peps/pep-0779.rst), [PEP 803 (`abi3t`)](https://github.com/python/peps/blob/main/peps/pep-0803.rst), [`PyO3` Guide](https://github.com/PyO3/pyo3/blob/main/guide/src/building-and-distribution.md), and [`maturin` Guide](https://github.com/PyO3/maturin/blob/main/guide/src/project_layout.md).

## Why Rust-Backed Python Extensions Drift

Teams mixing Cargo and Python packaging typically hit four structural failure modes as extensions move beyond a prototype:

1. **Broken editable imports and stale C-extension rebuilds:** Placing Rust extension sources in a flat layout causes `python` or `pytest` to import the unbuilt local folder instead of the compiled wheel ([Maturin project layout](https://github.com/PyO3/maturin/blob/main/guide/src/project_layout.md)). Worse, `uv`'s default editable-build cache watches `pyproject.toml` only, silently leaving `.venv` running stale native binaries whenever core Rust files or `Cargo.lock` change ([`uv` cache guide](https://github.com/astral-sh/uv/blob/main/docs/concepts/cache.md)).
2. **Linker traps from legacy Cargo features:** Enabling PyO3's legacy `extension-module` feature globally suppresses `libpython` linking for every workspace binary and unit test, causing unresolved-symbol link failures on `cargo test` and auxiliary binaries such as stub generators.
3. **Silent `abi3` violations and stripped-binary blind spots:** Neither CPython nor `pip` validates PEP 384 `Py_LIMITED_API` boundaries when building or installing a wheel. Trail of Bits' ecosystem scan with [`abi3audit`](https://blog.trailofbits.com/2022/11/15/python-wheels-abi-abi3audit/) found ABI version violations in `15%` of valid PyPI `abi3` packages and outright non-`abi3` symbols in `3.1%`—and [`abi3audit`'s documentation](https://github.com/pypa/abi3audit/blob/main/README.md) warns that stripping symbol tables hides inlined symbols such as `_Py_DECREF` from inspection.
4. **End-of-life container baselines and missing type information:** Automated release workflows that leave `manylinux: auto` on CentOS 7 (`manylinux2014`, EOL `2024-06-30` per [`pypa/manylinux`](https://github.com/pypa/manylinux/blob/main/README.rst)) or omit compiled stubs leave native extensions invisible to static type checkers (`ty`, `mypy`, Pyright) and misaligned with modern Linux or ARM64 targets.

## Architecture and Lifecycle Overview

The `python-ext` block binds a workspace Rust core crate (`crates/core`) into a standalone `<slug>-core` distribution (`crates/python-ext`) wired cleanly into both the Cargo and `uv` workspaces:

```mermaid
flowchart LR
    core["Workspace Cargo.toml and crates/core"] --> ext["crates/python-ext Rust plus _native"]
    ext --> uv["uv sync editable build with cache-keys"]
    ext --> stubs["python-ext:stubs checks .pyi parity"]
    ext --> build["Audit unstripped wheel with abi3audit"]
    build --> strip["Strip symbols with maturin and verify"]
    strip --> pub["Publish slug-core to PyPI and OCI"]
```

Each layer isolates one cross-language boundary so contributors iterate locally with zero extra orchestration while release pipelines ship compact, verified platform wheels:

| Layer | Key Files & Tasks | Design Responsibility |
| :--- | :--- | :--- |
| **Dual Workspace Binding** | Root `Cargo.toml`, `pyproject.toml`, `crates/python-ext/pyproject.toml` | Joins `crates/python-ext` into `uv`'s workspace (`workspace = true`) and `Cargo`'s workspace while invalidating editable caches on binding, core, and root `Cargo.lock` edits. |
| **Private Native Layout & Fallback** | `python/<pkg>_core/`, `<py>/src/<pkg>/stats.py`, `tests/test_binding.py`, `<py>/tests/unit/test_native.py` | Isolates compiled `.so`/`.pyd` binaries inside `_native`, exposes a typed Python facade, and guards public APIs with a pure-Python `NATIVE` fallback and cross-implementation parity tests. |
| **ABI & Threading Model** | `Cargo.toml` (`pyo3` `0.30.1`), `crates/python-ext/Cargo.toml` | Targets `abi3-py<min>` + PEP 803 `abi3t-py315` readiness, relies on `PYO3_BUILD_EXTENSION_MODULE` + Windows `raw-dylib` instead of `extension-module`, and keeps `gil_used = false` by default. |
| **Type Stubs & Parity Gates** | `src/bin/stub_gen.rs`, `_native/__init__.pyi`, `py.typed`, `python-ext:stubs` | Generates formatted stubs from `pyo3-stub-gen` (`0.23.3`) and compares scratch output against committed `.pyi` files under `mise run lint` without mutating checked-out files. |
| **Audit-Then-Strip & Release** | `python-ext:check-wheel`, `python-ext:build`, `includes/ci.jinja`, `release.yml` | Builds unstripped wheels, runs `twine`, `check-wheel-contents`, `pydistcheck`, `abi3audit --strict`, and isolated `pytest`, then re-packs `--strip` wheels across eight maintained targets and publishes via OIDC alongside dual-arch OCI images. |

## Core Design Pillars

### 1. Split `-core` Distribution, Private `_native` Submodule, and Complete `uv` Cache Keys

Separating the pure-Python package (`<slug>`) from the optional native wheel (`<slug>-core`, enabled via `[project.optional-dependencies].fast`) delivers Rust throughput to users without forcing a Rust toolchain on unsupported platforms:

- **Graceful pure-Python fallback (`NATIVE`):** The public Python package attempts to import `<pkg>_core` at startup, exports a boolean `NATIVE` flag, and falls back seamlessly to pure-Python implementations when `-core` is omitted ([`pydantic`](https://github.com/pydantic/pydantic/blob/main/pyproject.toml) and [`polars`](https://github.com/pola-rs/polars/blob/main/py-polars/runtime/polars-runtime-32/Cargo.toml) illustrate the split-runtime pattern, while single-distribution Rust libraries such as [`pyca/cryptography`](https://github.com/pyca/cryptography/blob/main/Cargo.toml), [`developmentseed/obstore`](https://github.com/developmentseed/obstore/blob/main/obstore/Cargo.toml), and [`delta-io/delta-rs`](https://github.com/delta-io/delta-rs/blob/main/python/Cargo.toml) bundle Rust directly). Parity tests in unit suites verify identical edge-case results both with `_native` loaded and with the module disabled.
- **Mixed private submodule layout:** Configuring `[tool.maturin] python-source = "python"` and `module-name = "<pkg>_core._native"` alongside `exclude` rules for `__pycache__` and in-tree `.so`/`.pyd` leftovers avoids source-tree import shadowing and prevents editable build artifacts from leaking into source archives ([`maturin` config guide](https://github.com/PyO3/maturin/blob/main/guide/src/project_layout.md)).
- **Complete editable `cache-keys` and pinned `PYO3_PYTHON`:** Declaring `pyproject.toml`, `Cargo.toml`, `src/**/*.rs`, the workspace core crate (`<rust_dir>/Cargo.toml` and `src/**/*.rs`), and root `../../Cargo.toml` + `../../Cargo.lock` under `[tool.uv] cache-keys` guarantees `uv sync` rebuilds whenever Renovate bumps dependencies or developers edit core logic. Meanwhile, pinning `PYO3_PYTHON` to `.venv`'s Python inside `.config/mise/config.toml` and creating `.venv` before standalone `cargo` jobs ensures PyO3 never links against an accidental system interpreter.
- **Unpinned `fast` extra for lockfile simplicity:** Keeping `fast = ["<slug>-core"]` unpinned in `[project.optional-dependencies]` avoids custom build hooks over tag-derived `gitversioned` + `0.0.0` Cargo stamping while `{ workspace = true }` locks local development to the exact workspace tree.

### 2. Feature-Free Linking with `abi3` Compression and `abi3t` Readiness

Modern PyO3 (`0.30.1`) and `maturin` (`1.16.0`) simplify cross-OS linking and prepare extensions for free-threaded CPython without fragile Cargo hacks:

- **Rely on `PYO3_BUILD_EXTENSION_MODULE` and `raw-dylib`:** Omitting legacy `pyo3/extension-module` and `generate-import-lib` features lets `cargo test` and workspace helper binaries (`stub_gen`) link against `.venv`'s Python dynamically, while `maturin >= 1.9.4` sets `PYO3_BUILD_EXTENSION_MODULE` during wheel builds and PyO3 `0.29+` handles Windows import linking via `raw-dylib` ([`PyO3` building guide](https://github.com/PyO3/pyo3/blob/main/guide/src/building-and-distribution.md)).
- **Compile for the oldest Python via `abi3` and enable `abi3t-py315`:** Matching `pyo3`'s `abi3-py<floor>` feature directly to `requires-python` ships one wheel per OS/architecture across Python `3.11`–`3.14` ([PEP 384](https://github.com/python/peps/blob/main/peps/pep-0384.rst)). Adding `abi3t-py315` and the `"Programming Language :: Python :: Free Threading :: 3 - Stable"` classifier alongside thread-safe `#[pyclass(frozen)]` types and GIL-releasing `py.detach` sections prepares the extension cleanly for [PEP 779](https://github.com/python/peps/blob/main/peps/pep-0779.rst) and [PEP 803 (`abi3t`)](https://github.com/python/peps/blob/main/peps/pep-0803.rst) (`gil_used = false` is PyO3's default since `0.28` per the [`PyO3` free-threading guide](https://github.com/PyO3/pyo3/blob/main/guide/src/free-threading.md)).
- **Security floor and lockfile ordering:** Pinning `pyo3 >= 0.30.1` and `maturin >= 1.16.0` sits clear of historical `2024–2026` PyO3/rustls advisories (`RUSTSEC-2026-0176`, `0177`, `0013`, `0285`), while passing `--locked` on build CLIs rather than setting `locked = true` in `[tool.maturin]` preserves clean initial scaffolding order when `uv lock` runs before `cargo generate-lockfile`.

### 3. Drift-Checked Type Stubs (`pyo3-stub-gen`)

Compiled `.so`/`.pyd` extensions expose no static signatures on their own, so Python IDE ergonomics and `ty`/`ruff` checks depend on shipping authoritative stubs:

- **PEP 561 marker plus Rust-driven stub binary:** Setting `crate-type = ["cdylib", "rlib"]` in `crates/python-ext/Cargo.toml` lets `src/bin/stub_gen.rs` extract typed signatures and docstrings via [`pyo3-stub-gen`](https://github.com/Jij-Inc/pyo3-stub-gen/blob/main/README.md) (`0.23.3`, well past its yanked `0.15.0–0.17.1` releases) into `_native/__init__.pyi`, paired with a `py.typed` marker ([PEP 561](https://github.com/python/peps/blob/main/peps/pep-0561.rst)).
- **Non-mutating CI drift checks:** Running `python-ext:stubs --check` sets `STUB_GEN_ROOT` to a temporary directory, formats the generated output through `ruff format --stdin-filename` with the committed stub's rules, and byte-compares the result against `_native/__init__.pyi` without rewriting files under parallel lint checks. When sample bindings are stripped for a clean project skeleton, `let _ = module;` preserves an empty valid `_native` module and clean test imports (`TestModule.test_imports`).

### 4. Maintained 8-Platform Wheels, Audit-Then-Strip Verification, and Dual OIDC Publishing

Shipping safe native binaries requires verifying every platform wheel before signatures or PyPI uploads occur:

- **Maintained Linux, macOS, and Windows ARM64 targets:** Replacing `manylinux: "auto"` (which `PyO3/maturin-action` maps to CentOS 7 `manylinux2014`) with `manylinux: "2_28"` ([PEP 600](https://github.com/python/peps/blob/main/peps/pep-0600.rst), AlmaLinux 8 `glibc >= 2.28`) pairs with `musllinux_1_2` on both `x86_64` and `aarch64` ([PEP 656](https://github.com/python/peps/blob/main/peps/pep-0656.rst)), macOS (`arm64` and `x86_64`), and Windows (`windows-x64` and native `windows-11-arm`). Passing `maturin-version` read dynamically from `.config/mise/conf.d/python-ext.toml` keeps CI aligned with local `mise` pins and Renovate cooldowns.
- **Audit unstripped first, then ship stripped via one shared verb:** One reusable `python-ext:check-wheel` task runs `twine check --strict`, `check-wheel-contents`, `pydistcheck` (with workspace `pyproject.toml` validated in `python:lint`), [`abi3audit --strict`](https://github.com/pypa/abi3audit/blob/main/README.md), and an isolated `uv run --isolated --no-project --with <wheel> --with pytest pytest crates/python-ext/tests` smoke test on native host runners (skipping runtime execution on cross-libc `musllinux` or cross-arch legs). After verification passes, removing the unstripped `.whl` and re-packing with `maturin build --strip` reuses the warm Cargo cache to shrink wheel size while keeping `.dist-info/RECORD` hashes and `maturin`'s automatic [PEP 770](https://github.com/python/peps/blob/main/peps/pep-0770.rst) CycloneDX SBOMs valid ([`maturin` SBOM guide](https://github.com/PyO3/maturin/blob/main/guide/src/sbom.md)).
- **PEP 639 licenses, OCI hooks, and dual Trusted Publishers:** Explicit `license-files = ["LICENSE", "NOTICE"]` matches root metadata ([PEP 639](https://github.com/python/peps/blob/main/peps/pep-0639.rst)), multi-stage `Dockerfile` builds automatically pick up matching `-core` wheels from `/dist` with pure-Python fallback, and `.github/SECRETS.md` checklists remind maintainers to configure PyPI OIDC Trusted Publishers for both `<slug>` and `<slug>-core`.

## Trade-Offs and Alternatives

| Design Area | `python-ext` Approach | Notable Alternatives | Rationale & Trade-Off |
| :--- | :--- | :--- | :--- |
| **Package topology** | Split `-core` + `fast` extra + `NATIVE` fallback | Single mixed package (`cryptography`, `obstore`, `delta-rs`) | Keeps pure-Python installs free of Rust toolchains and isolates fallback paths; trades one extra PyPI Trusted Publisher setup. |
| **Free-threading ABI** | Enable `abi3t-py315` + classifier now; expand wheel matrix once `abi3audit` supports `abi3t` | Expand `abi3t` + `cp314t` matrix immediately (exempt from `abi3audit`) | Keeps `abi3` wheels 100% ABI-audited today while preparing source builds for Python `3.15t`; defers prebuilt `t`-tag wheels until upstream `abi3audit` lands `abi3t` support. |
| **Stub generation** | `pyo3-stub-gen` (`0.23.3`) + `stubs --check` | Built-in `experimental-inspect` (`tokenizers`) or manual `.pyi` (`pydantic-core`, `orjson`) | `pyo3-stub-gen` supports non-inline `#[pymodule]` code and docstrings cleanly; trades retaining an `rlib` target + `stub_gen` binary until [PyO3 `#5137`](https://github.com/PyO3/pyo3/blob/main/guide/src/type-stub.md) matures. |
| **Wheel stripping** | Audit unstripped -> `maturin build --strip` repack | Ship unstripped wheels, or set `strip = true` directly | Gives both sound `abi3audit` coverage (no hidden `_Py_DECREF`) and smaller PyPI downloads with valid `RECORD`/SBOMs; trades a fast second link/pack pass. |
| **Linux wheel baseline** | `manylinux_2_28` + `musllinux_1_2` (`x86_64`, `aarch64`) + `windows-11-arm` | Legacy `manylinux2014` (`auto`) or strict `manylinux_2_34` | Drops EOL CentOS 7 (`2024-06-30`) while retaining Ubuntu `20.04+`/Debian `10+`/AlmaLinux `8+` support and full ARM64 Alpine/Windows parity. |
| **C/C++ vs. Rust bindings** | PyO3 (`0.30.1`) + Maturin (`1.16.0`) | [`setuptools-rust`](https://github.com/PyO3/setuptools-rust/blob/main/CHANGELOG.md), `meson-python`, Cython, or `nanobind` | Zero CMake/Meson boilerplate, built-in `auditwheel`/PEP 770 SBOMs, and shared Cargo dependencies with Rust/WASM/CLI targets. |

> [!WARNING]
> **When to Adapt These Defaults**
> Repositories shipping high-throughput zero-copy bindings without a sensible pure-Python equivalent can remove `<py>/src/<pkg>/stats.py`'s fallback and depend on `<slug>-core` directly (or collapse into a single mixed package). Projects requiring prebuilt Python `3.14t`/`3.15t` wheels before `abi3audit` gains `abi3t` validation can add `abi3t-py315` / `cp314t` entries to `wheel_targets` while exempting those wheel tags from `abi3audit --strict`. Conversely, projects wrapping large C/C++ or Fortran trees should evaluate `nanobind` + `scikit-build-core` or `meson-python`.

## Adopting Externally and Extending Internally

### Adopting Outside `markurtz/hello-agentic`

You can apply the same safe PyO3/Maturin architecture inside any existing Python + Rust repository:

1. **Isolate the native submodule and `uv` cache inputs:** Put compiled code under `<pkg>/_native` via `[tool.maturin] python-source` and `module-name`, declare `[tool.uv] cache-keys` across binding manifests, `.rs` files, core crates, and workspace `Cargo.toml`/`Cargo.lock`, and rely on `PYO3_BUILD_EXTENSION_MODULE` + `raw-dylib` instead of `pyo3/extension-module`.
2. **Audit unstripped before stripping across maintained targets:** Build `abi3-py<min>` (`+ abi3t-py315`) wheels on `manylinux_2_28` and `musllinux_1_2` (`x86_64`, `aarch64`), run `twine check --strict`, `check-wheel-contents`, `pydistcheck`, `abi3audit --strict`, and an isolated `pytest` check, then strip and re-pack with `maturin build --strip` before `actions/attest` and OIDC PyPI upload.
3. **Gate stub drift early:** Commit `_native/__init__.pyi` alongside `py.typed` and run a scratch-dir diff check (`python-ext:stubs --check`) in Stage 1 CI so Python consumers never lose type coverage.

### Extending Internally in `markurtz/hello-agentic`

When expanding `crates/python-ext` or adding new PyO3 APIs inside a generated repository:

- **Export new symbols cleanly:** Wrap pure functions or classes from the core crate in `crates/python-ext/src/lib.rs`, mark exported types `#[pyclass(frozen)]`, release the GIL with `py.detach` around pure-Rust work, and keep stub macros annotated so `mise run python-ext:stubs` regenerates `_native/__init__.pyi` before `mise run lint`.
- **Maintain parity tests and clean stripping:** Add matching pure-Python fallbacks and cross-check tests alongside any new native function under `# >>> hello-agentic:demo` if keeping sample separation, and test both `mise run python-ext:build` and `mise run python:test-e2e` before tagging a release.

## See Also

- [The `python` Block: Packaging and Quality Gates](./python.md)
- [The `rust` Block: Workspaces, Policy, and Release Gates](./rust.md)
- [The `cli` Block: Thin Binaries and Cross-Platform Releases](./cli.md)
- [The `oci` Block: Hardened Images and Compose](./oci.md)
- [The Staged CI Pipeline and PR Gate](../workflows/ci-pipeline-and-pr-checks.md)
- [Release Engineering and Trusted Publishing](../workflows/release-workflows.md)
