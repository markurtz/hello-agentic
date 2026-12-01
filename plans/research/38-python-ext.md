<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T38` — The `python-ext` Block: PyO3, Maturin & `abi3`

- **Task ID:** `T38` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/blocks/python-ext.md`
- **Priority / Scope:** `P4` · `Blk` *(Block-Rendered Only — inactive at root; active in `polyglot` with `primary = "python"`)*
- **Current Stage:** `Done` *(Stages A–D complete, including protected `repo/gen.jinja` sync via `mise run self && mise run snapshots`)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** Approved (`2026-11-30`)
- **Preflight Record:** `2026-11-24`, branch `main`, working tree **dirty** (maintainer's Phases 0–2 baseline uncommitted; left untouched; brief left uncommitted per boundaries).

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Modern Rust-backed Python extensions solve a multi-toolchain packaging problem: developers want fast incremental `cargo` + `uv` iteration locally, type-checkable Python ergonomics (`ty`/`mypy`/Pyright), minimal release wheel matrices, and verifiable binary safety across Linux, macOS, and Windows.

- **Use a mixed Rust/Python layout with a private native submodule (`<pkg>_core._native`):** Setting `[tool.maturin] python-source = "python"` and `module-name = "<pkg>_core._native"` places the compiled extension under a Python package rather than at the repository root, avoiding [`maturin`'s `ImportError` pitfall](https://github.com/PyO3/maturin/blob/main/guide/src/project_layout.md) where an unbuilt source tree shadows the installed wheel. Exposing a clean Python `__init__.py` facade alongside a PEP 561 `py.typed` marker lets callers import a stable public API while keeping pure-Python fallbacks cleanly separable in a split `-core` distribution or optional extra.
- **Compress wheel matrices with `abi3` (PEP 384) and plan for free-threaded `abi3t` (PEP 803):** Compiling against the [Stable ABI (`abi3`)](https://github.com/PyO3/pyo3/blob/main/guide/src/building-and-distribution.md) (`abi3-py311`) reduces an N-version × M-platform wheel matrix to one `cp311-abi3` wheel per OS/architecture. With [free-threaded CPython officially supported in Python 3.14](https://github.com/python/peps/blob/main/peps/pep-0779.rst) and [PEP 803 (`abi3t`) approved for Python 3.15+](https://github.com/python/peps/blob/main/peps/pep-0803.rst), PyO3 `0.30` recommends enabling both `abi3` and `abi3t` features so builds target `abi3` on `<= 3.14` (GIL-enabled), `cp314t` on 3.14 free-threaded, and `cp315-abi3.abi3t` on 3.15+ (dual GIL + free-threaded).
- **Audit every `abi3` wheel with `abi3audit --strict` before stripping symbols:** CPython and `pip` do not enforce `Py_LIMITED_API` at build or install time. [`abi3audit`](https://github.com/pypa/abi3audit/blob/main/README.md) inspects ELF, Mach-O, and PE symbol tables for non-`abi3` symbols and ABI version mismatches. Crucially, `abi3audit` documents that stripping a wheel's symbol table can hide inlined non-`abi3` symbols such as `_Py_DECREF`, so auditing should run on unstripped binaries (or precede stripping).
- **Rely on `PYO3_BUILD_EXTENSION_MODULE` and `PYO3_USE_RAW_DYLIB` rather than legacy Cargo features:** `maturin >= 1.9.4` and `setuptools-rust >= 1.12` set `PYO3_BUILD_EXTENSION_MODULE` automatically when building extension wheels, replacing the legacy `pyo3/extension-module` feature that broke `cargo test` and workspace helper binaries with unresolved `libpython` symbols ([PyO3 Building & Distribution Guide](https://github.com/PyO3/pyo3/blob/main/guide/src/building-and-distribution.md)). Similarly, PyO3 `0.29+` defaults to Windows `raw-dylib` linking, eliminating `generate-import-lib` boilerplate.
- **Wire Rust bindings into `uv` workspaces with complete `[tool.uv] cache-keys`:** Because [`uv`'s editable build heuristic](https://github.com/astral-sh/uv/blob/main/docs/concepts/cache.md) only watches `pyproject.toml`, `setup.py`, or `setup.cfg` by default, Rust extensions inside a `uv` workspace must declare `[tool.uv] cache-keys` covering the binding manifest, `.rs` sources, sibling workspace core crates, and the root workspace `Cargo.toml` and `Cargo.lock` so code edits and Renovate bumps always trigger rebuilds.
- **Ship committed, drift-checked `.pyi` stubs alongside `py.typed`:** Compiled extension modules expose no static types to `ty`, `mypy`, or Pyright. Teams either maintain hand-written `.pyi` files (`pydantic-core`, `orjson`), generate stubs via [`pyo3-stub-gen`](https://github.com/Jij-Inc/pyo3-stub-gen/blob/main/README.md) with CI drift checks, or adopt PyO3's built-in [`experimental-inspect` + `pyo3-introspection` + `maturin generate-stubs`](https://github.com/PyO3/pyo3/blob/main/guide/src/type-stub.md) pipeline as it matures.
- **Build portable Linux wheels on supported `manylinux`/`musllinux` images with PEP 639/770 metadata and per-platform smoke tests:** CentOS 7 (`manylinux2014`) reached EOL on `2024-06-30` ([`pypa/manylinux`](https://github.com/pypa/manylinux/blob/main/README.rst)), making `manylinux_2_28` (glibc 2.28) and `musllinux_1_2` (`x86_64` and `aarch64`) the active portable Linux targets. Modern release workflows pin the `maturin` binary version, emit [PEP 639](https://github.com/python/peps/blob/main/peps/pep-0639.rst) `license-files` and [PEP 770](https://github.com/python/peps/blob/main/peps/pep-0770.rst) `.dist-info/sboms/` (automated by `maturin`), and smoke-test every built wheel in a clean environment before PyPI upload.

### Authoritative Specifications, Standards & Frameworks

- **[PEP 384 — Defining a Stable ABI](https://github.com/python/peps/blob/main/peps/pep-0384.rst)** (`Status: Final`, Created `2009-05-17`, Python `3.2`): Defines the CPython Limited API and `abi3` forward-compatible binary interface across Python 3.x minor releases.
- **[PEP 561 — Distributing and Packaging Type Information](https://github.com/python/peps/blob/main/peps/pep-0561.rst)** (`Status: Final`, Created `2017-09-09`, Python `3.7`): Standardizes the `py.typed` marker file and `.pyi` type stub discovery for typed packages.
- **[PEP 600 — Future `manylinux` Platform Tags](https://github.com/python/peps/blob/main/peps/pep-0600.rst)** (`Status: Final`, Created `2019-05-03`, replaces PEPs 513/571/599): Defines versioned `manylinux_x_y` wheel tags tied to `glibc >= x.y` compatibility (`manylinux_2_28`, `manylinux_2_34`).
- **[PEP 656 — Platform Tag for Linux Distributions Using Musl](https://github.com/python/peps/blob/main/peps/pep-0656.rst)** (`Status: Final`, Created `2021-03-17`): Defines `musllinux_x_y` wheel tags for Alpine and musl-based containers (`musllinux_1_2`).
- **[PEP 639 — Improving License Clarity with Better Package Metadata](https://github.com/python/peps/blob/main/peps/pep-0639.rst)** (`Status: Final`, Created `2019-08-15`): Standardizes SPDX `license` expressions and `license-files` lists in `[project]` metadata and `.dist-info/licenses/`.
- **[PEP 770 — Improving Measurability of Python Packages with Software Bill-of-Materials](https://github.com/python/peps/blob/main/peps/pep-0770.rst)** (`Status: Final`, Created `2025-01-02`, Resolution `2025-04-11`): Standardizes `.dist-info/sboms/` inside wheels; [`maturin`'s SBOM support](https://github.com/PyO3/maturin/blob/main/guide/src/sbom.md) generates CycloneDX 1.5 Rust SBOMs and CycloneDX 1.4 auditwheel SBOMs automatically.
- **[PEP 779 — Criteria for Supported Status for Free-Threaded Python](https://github.com/python/peps/blob/main/peps/pep-0779.rst)** (`Status: Final`, Created `2025-03-13`, Resolution `2025-06-16`, Python `3.14`): Graduates PEP 703's no-GIL build from experimental (3.13) to officially supported in Python 3.14.
- **[PEP 803 — `"abi3t"`: Stable ABI for Free-Threaded Builds](https://github.com/python/peps/blob/main/peps/pep-0803.rst)** (`Status: Final`, Created `2025-08-19`, Resolution `2026-03-30`, Python `3.15`): Defines `abi3t` with opaque `PyObject` and combined `abi3.abi3t` wheel tags compatible with both GIL-enabled and free-threaded CPython 3.15+.
- **[PyO3 Free-Threading](https://github.com/PyO3/pyo3/blob/main/guide/src/free-threading.md) & [Type Stub Guides](https://github.com/PyO3/pyo3/blob/main/guide/src/type-stub.md):** Documents PyO3 `0.28+`'s default `gil_used = false` safety contract, `#[pyo3::pymodule(gil_used = true)]` opt-out, removal of `GILProtected`, and `experimental-inspect` stub generation constraints.

#### Current State of Repository Tooling (Verified `2026-11-24`)

| Tool / Standard | Repo Pin | Latest Verified (`2026-11-24`) | Notes & Deprecations |
| :--- | :--- | :--- | :--- |
| **`pyo3`** | `0.30.1` | `v0.30.1` (`2026-10-14` UTC) | Re-release of `0.30.0` (`2026-10-13`); drops Python 3.8, MSRV Rust `1.85`, supports Python `3.15.0` final and `abi3t`; `gil_used = false` default since `0.28`; `PYO3_BUILD_EXTENSION_MODULE` replaces `extension-module` feature; `raw-dylib` replaces `generate-import-lib`; `experimental-inspect` remains WIP (`#5137`). |
| **`maturin`** | `1.16.0` / `>=1.16,<2` | `v1.16.0` (`2026-10-29`) | Supports `abi3t` (`1.14.0+`), mixed-project `generate-stubs` (`1.14.0+`), default `__pycache__`/`*.pyc` exclude (`1.14.0+`), automatic PEP 770 CycloneDX SBOMs, `actions/attest` v4 (`1.13.2`), PEP 639 `License-File` sdist root (`1.16.0`), `RUSTSEC-2026-0285` and eMudhra CA fixes (`1.16.0`). |
| **`PyO3/maturin-action`** | `v1.51.0` (SHA-pinned) | `v1.51.0` (`2026-04-09`) | Runs on `node24`; adds Android and `riscv64` `manylinux_2_39`; `manylinux: auto` still maps to `quay.io/pypa/manylinux2014_*:latest` (CentOS 7 EOL `2024-06-30`); omitting `maturin-version` queries `main` manifest / `latest`. |
| **`pyo3-stub-gen`** | `0.23.3` | `0.23.3` (`2026-11-20` UTC) | Active; min Python `3.10`; requires `rlib` crate-type + `stub_gen` binary; past `0.15.0–0.17.1` yanked for unintended LGPL dependency (removed in `0.17.2`). |
| **`pypa/abi3audit`** | `0.0.26` (`pipx:`) | `v0.0.26` (`2026-01-23`) | Moved from Trail of Bits to PyPA; drops Python 3.9 (min `3.10`); `abi3t` support is in open PR `pypa/abi3audit#233` (not in `v0.0.26`). |
| **`setuptools-rust` *(alt)*** | — | `1.13.0` (`2026-06-27`) | Active PyO3 `setuptools` plugin; sets `PYO3_BUILD_EXTENSION_MODULE` (`1.12.0+`); requires external manylinux Docker setup. |
| **`Cython` *(alt)*** | — | `3.3.1` (`2026-11-01`) | Active; `3.3.0+` adds automatic free-threading labeling and smaller Limited API fused objects. |
| **`nanobind` + `scikit-build-core` *(alt)*** | — | `3.1.0` (`2026-09-18`) / `1.0.0` (`Jul 2026`) | Modern C++17/20 binding + CMake PEP 517 backend with static stub generation (`3.0+`). |
| **`meson-python` *(alt)*** | — | `0.22.1` (`Oct/Nov 2026`) | Active Meson PEP 517 backend; supported by `pyo3 0.30.0+` (`#6483`) for mixed C/Fortran/Rust builds. |

### Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths (Strongest Case For It) | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **PyO3 + Maturin + split `-core` package & `fast` extra *(adopted)*** | Pure-Python package stays pure-Python/zero-Rust-build on unsupported platforms; `abi3` ships one wheel per platform; shared Rust core also powers `cli` and `wasm`. | Two PyPI packages (`<slug>` and `<slug>-core`) mean two Trusted Publishers and potential version skew if unpinned; requires maintaining parity tests. | Polyglot libraries with pure-Python fallbacks or multiple language targets (`cli`, `wasm`). |
| **PyO3 + Maturin single mixed package** (`cryptography`, `obstore`, `deltalake`) | Zero version skew between Python wrapper and Rust extension; single PyPI publisher and simple `pip install pkg`. | Every user on a missing wheel platform needs a Rust toolchain (`rustc`/`cargo`) to install from sdist; pure-Python fallback is impossible. | Rust-first Python libraries where native compilation is mandatory. |
| **PyO3 + `setuptools-rust` (`1.13.0`) or `meson-python` (`0.22.1`)** | Integrates Rust into existing `setuptools` or C/C++/Fortran Meson build graphs (`scipy`-style projects) without rewriting packaging. | Higher configuration boilerplate; lacks `maturin`'s built-in `auditwheel`, `zigbuild`, and PEP 770 SBOM automation. | Legacy or mixed C/C++/Fortran projects adding Rust incrementally. |
| **Cython (`3.3.1`)** | Python-superset syntax lowers barrier for Python maintainers; zero Rust toolchain; mature NumPy typed memoryviews; automatic no-GIL metadata (`3.3+`). | Lacks Rust's memory safety, `Send`/`Sync` fearless concurrency, and Cargo crate ecosystem (`crates.io`). | Python-centric numerical extensions wrapping C APIs. |
| **`nanobind` (`3.1.0`) + `scikit-build-core` (`1.0.0`)** | Minimal binary overhead, fast C++17/20 compile times, built-in stubgen (`3.0+`), and clean CMake integration. | Requires C++/CMake rather than Rust/Cargo; no `cargo-deny` or Rust memory-safety guarantees. | Wrapping existing C++ libraries or GPU/CUDA SDKs. |
| **`cffi` / `ctypes` or raw `pyo3-ffi`** (`orjson`) | `cffi` minimizes CPython ABI coupling and works smoothly on PyPy; raw `pyo3-ffi` eliminates high-level wrapper overhead for peak JSON/parsing speed. | `cffi` requires C headers; raw `pyo3-ffi` trades away PyO3's safe lifetime/refcount wrappers, multiplying `unsafe` audit burden. | Thin C-library bindings (`cffi`) or extreme-throughput hot loops (`pyo3-ffi`). |
| **Stub generation: `pyo3-stub-gen` *(adopted)* vs `experimental-inspect` vs manual `.pyi`** | `pyo3-stub-gen` is stable today with docstrings and custom overrides; `experimental-inspect` avoids a `stub_gen` binary and extra `rlib` link; manual `.pyi` gives exact Pythonic overloads (`pydantic-core`, `orjson`). | `pyo3-stub-gen` requires `rlib` + binary; `experimental-inspect` is WIP (`#5137`) and restricted to inline `#[pymodule] mod` blocks; manual `.pyi` drifts silently. | `pyo3-stub-gen` for automated Rust-driven stubs until PyO3 introspection stabilizes. |

### Open-Source Repository Benchmarks (Read Directly from Live Files on `2026-11-24`)

Seven actively maintained open-source repositories were inspected directly from their live `Cargo.toml`, `pyproject.toml`, and workflow files:

| Repository | Packaging & ABI Config | Wheel Matrix, Verification & Stubs | Key Observations |
| :--- | :--- | :--- | :--- |
| **[`pydantic/pydantic-core`](https://github.com/pydantic/pydantic-core/blob/main/pyproject.toml)** & [`pydantic`](https://github.com/pydantic/pydantic/blob/main/pyproject.toml) | `maturin>=1.9.4,<2`, `pyo3 = "0.26"` (`generate-import-lib`), PEP 639 `license-files = ['LICENSE']`, `crate-type = ["cdylib", "rlib"]` | Hand-written `_pydantic_core.pyi`; `pytest-run-parallel`; `[tool.uv] package = false` | Split architecture (`pydantic` pins `pydantic-core==2.50.0` + runtime version check); `lto = "fat"`, `strip = true`. |
| **[`pyca/cryptography`](https://github.com/pyca/cryptography/blob/main/.github/workflows/wheel-builder.yml)** | `maturin>=1.14.1,<2`, `pyo3 = { version = "0.29", features = ["abi3", "abi3t"] }`, `locked = true`, PEP 639 `license-files` | Builds `abi3-py39`, `abi3-py311`, `cp314t`, `cp315t` (`abi3t-py315`), `pp311` across `manylinux2014`/`2_28`/`2_34`, `musllinux_1_2` (`x86_64`, `aarch64`), `macos-arm64`, `windows-x64`, `windows-11-arm` | `Free Threading :: 3 - Stable` classifier; [`wheel-smoketest`](https://github.com/pyca/cryptography/blob/main/.github/actions/wheel-smoketest/action.yml) installs and tests every built wheel via `uv` + `pip`. |
| **[`pola-rs/polars`](https://github.com/pola-rs/polars/blob/main/py-polars/runtime/polars-runtime-32/Cargo.toml)** | `maturin>=1.15.0`, `pyo3` with `abi3-py311`, `abi3t-py315`, `extension-module`, `multiple-pymethods` | Split `polars` pins `polars-runtime-32 == 2.2.0` (`rt64`/`rtcompat` extras); mypy + `pyrefly` ignore `_polars_runtime_*` | Demonstrates exact-pinned split runtime wheel + PEP 803 `abi3t-py315` adoption. |
| **[`ijl/orjson`](https://github.com/ijl/orjson/blob/master/Cargo.toml)** | `maturin>=1,<2`, raw `pyo3-ffi = "0.29"` (no high-level `pyo3`), `edition = "2024"`, `resolver = "3"` | Hand-written `.pyi` in `pysrc/`; `panic = "abort"`, `lto = "fat"` | Only uses `pyo3-ffi` directly; `python-source = "pysrc"` isolates Python facade/stubs. |
| **[`huggingface/tokenizers`](https://github.com/huggingface/tokenizers/blob/main/bindings/python/Cargo.toml)** | `maturin>=1.0,<2.0`, `pyo3 = { version = "=0.29", features = ["macros", "extension-module", "abi3-py311", "experimental-inspect"] }` | Early production adopter of `experimental-inspect`; `ty==0.0.102` and `ruff` in dev group | Uses `uv` index routing for CPU `torch` and PyO3 native introspection for stubs. |
| **[`developmentseed/obstore`](https://github.com/developmentseed/obstore/blob/main/obstore/Cargo.toml)** | `maturin>=1.14.0,<2.0`, feature-gated `abi3-py311` and `abi3t-py315`, `module-name = "obstore._obstore"` | `pytest-run-parallel>=0.3.0; python_version>='3.13'`; `mypy --mypy-only-local-stub` + `pyright` | Mixes `maturin-import-hook` in dev deps and dual type checking against `.pyi` stubs. |
| **[`delta-io/delta-rs`](https://github.com/delta-io/delta-rs/blob/main/python/Cargo.toml)** | `maturin>=1,<2`, `pyo3 = { version = "0.30", features = ["extension-module", "abi3", "abi3-py311"] }`, `edition = "2024"` | Explicit `[tool.uv] required-version = ">=0.13.4"` (eMudhra CA distrust); `mypy` with `mypy_path = "./stubs"` | Explicitly accounts for `win32` `ARM64` wheel availability in `pyproject.toml`. |

### Failure Modes, Incidents & Empirical Evidence

- **Trail of Bits `abi3audit` PyPI audit (2022):** Trail of Bits' ecosystem scan reported in [*"ABI compatibility in Python: How hard could it be?"*](https://blog.trailofbits.com/2022/11/15/python-wheels-abi-abi3audit/) (summarized via web search and documented in [`pypa/abi3audit`](https://github.com/pypa/abi3audit/blob/main/README.md)) found that among valid `abi3` PyPI packages, **15%** (~1 in 6) had ABI version violations (using symbols stabilized in newer Python versions than the wheel tag promised) and **3.1%** (~1 in 30) had outright ABI violations (non-`abi3` symbols inside `abi3`-tagged wheels), creating crash and memory-corruption exposure.
- **PyO3 & Maturin security advisories (`2024–2026`):**
  - `RUSTSEC-2026-0176` (`>=0.24.0, <0.29.0`, fixed `0.29.0`): Out-of-bounds read in `PyList`/`PyTuple` `nth`/`nth_back` iterators via unchecked `usize` arithmetic.
  - `RUSTSEC-2026-0177` (`>=0.15.0, <0.29.0`, fixed `0.29.0`): Missing `Sync` bound on `PyCFunction::new_closure`, allowing data races under free-threaded Python.
  - `RUSTSEC-2026-0013` (`>=0.28.0, <0.28.2`, fixed `0.28.2`): Type confusion when accessing data on subclasses of native types with `abi3` on Python 3.12+.
  - `RUSTSEC-2025-0020` (`<0.24.1`, fixed `0.24.1`): Buffer over-read in `PyString::from_object` on non-NUL-terminated strings.
  - `RUSTSEC-2024-0409` (`0.23.0–0.23.2`, fixed `0.23.3`): Modifying `PYO3_CONFIG_FILE` failed to trigger Cargo rebuilds, mislinking multi-target wheels.
  - `RUSTSEC-2024-0378` / `CVE-2024-9979` (`>=0.22.0, <0.22.4`, fixed `0.22.4`): Use-after-free on borrowed weakref reads.
  - `RUSTSEC-2026-0285` (`rustls`) and the eMudhra CA compromise: Both patched in [`maturin 1.16.0`](https://github.com/PyO3/maturin/blob/main/Changelog.md) (`2026-10-29`).
  *Implication:* The repository's `pyo3 = "0.30.1"` and `maturin = "1.16.0"` pins sit above every advisory above, while `cargo-deny` (`rust:security`) enforces future coverage.
- **`pyo3-stub-gen` `0.15.0–0.17.1` LGPL dependency incident:** [`Jij-Inc/pyo3-stub-gen`'s README](https://github.com/Jij-Inc/pyo3-stub-gen/blob/main/README.md) documents that `0.15.0–0.17.1` unintentionally pulled in an LGPL dependency; `0.17.2` removed it and yanked those versions.
- **CentOS 7 (`manylinux2014`) EOL (`2024-06-30`):** [`pypa/manylinux`](https://github.com/pypa/manylinux/blob/main/README.rst) notes CentOS 7 reached EOL on `2024-06-30`, yet [`PyO3/maturin-action/src/index.ts`](https://github.com/PyO3/maturin-action/blob/v1/src/index.ts) still maps `manylinux: auto` on `x86_64` and `aarch64` to `manylinux2014` `:latest` images.
- **Stripped-binary blind spot in `abi3audit`:** [`pypa/abi3audit/README.md`](https://github.com/pypa/abi3audit/blob/main/README.md) warns that stripping a wheel's symbol table can hide inlined non-`abi3` symbols (such as `_Py_DECREF`) from audit.
- **Legacy `extension-module` feature vs workspace binaries/tests:** Enabling `pyo3/extension-module` unconditionally disables `libpython` linking for `cargo test` and auxiliary binaries (`stub_gen`), causing linker failures on macOS and Linux ([PyO3 Building & Distribution Guide](https://github.com/PyO3/pyo3/blob/main/guide/src/building-and-distribution.md)).

### What Changed in the Last 12 Months (`Nov 2025 – Nov 2026`)

1. **Free-threaded Python `abi3t` standardized (`2026`):** [PEP 803](https://github.com/python/peps/blob/main/peps/pep-0803.rst) was accepted on `2026-03-30` for Python 3.15; PyO3 `0.29`–`0.30.1` (`2026-10-14`) and `maturin` `1.14`–`1.16.0` (`2026-10-29`) shipped `abi3t` + Python 3.15.0 final support.
2. **PyO3 ergonomics and safety shifts (`0.28`–`0.30.1`):** PyO3 `0.28+` defaulted to `gil_used = false`; `0.29+` adopted Windows `raw-dylib` linking; `0.30` dropped Python 3.8, bumped MSRV to Rust `1.85`, added `meson-python` build files, and expanded `experimental-inspect` (`__all__`, `disjoint_base`, `pyprotocol!`).
3. **`maturin` `1.13`–`1.16.0` packaging & security updates:** Added automatic PEP 770 CycloneDX SBOMs, mixed-project stub generation, default `__pycache__` exclusion, PEP 639 `License-File` sdist root placement, `actions/attest` v4 in `generate-ci`, and `RUSTSEC-2026-0285`/eMudhra CA fixes.
4. **Companion tools (`2026`):** `pyo3-stub-gen` reached `0.23.3` (`2026-11-20`); `abi3audit` released `v0.0.26` (`2026-01-23`) with `abi3t` support in progress (`pypa/abi3audit#233`); `maturin-action` reached `v1.51.0` (`2026-04-09`).

### Verified Primary Sources & General References

| Source / Spec | Type | Version / Date | Accessed | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`PyO3/pyo3` Releases & `CHANGELOG.md`** | Release / Changelog | `v0.30.1` (`2026-10-14` UTC) | `2026-11-24` | <https://github.com/PyO3/pyo3/releases.atom> | Latest PyO3 version, Python 3.15 final, Python 3.8 drop, MSRV `1.85`, `experimental-inspect`. |
| **PyO3 Building & Distribution Guide** | Official Docs | `main` | `2026-11-24` | <https://github.com/PyO3/pyo3/blob/main/guide/src/building-and-distribution.md> | `PYO3_BUILD_EXTENSION_MODULE`, `PYO3_USE_RAW_DYLIB`, `abi3`/`abi3t` guidance, cross-compiling. |
| **PyO3 Free-Threading Guide** | Official Docs | `main` | `2026-11-24` | <https://github.com/PyO3/pyo3/blob/main/guide/src/free-threading.md> | `gil_used = false` default since `0.28`, opt-out macro, `GILProtected` removal. |
| **PyO3 Type Stub & Migration Guides** | Official Docs | `main` | `2026-11-24` | <https://github.com/PyO3/pyo3/blob/main/guide/src/type-stub.md> | `experimental-inspect`, `pyo3-introspection`, WIP `#5137` limits, `pyprotocol!`. |
| **`PyO3/maturin` Releases & `Changelog.md`** | Release / Changelog | `v1.16.0` (`2026-10-29`) | `2026-11-24` | <https://github.com/PyO3/maturin/releases.atom> | Latest maturin version, `abi3t` (`1.14.0`), default `__pycache__` exclude, PEP 639/740, `RUSTSEC-2026-0285`. |
| **`maturin` Project Layout, Config, Distribution, Metadata & SBOM Guides** | Official Docs | `main` | `2026-11-24` | <https://github.com/PyO3/maturin/blob/main/guide/src/project_layout.md> | Mixed `python-source`, `module-name`, `py.typed`, PEP 770 CycloneDX SBOMs (`sbom.md`), MSRV & Cargo lockfile v4. |
| **`PyO3/maturin-action` Releases & Source** | Action / Code | `v1.51.0` (`2026-04-09`) | `2026-11-24` | <https://github.com/PyO3/maturin-action/blob/v1/src/index.ts> | `node24` runtime, `manylinux: auto` -> `manylinux2014` mapping, unpinned `maturin-version` fallback. |
| **`Jij-Inc/pyo3-stub-gen` Releases & README** | Release / Docs | `0.23.3` (`2026-11-20` UTC) | `2026-11-24` | <https://github.com/Jij-Inc/pyo3-stub-gen/blob/main/README.md> | Latest release, min Python 3.10, `0.15.0–0.17.1` LGPL yank history. |
| **`pypa/abi3audit` Releases & README** | Release / Docs | `v0.0.26` (`2026-01-23`) | `2026-11-24` | <https://github.com/pypa/abi3audit/blob/main/README.md> | Latest release, min Python 3.10, stripped-symbol-table limitation, PyPI `abi3` risks. |
| **`pypa/manylinux` README** | Official Docs | `main` | `2026-11-24` | <https://github.com/pypa/manylinux/blob/main/README.rst> | CentOS 7 (`manylinux2014`) `2024-06-30` EOL; `manylinux_2_28`/`2_34`/`musllinux_1_2` tags. |
| **PEP 384, 561, 600, 639, 656, 770, 779, 803** | Python PEPs | Final (`2009`–`2026-03-30`) | `2026-11-24` | <https://github.com/python/peps/blob/main/peps/pep-0803.rst> | `abi3`, `py.typed`, `manylinux`, `license-files`, `musllinux`, wheel SBOMs, free-threading, `abi3t`. |
| **`astral-sh/uv` Cache Docs** | Official Docs | `main` | `2026-11-24` | <https://github.com/astral-sh/uv/blob/main/docs/concepts/cache.md> | Default editable cache heuristic, `[tool.uv] cache-keys`, `uv cache prune --ci`. |
| **`PyO3/setuptools-rust` Changelog** | Changelog | `1.13.0` (`2026-06-27`) | `2026-11-24` | <https://github.com/PyO3/setuptools-rust/blob/main/CHANGELOG.md> | `PYO3_BUILD_EXTENSION_MODULE` adoption and free-threaded support in `setuptools-rust`. |
| **`pydantic/pydantic-core` & `pydantic`** | OSS Repo | `main` | `2026-11-24` | <https://github.com/pydantic/pydantic-core/blob/main/pyproject.toml> | Split package pinning, PEP 639, `cdylib`+`rlib`, manual `.pyi`, `[tool.uv] package = false`. |
| **`pyca/cryptography`** | OSS Repo | `main` | `2026-11-24` | <https://github.com/pyca/cryptography/blob/main/.github/workflows/wheel-builder.yml> | `abi3`+`abi3t` dual build matrix, `musllinux` `aarch64`, `windows-11-arm`, `wheel-smoketest`. |
| **`pola-rs/polars`** | OSS Repo | `main` | `2026-11-24` | <https://github.com/pola-rs/polars/blob/main/py-polars/runtime/polars-runtime-32/Cargo.toml> | Split `polars-runtime-32` exact pin + `abi3-py311`/`abi3t-py315`. |
| **`ijl/orjson`** | OSS Repo | `master` | `2026-11-24` | <https://github.com/ijl/orjson/blob/master/Cargo.toml> | Raw `pyo3-ffi`, `edition = "2024"`, `resolver = "3"`, `pysrc/` stubs. |
| **`huggingface/tokenizers`** | OSS Repo | `main` | `2026-11-24` | <https://github.com/huggingface/tokenizers/blob/main/bindings/python/Cargo.toml> | Production `experimental-inspect` adoption and `ty` in dev dependencies. |
| **`developmentseed/obstore`** | OSS Repo | `main` | `2026-11-24` | <https://github.com/developmentseed/obstore/blob/main/obstore/Cargo.toml> | Feature-gated `abi3-py311`/`abi3t-py315`, `pytest-run-parallel`, dual `mypy`+`pyright`. |
| **`delta-io/delta-rs`** | OSS Repo | `main` | `2026-11-24` | <https://github.com/delta-io/delta-rs/blob/main/python/Cargo.toml> | `pyo3 0.30` + `abi3-py311`, `uv >= 0.13.4` pin, Windows ARM64 handling. |
| **Trail of Bits `abi3audit` Blog** *(general reference via search)* | Security Blog | `2022-11-15` | `2026-11-24` | <https://blog.trailofbits.com/2022/11/15/python-wheels-abi-abi3audit/> | 15% ABI version violations and 3.1% outright ABI violations across valid PyPI `abi3` packages. |

#### Unverified Leads

- **`developmentseed/obstore` wheel-release workflow:** Attempted to fetch `.github/workflows/python-release.yml`, which returned `404`; `obstore`'s `abi3`/`abi3t` setup was verified directly from `obstore/Cargo.toml`, `obstore/pyproject.toml`, and root `pyproject.toml`, so no workflow-level claims are made for `obstore`.
- **`pypa/abi3audit#233` (`abi3t` support) live merge status:** GitHub search surfaced PR `#233` (*"Add support for abi3t extensions and wheels"*), and `releases.atom` confirms `v0.0.26` (`2026-01-23`) is the latest release (predating PEP 803's `2026-03-30` acceptance). Direct GitHub API inspection of PR `#233`'s current state returned HTTP `403` (anonymous rate limit).
- **PyO3 RustSec advisories (`RUSTSEC-2026-0176`, `0177`, `0013`, `RUSTSEC-2025-0020`, `RUSTSEC-2024-0409`, `0378` / `CVE-2024-9979`) & alternative tool dates (`Cython 3.3.1`, `nanobind 3.1.0`, `scikit-build-core 1.0.0`, `meson-python 0.22.1`):** Summarized from web-search results grounding `rustsec.org` and GitHub releases rather than raw advisory-file fetches in this session; exact version bounds (`>=0.30.1` for `pyo3` and `1.16.0` for `maturin`) were verified directly against `PyO3/pyo3` and `PyO3/maturin` changelogs.

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts

- `blocks/python-ext/block.toml`, `blocks/python-ext/tools.toml.jinja`, `blocks/python-ext/mise.toml.jinja`, `blocks/python-ext/env.toml.jinja`, `blocks/python-ext/ci/{quality,functional,build}.yml.jinja`
- `template/.config/mise/config.toml.jinja`, `template/.config/mise/conf.d/{% if 'python-ext' in enabled_blocks %}python-ext.toml{% endif %}.jinja`
- `template/{% if enabled_blocks | select('in', ['cli', 'python-ext', 'wasm']) | list %}crates{% endif %}/{% if 'python-ext' in enabled_blocks %}python-ext{% endif %}/{Cargo.toml.jinja,pyproject.toml.jinja,README.md.jinja,src/lib.rs.jinja,src/bin/stub_gen.rs.jinja,tests/test_native.py.jinja}`
- `template/{% if enabled_blocks | select('in', ['cli', 'python-ext', 'wasm']) | list %}crates{% endif %}/{% if 'python-ext' in enabled_blocks %}python-ext{% endif %}/python/{{ package_name }}_core/{__init__.py.jinja,_native/__init__.pyi,py.typed}`
- `template/{% if 'rust' in enabled_blocks %}Cargo.toml{% endif %}.jinja`, `template/{% if 'rust' in enabled_blocks %}rust-toolchain.toml{% endif %}.jinja`, `template/{% if 'rust' in enabled_blocks %}deny.toml{% endif %}.jinja`
- `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja`, `template/{% if 'python' in enabled_blocks %}{{ block_folders['python'] }}{% endif %}/src/{{ package_name }}/stats.py.jinja`, `template/{% if 'python' in enabled_blocks %}{{ block_folders['python'] }}{% endif %}/tests/unit/{% if 'python-ext' in enabled_blocks %}test_native.py{% endif %}.jinja`
- `blocks/python/{block.toml,mise.toml.jinja,tools.toml.jinja,ci/{quality,functional,build,e2e}.yml.jinja}`, `template/.config/mise/tasks/{% if 'python' in enabled_blocks %}python{% endif %}/{lint,format}.jinja`
- `blocks/rust/{block.toml,mise.toml.jinja,tools.toml.jinja,ci/{quality,functional,build}.yml.jinja}`, `blocks/oci/mise.toml.jinja`
- `includes/ci.jinja`, `template/.github/workflows/{ci,nightly,release}.yml.jinja`
- `template/.config/mise/tasks/release/{build,stamp}.jinja`, `template/.config/mise/tasks/repo/gen.jinja`, `template/.config/mise/tasks/template/{% if size != 'general' %}strip{% endif %}.jinja`
- `template/{% if 'oci' in enabled_blocks %}Dockerfile{% endif %}.jinja`, `template/{% if enabled_blocks | select('in', ['web', 'api', 'desktop']) | list %}apps{% endif %}/{% if 'api' in enabled_blocks %}api{% endif %}/Dockerfile.jinja`
- `template/REUSE.toml.jinja`, `.config/agents.toml`, `template/.agents/skills/{% if 'rust' in enabled_blocks %}rust{% endif %}/SKILL.md.jinja`, `copier.yml`, `extensions/{blocks,versions}.py`
- `tests/integration/test_render_structure.py` (`TestPythonExtBlock`, lines `989–1049`), `tests/renders/test_render_verbs.py` (`TestBindingAndCliVerbs`, lines `563–608`), `tests/snapshots/polyglot/crates/python-ext/*`, `tests/snapshots/polyglot/.config/mise/conf.d/python-ext.toml`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Workspace & editable `uv` caching** | Mixed layout (`python-source` + private `_native`) inside `uv` + Cargo workspaces; `cache-keys` covers binding + sibling + root `Cargo.{toml,lock}`. | `crates/python-ext` is a `uv` workspace member (`template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja:146-153`) with `PYO3_PYTHON` pinned to `.venv` (`blocks/python-ext/env.toml.jinja:7`) and `wait_for = ["rust:setup"]` (`blocks/python/mise.toml.jinja:16`), but `[tool.uv] cache-keys` (`crates/python-ext/pyproject.toml.jinja:43-50`) omits root `Cargo.toml` and `Cargo.lock`. | Minor (`G2`) | Adding `../../Cargo.toml` and `../../Cargo.lock` prevents stale `.so`/`.pyd` after Renovate bumps `pyo3` or core deps with negligible hash cost. |
| **Stable ABI (`abi3`) & free-threading (`abi3t`)** | Enable `abi3-py<min>` plus `abi3t-py315` for Python `3.15+` dual GIL/no-GIL support; verify thread safety under free-threading. | `Cargo.toml.jinja:83` enables only `abi3-py{{ floor }}` (`abi3-py311`), even though `extensions/versions.py:45` ships `3.14` and `3.15` in `PYTHON_VERSIONS`. `lib.rs.jinja:19-56` uses `frozen` `Stats` and `py.detach`, so Rust code is thread-safe, but no `abi3t` feature or `Free Threading` classifier is configured. | Moderate (`G4`) | Enabling `abi3t-py315` now readies source/3.15t builds; expanding release matrices adds runner minutes and awaits `abi3audit` PR `#233`. |
| **`extension-module` & Windows linking** | Rely on `PYO3_BUILD_EXTENSION_MODULE` (`maturin >= 1.9.4`) and PyO3 `0.29+` `raw-dylib` rather than Cargo features. | `Cargo.toml.jinja:83` and `crates/python-ext/Cargo.toml.jinja:20-31` omit `extension-module` and `generate-import-lib`; `stub_gen` binary and `cargo test` link cleanly alongside `cdylib` (`crate-type = ["cdylib", "rlib"]`). | None | Correctly avoids breaking `cargo test` and `stub_gen` while `maturin build` isolates extension linking. |
| **Wheel quality, `abi3audit` & release gates** | Run `abi3audit --strict`, `twine check --strict`, `check-wheel-contents`, `pydistcheck`, `validate-pyproject`, and built-wheel tests across every release wheel. | `blocks/python-ext/mise.toml.jinja:61-68` runs `twine`, `check-wheel-contents`, `abi3audit --strict`, and `import <pkg>_core` (not `pydistcheck`, not `pytest`), while `ci/build.yml.jinja:24-47` (`python-ext-wheels`) and `release.yml.jinja:90-136` (`wheels`) upload raw `maturin-action` artifacts without any of those checks or smoketests. `python/lint.jinja:18-19` checks root `pyproject.toml` (and `{{ py_dir }}/pyproject.toml` when `py_dir != '.'`), skipping `crates/python-ext/pyproject.toml`. | Major (`G3`) | Running checks on every release wheel adds seconds per job and catches platform-specific Windows/macOS/musl ABI or packaging regressions before PyPI upload. |
| **Linux `manylinux` & cross-platform wheel targets** | Target supported `manylinux` (`manylinux_2_28`+, not EOL CentOS 7 `manylinux2014`) plus `musllinux_1_2` (`x86_64`, `aarch64`), macOS, and Windows. | `includes/ci.jinja:69-76` builds `linux-x86_64`, `linux-aarch64`, `musllinux-x86_64` (`musllinux_1_2`), `macos-arm64`, `macos-x86_64`, `windows-x64` using `manylinux: "auto"` (which `maturin-action` maps to `manylinux2014` on `x86_64`/`aarch64`). Omits `musllinux-aarch64` despite dual-arch `linux/arm64` OCI publishing (`includes/ci.jinja:405`). | Moderate (`G5`) | Switching to `2_28` drops EOL CentOS 7 (requires `glibc >= 2.28`, e.g. Debian 10+/Ubuntu 20.04+); adding `musllinux-aarch64` restores ARM64 Alpine parity. |
| **CI build-tool pinning** | Pin exact `maturin` version in CI to match `mise` / lockfile pins and Renovate cooldowns. | `blocks/python-ext/tools.toml.jinja:9` pins `1.16.0`, and `pyproject.toml.jinja:13` sets `>=1.16,<2`, but `blocks/python-ext/ci/build.yml.jinja:42-47` and `release.yml.jinja:113-125` invoke `PyO3/maturin-action` without `maturin-version`, fetching from `main` manifest / `latest`. | Moderate (`G6`) | Reading `maturin` version from `.config/mise/conf.d/python-ext.toml` keeps `mise`, Renovate, and `maturin-action` aligned. |
| **PEP 639 licenses & PEP 770 wheel SBOMs** | Declare PEP 639 `license` + `license-files`; rely on `maturin` automatic PEP 770 CycloneDX SBOMs alongside release attestations. | `crates/python-ext/pyproject.toml.jinja:22` sets `license = "Apache-2.0"` but omits `license-files = ["LICENSE", "NOTICE"]` (unlike root `pyproject.toml.jinja:33`), even though `repo:gen` copies `LICENSE` and `NOTICE` into `crates/*/` (`repo/gen.jinja:254-270`). `maturin 1.16.0` emits PEP 770 SBOMs automatically; `release.yml.jinja:485` adds SPDX 3.0 asset SBOMs. | Minor (`G1`) | Adding `license-files = ["LICENSE", "NOTICE"]` preserves Apache-2.0 Sec 4 `NOTICE` in PEP 639 wheel/sdist metadata without changing `repo:gen`. |
| **Type stubs (`.pyi` & `py.typed`)** | Ship `py.typed` + committed `.pyi` stubs drift-checked in CI; watch `experimental-inspect` maturity. | `pyo3-stub-gen` (`0.23.3`) writes `_native/__init__.pyi`; `python-ext:stubs --check` checks formatted parity via `STUB_GEN_ROOT` scratch dir (`blocks/python-ext/mise.toml.jinja:25-40`); `py.typed` present; `REUSE.toml.jinja:26-27` covers `.pyi` & `py.typed`. | Intentional (`G10`) | Keeps stable stub generation with docstrings while `experimental-inspect` (`PyO3/pyo3#5137`) stabilizes upstream. |
| **Split pure-Python fallback, `fast` extra & PyPI Trusted Publishing** | Pure-Python fallback tested with and without native wheel; `.github/SECRETS.md` lists every PyPI Trusted Publisher; consider version coupling on split packages. | `stats.py.jinja:50-57` sets `NATIVE` cleanly and `test_native.py.jinja` tests parity and fallback; `release.yml.jinja:294-300` publishes both `<slug>` and `<slug>-core` via OIDC. However, `repo/gen.jinja:625-626` documents only one `pypi` publisher in `.github/SECRETS.md`, and `pyproject.toml.jinja:68` leaves `fast = ["<slug>-core"]` unpinned. | Moderate (`G7`) | Unpinned `fast` avoids `gitversioned` sdist/lockfile complexity, but first PyPI release fails if `<slug>-core` Trusted Publisher is forgotten in PyPI settings. |
| **OCI containers & `template:strip`** | Install platform `-core` wheel into hardened image if present; keep clean strip lifecycle. | `Dockerfile.jinja:48-57` and `apps/api/Dockerfile.jinja:46-55` install `<slug>-core` from `/dist` with pure-Python fallback; `template:strip` (`strip.jinja:68-78`) runs `cargo update` then `python-ext:stubs` and preserves empty `_native` module with `let _ = module;` (`lib.rs.jinja:72`). | None | Well-integrated across `oci`, `api`, and `template:strip`; no gap found. |
| **`mise` tool backend naming** | Prefer canonical `pypi:` backend name over `pipx:` alias (`mise` docs). | `blocks/python-ext/tools.toml.jinja:11` now uses `"pypi:abi3audit" = "0.0.26"` (migrated from `pipx:` in baseline). | Resolved (`G8`) | Already aligned with canonical `pypi:` backend; no `uvx_args` conflict. |
| **`[tool.maturin]` `strip`, `locked` & `exclude`** | Run `abi3audit` before stripping; use `--locked` in builds; omit redundant defaults. | `crates/python-ext/pyproject.toml.jinja:36-40` omits `strip = true` and `locked = true`, keeps `__pycache__` exclude. | Intentional (`G9`) | Keeping binaries unstripped preserves symbol tables for `abi3audit`; setting `locked = true` in `pyproject.toml` would break `copier copy` (`uv lock` runs before `cargo generate-lockfile` at `copier.yml:54-64`). |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

An ideal `python-ext` block binds a shared Rust core crate into a self-contained, type-annotated `-core` wheel that builds incrementally inside `uv` locally, ships portable `abi3` (and `abi3t`-ready) wheels for every target platform, and verifies ABI compliance and runtime behavior on every built wheel before PyPI publication.

- **Mixed private-submodule layout with committed, drift-checked `.pyi` stubs:** Isolate compiled artifacts under `python/<pkg>_core/_native` via `[tool.maturin] python-source` and `module-name` ([maturin Project Layout](https://github.com/PyO3/maturin/blob/main/guide/src/project_layout.md)), pair with [PEP 561](https://github.com/python/peps/blob/main/peps/pep-0561.rst) `py.typed`, and gate `.pyi` drift in CI via [`pyo3-stub-gen`](https://github.com/Jij-Inc/pyo3-stub-gen/blob/main/README.md) until PyO3's `experimental-inspect` stabilizes.
- **Complete `uv` editable cache invalidation:** Enumerate the binding manifest, binding Rust sources, sibling core crate, and root workspace `Cargo.toml` + `Cargo.lock` in `[tool.uv] cache-keys` ([`uv` Cache Docs](https://github.com/astral-sh/uv/blob/main/docs/concepts/cache.md)) so Renovate bumps and core edits never leave stale editable extensions.
- **Feature-free extension linking plus dual `abi3`/`abi3t` readiness:** Rely on `maturin`'s automatic `PYO3_BUILD_EXTENSION_MODULE` and PyO3 `0.29+` `raw-dylib` ([PyO3 Building & Distribution](https://github.com/PyO3/pyo3/blob/main/guide/src/building-and-distribution.md)) so `cargo test` and `stub_gen` link cleanly alongside `cdylib`, while pairing [PEP 384](https://github.com/python/peps/blob/main/peps/pep-0384.rst) `abi3` with [PEP 803](https://github.com/python/peps/blob/main/peps/pep-0803.rst) `abi3t-py315` readiness.
- **Supported Linux baselines over EOL containers:** Build portable Linux wheels on `manylinux_2_28` (replacing CentOS 7 `manylinux2014`, EOL `2024-06-30` per [`pypa/manylinux`](https://github.com/pypa/manylinux/blob/main/README.rst)) and `musllinux_1_2` for both `x86_64` and `aarch64`.
- **Pinned CI `maturin` builds with PEP 639/770 metadata:** Pass the pinned `maturin-version` to [`PyO3/maturin-action`](https://github.com/PyO3/maturin-action/blob/v1/src/index.ts), declare [PEP 639](https://github.com/python/peps/blob/main/peps/pep-0639.rst) `license-files` explicitly alongside `repo:gen`'s `LICENSE`/`NOTICE` copies, and ship [`maturin`'s automatic PEP 770 CycloneDX wheel SBOMs](https://github.com/PyO3/maturin/blob/main/guide/src/sbom.md).
- **Pre-publish verification on every platform wheel and dual publisher hygiene:** Validate workspace `pyproject.toml` files in lint, verify every platform wheel with unstripped [`abi3audit --strict`](https://github.com/pypa/abi3audit/blob/main/README.md), `twine`, `check-wheel-contents`, `pydistcheck`, and an isolated smoketest ([`cryptography` `wheel-smoketest`](https://github.com/pyca/cryptography/blob/main/.github/actions/wheel-smoketest/action.yml)), and document both PyPI Trusted Publishers in `.github/SECRETS.md`.

#### 2. Directory & File Structure: Current vs. Ideal

Conditional scope (`Blk`): omitted at generator root and in `general`, `python`, `rust`, and `web` sizes; active in `polyglot` only when both `rust` and `python` are enabled (with `oci`/`api` Dockerfiles installing the wheel conditionally).

```text
Current Repo Setup (2026-11-27)                        Ideal Target Setup
────────────────────────────────────────────────────   ────────────────────────────────────────────────────
blocks/python-ext/                                     blocks/python-ext/
├── block.toml                  [keep]                 ├── block.toml                  [keep]
├── env.toml.jinja              [keep]                 ├── env.toml.jinja              [keep]
├── tools.toml.jinja            [resolved - G8]        ├── tools.toml.jinja            [keep: pypi:abi3audit]
├── mise.toml.jinja             [change - G3]          ├── mise.toml.jinja             [change - G3: pydistcheck + wheel pytest]
└── ci/                                                └── ci/
    ├── quality.yml.jinja       [keep]                     ├── quality.yml.jinja       [keep]
    ├── functional.yml.jinja    [keep]                     ├── functional.yml.jinja    [keep]
    └── build.yml.jinja         [change - G3, G6]          └── build.yml.jinja         [change - G3, G6: pin maturin + smoketest]
includes/ci.jinja               [change - G5]          includes/ci.jinja               [change - G5: 2_28 + musllinux-aarch64; Q - OQ1, OQ2]
template/                                              template/
├── Cargo.toml.jinja            [change - G4]          ├── Cargo.toml.jinja            [change - G4: add abi3t-py315; Q - OQ1]
├── pyproject.toml.jinja        [question - OQ3]       ├── pyproject.toml.jinja        [keep or pin - OQ3]
├── crates/python-ext/          (conditional)          ├── crates/python-ext/          (conditional)
│   ├── Cargo.toml.jinja        [keep]                 │   ├── Cargo.toml.jinja        [keep: no extension-module feature]
│   ├── pyproject.toml.jinja    [change - G1, G2, G4]  │   ├── pyproject.toml.jinja    [change - G1, G2, G4; keep - G9]
│   ├── README.md.jinja         [keep]                 │   ├── README.md.jinja         [keep]
│   ├── src/lib.rs.jinja        [keep]                 │   ├── src/lib.rs.jinja        [keep]
│   ├── src/bin/stub_gen.rs.jinja [keep - G10]         │   ├── src/bin/stub_gen.rs.jinja [keep - G10]
│   ├── python/<pkg>_core/                             │   ├── python/<pkg>_core/
│   │   ├── __init__.py.jinja   [keep]                 │   │   ├── __init__.py.jinja   [keep]
│   │   ├── py.typed            [keep]                 │   │   ├── py.typed            [keep]
│   │   └── _native/__init__.pyi [keep - G10]          │   │   └── _native/__init__.pyi [keep - G10]
│   └── tests/test_native.py.jinja [keep]              │   └── tests/test_native.py.jinja [keep]
├── <py>/src/<pkg>/stats.py.jinja [question - OQ3]     ├── <py>/src/<pkg>/stats.py.jinja [keep or guard - OQ3]
├── <py>/tests/unit/test_native.py.jinja [keep]        ├── <py>/tests/unit/test_native.py.jinja [keep]
├── .config/mise/                                      ├── .config/mise/
│   ├── config.toml.jinja       [keep]                 │   ├── config.toml.jinja       [keep]
│   ├── conf.d/python-ext.toml.jinja [keep]            │   ├── conf.d/python-ext.toml.jinja [keep]
│   └── tasks/                                         │   └── tasks/
│       ├── python/lint.jinja   [change - G3]          │       ├── python/lint.jinja   [change - G3: check member pyprojects]
│       └── repo/gen.jinja      [change - G7]          │       └── repo/gen.jinja      [change - G7: dual PyPI in SECRETS.md]
├── .github/workflows/                                 ├── .github/workflows/
│   └── release.yml.jinja       [change - G3, G6]      │   └── release.yml.jinja       [change - G3, G6; Q - OQ1]
└── Dockerfile.jinja + apps/api/ [keep]                └── Dockerfile.jinja + apps/api/ [keep]
tests/                                                 tests/
├── integration/test_render_structure.py [update]      ├── integration/test_render_structure.py [update: G1, G2, G4, G5, G6]
├── renders/test_render_verbs.py [keep]                ├── renders/test_render_verbs.py [keep: verifies G3 build/test]
└── snapshots/polyglot/         [refresh]              └── snapshots/polyglot/         [refresh via mise run snapshots]
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

##### Flow Pair 1 — Local Dev, Lint & Wheel Build Loop

Current (As-Is):

```mermaid
flowchart LR
    edit["Rust or Cargo.lock edit"] --> uv["uv sync watches binding and core only"]
    uv --> mat["Editable maturin build with PYO3_PYTHON"]
    mat --> lint["python:lint checks root pyproject only"]
    lint --> stubs["python-ext:stubs check and test-unit"]
    stubs --> build["python-ext:build checks twine, contents, abi3audit, import"]
```

Ideal (Target):

```mermaid
flowchart LR
    edit2["Rust or Cargo.lock edit"] --> uv2["uv sync watches root Cargo.toml and Cargo.lock"]
    uv2 --> mat2["Editable maturin build with PYO3_PYTHON"]
    mat2 --> lint2["python:lint validates all workspace pyprojects"]
    lint2 --> stubs2["python-ext:stubs check and test-unit"]
    stubs2 --> build2["python-ext:build adds pydistcheck and wheel pytest"]
```

##### Flow Pair 2 — CI Wheel Matrix & Release Publication

Current (As-Is):

```mermaid
flowchart LR
    tag["v* tag push"] --> stamp["release:stamp writes tag version"]
    stamp --> wheel["Unpinned maturin-action on manylinux2014 without musl aarch64"]
    wheel --> attest["actions:attest uploads unchecked wheels"]
    attest --> pypi["PyPI OIDC upload with single publisher in SECRETS.md"]
    pypi --> oci["GHCR dual-arch OCI images install wheel or fallback"]
```

Ideal (Target):

```mermaid
flowchart LR
    tag2["v* tag push"] --> stamp2["release:stamp writes tag version"]
    stamp2 --> wheel2["Pinned maturin-version on manylinux_2_28 plus musl aarch64"]
    wheel2 --> verify["Per-wheel abi3audit, twine, check-wheel-contents, smoketest"]
    verify --> attest2["actions:attest after wheel verification passes"]
    attest2 --> pypi2["PyPI OIDC upload with dual publisher doc in SECRETS.md"]
    pypi2 --> oci2["GHCR dual-arch OCI images install wheel or fallback"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Q |
| :--- | :--- | :--- | :--- | :--- |
| `blocks/python-ext/block.toml` | `Block-fragment` | Declares `requires`, `uses`, `verbs`, `paths`, `ignore`; feeds `repo:gen` (`CODEOWNERS`, `filters.yml`, `.gitignore`) and `TestPythonExtBlock`. | Keep as-is. | `—` |
| `blocks/python-ext/tools.toml.jinja` -> `.config/mise/conf.d/python-ext.toml` | `Block-fragment` -> `Seed-once` (`_skip_if_exists`) | Pins `github:PyO3/maturin` (`1.16.0`) and `pypi:abi3audit` (`0.0.26`); feeds `.config/mise/mise.lock` and CI `maturin-version` lookup. | Keep (`pipx:` -> `pypi:` already resolved in baseline). | `G8` *(resolved)* |
| `blocks/python-ext/env.toml.jinja` -> `.config/mise/config.toml` | `Block-fragment` -> `Template-managed` | Pins `PYO3_PYTHON` to `.venv` Python; consumed by `cargo`, `maturin`, `python-ext:stubs`, and `TestPythonExtBlock`. | Keep as-is. | `—` |
| `blocks/python-ext/mise.toml.jinja` -> `.config/mise/config.toml` | `Block-fragment` -> `Template-managed` | Defines `python-ext:stubs`, `:lint`, `:test-unit`, `:build`; enforced by `python-ext-quality`, `python-ext-test`, `python-ext-build`, and `TestBindingAndCliVerbs`. | Add `pydistcheck` and isolated `pytest crates/python-ext/tests` on built wheel in `python-ext:build`. | `G3` |
| `blocks/python-ext/ci/{quality,functional,build}.yml.jinja` -> `.github/workflows/ci.yml` | `Block-fragment` -> `Template-managed` *(protected)* | Runs `python-ext:lint`, cross-OS `test-unit`, `python-ext:build`, and full-matrix `python-ext-wheels`. | Pin `maturin-version` and verify/smoketest every built wheel in `python-ext-wheels`. | `G3`, `G6` |
| `includes/ci.jinja` -> `.github/workflows/{ci,release}.yml` | `Generator-only` -> `Template-managed` *(protected)* | Defines `wheel_targets`, `pipx_endpoints`/`maturin_endpoints`, `python_setup`, and `image_publish` wheel downloads. | Change `manylinux: "auto"` to `"2_28"`, add `musllinux-aarch64`; optionally add `windows-arm64` / `abi3t`. | `G5`, `OQ1`, `OQ2` |
| `template/.github/workflows/release.yml.jinja` | `Template-managed` *(protected)* | Runs `wheels` job (`maturin-action` + sdist + `actions/attest`), `approve`, and `pypi` OIDC publish; tested by `TestPythonExtBlock`. | Pin `maturin-version`; check/smoketest every platform wheel before `attest`; optional `abi3t` build. | `G3`, `G6`, `OQ1` |
| `template/{% if 'rust' in enabled_blocks %}Cargo.toml{% endif %}.jinja` | `Template-managed` *(initial)* / `Project-owned` | Workspace pin for `pyo3 = "0.30.1"` (`abi3-py<min>`) and `pyo3-stub-gen = "0.23.3"`; consumed by `cargo` and `TestPythonExtBlock`. | Add `"abi3t-py315"` feature alongside `"abi3-py<min>"`. | `G4`, `OQ1` |
| `template/.../crates/python-ext/pyproject.toml.jinja` | `Template-managed` | `maturin` PEP 517 metadata, `[tool.maturin]`, and `[tool.uv] cache-keys`; consumed by `uv sync`, `maturin`, `validate-pyproject`. | Add `license-files = ["LICENSE", "NOTICE"]`, `../../Cargo.{toml,lock}` in `cache-keys`, Free Threading classifier; keep unstripped & CLI `--locked`. | `G1`, `G2`, `G4`, `G9` |
| `template/.../crates/python-ext/{Cargo.toml,src/lib.rs,src/bin/stub_gen.rs}.jinja` | `Template-managed` | Defines `cdylib` + `rlib` targets, PyO3 module `_native`, `stub_gen` binary, and `template:demo` cuts (`template:strip`). | Keep as-is (`PYO3_BUILD_EXTENSION_MODULE` + `pyo3-stub-gen`). | `G10` |
| `template/.../crates/python-ext/python/<pkg>_core/{__init__.py.jinja,py.typed,_native/__init__.pyi}` | `Template-managed` + `Derived` (`stubs`) | Public Python facade, PEP 561 marker, and committed `.pyi` stubs; checked by `python-ext:lint`, `ty`, `ruff`, `REUSE.toml`. | Keep as-is (`python-ext:stubs --check` prevents drift). | `G10` |
| `template/.../pyproject.toml.jinja`, `stats.py.jinja`, `tests/unit/test_native.py.jinja` | `Template-managed` | Root `[project.optional-dependencies].fast`, workspace `[tool.uv.sources]`, `NATIVE` fallback, and parity tests. | Decide `fast` version coupling (`OQ3`); keep fallback and parity tests. | `G7`, `OQ3` |
| `template/.config/mise/tasks/{% if 'python' in enabled_blocks %}python{% endif %}/lint.jinja` | `Template-managed` *(protected)* | Runs `validate-pyproject` and `ruff check` under `mise run lint`. | Validate workspace member `pyproject.toml` files (`crates/python-ext`, `apps/api`). | `G3` |
| `template/.config/mise/tasks/repo/gen.jinja` | `Template-managed` *(protected)* -> `Derived` | Generates `crates/python-ext/{LICENSE,NOTICE}`, `.github/SECRETS.md`, `.github/filters.yml`, `.gitignore`. | Add `<slug>-core` PyPI Trusted Publisher checklist item to `.github/SECRETS.md`. | `G7` |
| `template/.../{Dockerfile,apps/api/Dockerfile}.jinja` | `Template-managed` | Installs `<slug>-core` wheel from `/dist` into hardened `dhi.io` runtime image with pure-Python fallback. | Keep as-is. | `—` |
| `tests/integration/test_render_structure.py`, `tests/renders/test_render_verbs.py`, `tests/snapshots/polyglot/**` | `Generator-only` | Regression-tests rendered manifests, `abi3` floor, `PYO3_PYTHON`, committed stubs, and live `python-ext:*` verbs. | Update assertions for `G1`, `G2`, `G4`, `G5`, `G6`; refresh snapshots via `mise run snapshots`. | `G1`–`G6` |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Quick wins and low-risk alignments:** Land `G1` (`license-files`), `G2` (`[tool.uv] cache-keys`), and `G7` (`.github/SECRETS.md` dual PyPI checklist). None alter matrix costs or downstream API behavior, and all three immediately eliminate stale editable builds, missing `NOTICE` metadata, and first-release 403 failures.
- **Structural and template changes:** Apply `G3` (workspace `validate-pyproject`, `pydistcheck` + built-wheel `pytest` in `python-ext:build`, and per-wheel verification/smoketest in `python-ext-wheels` and `release.yml`), `G4` (`abi3t-py315` + Free Threading classifier, plus matrix expansion if `OQ1` picks Option B), `G5` (`manylinux: "2_28"` + `musllinux-aarch64` in `includes/ci.jinja`), and `G6` (pinned `maturin-version` in CI and release). Propagate with `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`, updating `TestPythonExtBlock` and `TestBindingAndCliVerbs` assertions.
- **Backwards compatibility and migration impact:** Downstream repositories absorb template changes via `copier update`. No `copier.yml` `_migrations` script is required because `.config/mise/conf.d/python-ext.toml` is `_skip_if_exists` and already ships `maturin = "1.16.0"` and `pypi:abi3audit = "0.0.26"`. However, adopting `G5` (`manylinux2014` -> `manylinux_2_28`) raises the Linux wheel glibc floor from `2.17` to `2.28`, which requires a `CHANGELOG.md` release/migration note.
- **Cross-topic dependencies and boundaries:**
  - `T07` (`mise` & standard verbs): `.config/mise/` task/config relocation and `pipx:` -> `pypi:` migration already landed in the baseline, resolving `G8`.
  - `T09` / `T10` / `T13` (CI & releases): share `includes/ci.jinja` and `template/.github/workflows/release.yml.jinja` (plus `harden-runner` endpoint lists if wheel checks fetch anything).
  - `T16` (settings & `repo:gen`): shares `template/.config/mise/tasks/repo/gen.jinja` for `.github/SECRETS.md`.
  - `T30` (`python` block): shares `template/.config/mise/tasks/.../python/lint.jinja` and root `pyproject.toml.jinja` (`fast` extra / `OQ3`).
  - `T35` / `T36` (`oci` & `rust` blocks): share `Dockerfile` wheel hooks and root `Cargo.toml.jinja`.
- **What we intentionally keep as-is:** Keep unstripped wheels in `[tool.maturin]` so `abi3audit` retains symbol tables (`G9`), keep `--locked` on the CLI rather than `locked = true` in `pyproject.toml` so `copier copy`'s lockfile order (`uv lock` before `Cargo.lock`) never breaks (`G9`), keep `pyo3-stub-gen` until `PyO3/pyo3#5137` stabilizes (`G10`), keep the split `-core` + pure-Python `NATIVE` fallback, and keep bash 3.2 portability in `blocks/python-ext/mise.toml.jinja`.

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until the reconciliation decisions below are approved.

### Disposition per Gap

| Gap | Proposed Path Forward | Disposition | Stage A Source & Blueprint Ref | Cost to Change | Cost to Leave |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`G1`: PEP 639 `license-files` in binding manifest** | Baseline (`T23`) already added `license-files = ["LICENSE", "NOTICE"]` to `template/.../crates/python-ext/pyproject.toml.jinja:23` and `test_render_structure.py:1409` asserts it. | `Resolved in baseline` | [PEP 639](https://github.com/python/peps/blob/main/peps/pep-0639.rst), [`pydantic-core`](https://github.com/pydantic/pydantic-core/blob/main/pyproject.toml); Blueprint Sec 2 & Sec 4 | Zero. | Already resolved in working baseline. |
| **`G2`: `[tool.uv] cache-keys` omits workspace `Cargo.toml` & `Cargo.lock`** | Add `{ file = "../../Cargo.toml" }`, `{ file = "../../Cargo.lock" }`, and dynamic `block_folders['rust']` to `[tool.uv] cache-keys` in `template/.../crates/python-ext/pyproject.toml.jinja`. | `Locked (D3.2: A)` | [`uv` Cache Docs](https://github.com/astral-sh/uv/blob/main/docs/concepts/cache.md); Blueprint Flow Pair 1 | 2 lines + polyglot snapshot refresh; no migration. | Renovate bumps to `pyo3` or workspace crates leave `.venv` running stale editable `.so`/`.pyd` builds. |
| **`G3`: Release/matrix wheels skip `abi3audit`/`twine`/`pydistcheck`/smoketest** | `T30` already wired `crates/python-ext/pyproject.toml` into `python/lint.jinja:25`. Remaining Stage C adds shared `python-ext:check-wheel` + wheel `pytest` across `blocks/python-ext/mise.toml.jinja`, `ci/build.yml.jinja`, and **protected** `release.yml.jinja` *(confirm layout via `C2`)*. | `Locked (D3.1: A · C2)` *(lint resolved by `T30`)* | [`pypa/abi3audit`](https://github.com/pypa/abi3audit/blob/main/README.md), [`cryptography` `wheel-smoketest`](https://github.com/pyca/cryptography/blob/main/.github/actions/wheel-smoketest/action.yml); Blueprint Flow Pairs 1 & 2 | Edits in 3 files (`mise.toml.jinja`, `ci/build.yml.jinja`, **protected** `release.yml.jinja`) + `self` + `snapshots`. | Windows/macOS/aarch64/musl wheel regressions reach PyPI unchecked. |
| **`G4`: No free-threaded Python (`3.14t` / PEP 803 `abi3t`) feature or wheel strategy** | Enable `abi3t-py315` alongside `abi3-py<min>` in `template/.../Cargo.toml.jinja` and add `"Programming Language :: Python :: Free Threading :: 3 - Stable"` in `template/.../crates/python-ext/pyproject.toml.jinja`; defer wheel-matrix expansion until `abi3audit#233`. | `Locked (D1.2: A)` | [PEP 803](https://github.com/python/peps/blob/main/peps/pep-0803.rst), [PEP 779](https://github.com/python/peps/blob/main/peps/pep-0779.rst), [`cryptography`](https://github.com/pyca/cryptography/blob/main/Cargo.toml), [`polars`](https://github.com/pola-rs/polars/blob/main/py-polars/runtime/polars-runtime-32/Cargo.toml); Blueprint Sec 2 & Sec 4 | 2 lines + polyglot snapshot refresh. | Free-threaded Python `3.14t`/`3.15t` users compile from source or fall back to pure Python despite `3.14`/`3.15` support. |
| **`G5`: `manylinux: auto` uses EOL CentOS 7 (`manylinux2014`); ARM64 targets missing** | Switch `wheel_targets` in `includes/ci.jinja` (**protected** workflow output) from `manylinux: "auto"` to `"2_28"` and add `musllinux-aarch64` (`linux-arm`, `aarch64`, `musllinux_1_2`) + `windows-arm64` (`windows-11-arm`, `aarch64`). | `Locked (D2.1: A, D2.2: B)` | [`pypa/manylinux`](https://github.com/pypa/manylinux/blob/main/README.rst), [`maturin-action`](https://github.com/PyO3/maturin-action/blob/v1/src/index.ts), [`cryptography`](https://github.com/pyca/cryptography/blob/main/.github/workflows/wheel-builder.yml); Blueprint Flow Pair 2 | 4 lines in `includes/ci.jinja` + polyglot snapshot refresh + `CHANGELOG.md` glibc `2.28` note. | Release builds run on EOL CentOS 7 (`2024-06-30`); Alpine ARM64 and Windows ARM64 lack prebuilt `-core` wheels. |
| **`G6`: `PyO3/maturin-action` omits `maturin-version`** | Read the pinned `maturin` version from `.config/mise/conf.d/python-ext.toml` and pass `maturin-version` to `PyO3/maturin-action` in `blocks/python-ext/ci/build.yml.jinja` and **protected** `template/.github/workflows/release.yml.jinja` *(confirm via `C3`)*. | `Locked (D2.3: A · C3)` | [`maturin-action/src/index.ts`](https://github.com/PyO3/maturin-action/blob/v1/src/index.ts); Blueprint Flow Pair 2 | ~6 lines across 2 workflow templates + snapshot refresh. | Release builds bypass `mise` pin and Renovate cooldown, pulling mutable upstream `main` / `latest`. |
| **`G7`: `.github/SECRETS.md` omits `<slug>-core` PyPI Trusted Publisher; `fast` extra unpinned** | Update `template/.config/mise/tasks/repo/gen.jinja` (**protected** `.config/mise/**`) to list both `<slug>` and `<slug>-core` in `.github/SECRETS.md` when `python-ext` is enabled; keep `fast = ["<slug>-core"]` unpinned and document contract. | `Locked (D4.1: A, D4.2: A)` | [`repo/gen.jinja`](../../template/.config/mise/tasks/repo/gen.jinja), [`pydantic`](https://github.com/pydantic/pydantic/blob/main/pyproject.toml); Blueprint Flow Pair 2 | ~3 lines in `repo/gen.jinja` + `self` + snapshots; no migration. | First PyPI release of a `python-ext` repo fails 403 on `<slug>-core` upload due to missing publisher setup. |
| **`G8`: `pipx:abi3audit` uses compatibility alias instead of `pypi:abi3audit`** | Baseline already updated `blocks/python-ext/tools.toml.jinja:11` to `"pypi:abi3audit" = "0.0.26"`. | `Resolved in baseline` | `blocks/python-ext/tools.toml.jinja:11`, `T07` brief ([`07-mise-and-standard-verbs.md`](07-mise-and-standard-verbs.md)); Blueprint Sec 4 | Zero. | Already resolved in working baseline. |
| **`G9`: `[tool.maturin]` omits `strip = true`, `locked = true`, keeps `__pycache__` exclude** | Keep `[tool.maturin]` unstripped for sound `abi3audit` and pass `--locked` on CLI for `copier copy` ordering, then post-strip shipped release wheels after audit *(confirm mechanism via `C1`)*. | `Locked (D3.4: B · C1)` | [`pypa/abi3audit`](https://github.com/pypa/abi3audit/blob/main/README.md), [`copier.yml`](../../copier.yml); Blueprint Sec 5 | Post-audit strip step (`C1`) in `mise.toml.jinja` / release. | Larger wheels if kept unstripped, or missed non-`abi3` symbols if stripped pre-audit. |
| **`G10`: `pyo3-stub-gen` (`0.23.3`) vs PyO3 `experimental-inspect`** | Keep `pyo3-stub-gen` until `PyO3/pyo3#5137` stabilizes and supports non-inline modules; document the migration horizon in `docs/concepts/blocks/python-ext.md`. | `Keep (Document Rationale)` | [PyO3 Type Stub Guide](https://github.com/PyO3/pyo3/blob/main/guide/src/type-stub.md), [`Jij-Inc/pyo3-stub-gen`](https://github.com/Jij-Inc/pyo3-stub-gen/blob/main/README.md); Blueprint Sec 4 & Sec 5 | Zero. | Retains `rlib` crate-type and `stub_gen` binary in exchange for stable, docstring-preserving stubs today. |

### Planned Stage C System Changes *(If Any)*

Paths marked ***(protected)*** touch or render into files listed under `AGENTS.md` Boundaries / `.config/agents.toml` `[protected]` and require explicit maintainer approval:

- [ ] `template/{% if enabled_blocks | select('in', ['cli', 'python-ext', 'wasm']) | list %}crates{% endif %}/{% if 'python-ext' in enabled_blocks %}python-ext{% endif %}/pyproject.toml.jinja`: add `license-files = ["LICENSE", "NOTICE"]` (`G1`), add `../../Cargo.toml` and `../../Cargo.lock` to `[tool.uv] cache-keys` (`G2` / Flow Pair 1), and add `"Programming Language :: Python :: Free Threading :: 3 - Stable"` classifier (`G4`, pending **OQ1**).
- [ ] `template/{% if 'rust' in enabled_blocks %}Cargo.toml{% endif %}.jinja`: add `"abi3t-py315"` alongside `"abi3-py..."` on `pyo3` (`G4`, pending **OQ1**).
- [ ] `blocks/python-ext/mise.toml.jinja`: add `pydistcheck` and `pytest crates/python-ext/tests` against the isolated wheel in `python-ext:build` (`G3` / Flow Pair 1).
- [ ] `blocks/python-ext/ci/build.yml.jinja` *(renders into **protected** `.github/workflows/ci.yml`)*: pin `maturin-version` from `.config/mise/conf.d/python-ext.toml` (`G6`) and run wheel checks/smoketest on built `python-ext-wheels` (`G3` / Flow Pair 2).
- [ ] `includes/ci.jinja` *(renders into **protected** `.github/workflows/{ci,release}.yml`)*: set `manylinux: "2_28"` and add `musllinux-aarch64` in `wheel_targets` (`G5` / Flow Pair 2; plus `windows-arm64` / `abi3t` matrix entries if chosen in **OQ1**/**OQ2**).
- [ ] `template/.github/workflows/release.yml.jinja` ***(protected path `.github/workflows/**`)***: pin `maturin-version` (`G6`), verify every release wheel with `twine`, `check-wheel-contents`, `abi3audit` (as supported), and isolated pytest smoketest (`G3` / Flow Pair 2), plus `abi3t` wheel step if **OQ1** chooses Option B.
- [ ] `template/.config/mise/tasks/{% if 'python' in enabled_blocks %}python{% endif %}/lint.jinja` ***(protected path `.config/mise/**`)***: validate workspace member `pyproject.toml` files (`crates/python-ext/pyproject.toml`, `apps/api/pyproject.toml`) alongside root `pyproject.toml` (`G3` / Flow Pair 1).
- [ ] `template/.config/mise/tasks/repo/gen.jinja` ***(protected path `.config/mise/**`)***: list `<slug>-core` alongside `<slug>` in the `.github/SECRETS.md` PyPI Trusted Publisher checklist when `python-ext` is enabled (`G7` / Flow Pair 2).
- [ ] Update `tests/integration/test_render_structure.py` (`TestPythonExtBlock`) and `CHANGELOG.md` (if `G5` raises glibc floor to `2.28`), then propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`, and pass `mise run check`, `mise run self --check`, and `mise run test-int`.

### Open Questions for Maintainer Review

*(Note: prior **`OQ4`** (`pipx:abi3audit` vs `pypi:abi3audit`) is already resolved in the working baseline per `G8`.)*

- **OQ1 (`G4` — Free-threaded Python / PEP 803 `abi3t` scope; affects `Cargo.toml.jinja`, `crates/python-ext/pyproject.toml.jinja`, `includes/ci.jinja`, `release.yml.jinja`):**
  - *Option A (Recommended):* Enable `abi3t-py315` in `Cargo.toml.jinja` and the Free Threading classifier now so source builds and Python 3.15t builds work, while deferring release wheel-matrix expansion until `pypa/abi3audit` ships `abi3t` support (PR `#233`).
  - *Option B:* Enable `abi3t-py315` **and** expand `wheel_targets` / `release.yml` (Flow Pair 2) now to build `cp315-abi3.abi3t` (and optionally `cp314t`) wheels, skipping `abi3audit` on `abi3t`/`cp314t` wheels until `abi3audit` supports them.
  - *Option C:* Keep `abi3`-only for now and document free-threading as future work.
- **OQ2 (`G5` — Linux `manylinux` baseline and extra wheel targets; affects `includes/ci.jinja` / Flow Pair 2):**
  - *Option A (Recommended):* Move `manylinux: "auto"` (CentOS 7 EOL) to `manylinux: "2_28"` (AlmaLinux 8, glibc 2.28) and add `musllinux-aarch64` (`linux-arm`) for Alpine ARM64 parity with dual-arch OCI images.
  - *Option B:* Same as A, plus add `windows-arm64` (`windows-11-arm`) to `wheel_targets`.
  - *Option C:* Keep `manylinux: "auto"` (`manylinux2014`) for maximum legacy Linux reach while adding `musllinux-aarch64`.
- **OQ3 (`G7` — `fast` extra `<slug>-core` version coupling; affects root `pyproject.toml.jinja` and `stats.py.jinja`):**
  - *Option A (Recommended):* Keep unpinned `fast = ["<slug>-core"]` in root `pyproject.toml.jinja` so `gitversioned` + `uv.lock` remain simple, and document the cross-version compatibility expectation.
  - *Option B:* Add a hatch metadata hook (or `release:stamp` edit) pinning `<slug>-core==<version>` in built distributions while preserving `{ workspace = true }` locally.
  - *Option C:* Keep `fast` unpinned in metadata and add a runtime version check in `stats.py` that falls back to pure Python on version mismatch.

### Interactive Decision Space Map & Pre-Stage C Alignment (`2026-11-30`)

An updated Turn 1.5 alignment package in `.renders/decision-38-python-ext.html` (gitignored) reflects the **live `2026-11-30` disk state** after `T01`–`T37` and the zero-SaaS CI/CD simplification, pre-loads your **13 locked `DECISIONS: T38`**, and surfaces **4 Pre-Stage C Confirmation Points (`C1`–`C4`)**:

- **Live Baseline Changes Already Landed by `T01`–`T37`:**
  - `G1` (`D3.3: A`) **Resolved in baseline (`T23`):** `crates/python-ext/pyproject.toml.jinja:23` now includes `license-files = ["LICENSE", "NOTICE"]`, and `tests/integration/test_render_structure.py:1409` asserts it.
  - `G3` workspace `validate-pyproject` **Resolved in baseline (`T30`):** `template/.config/mise/tasks/.../python/lint.jinja:25` now validates `crates/python-ext/pyproject.toml` automatically.
  - **Zero-SaaS CI/CD Alignment (`T09`, `T10`, `T13`, `T35`, `T36`, `T37`):** `bullfrogsec/bullfrog@v0.11.1` replaced `harden-runner`, 4-stage `ci.yml` DAG + `ci.report_step` + `diff-cover` are live in `blocks/python-ext/ci/`, and `includes/ci.jinja:66` already defines `ci.pinned["windows-arm"] = "windows-11-arm"`.
- **Settled Defaults (`S1`–`S6`, overridable):** `S1` PyO3 `0.30.1` + Maturin `1.16.0`; `S2` Feature-free linking (`PYO3_BUILD_EXTENSION_MODULE` + `raw-dylib`); `S3` Mixed `_native` + `py.typed` + `.venv` `PYO3_PYTHON`; `S4` Canonical `pypi:abi3audit`; `S5` Zero-SaaS `bullfrog` + OCI + bash 3.2; `S6` Live baseline `G1` + `T30` `validate-pyproject`.
- **Pre-Stage C Confirmation Points (`C1`–`C4` — awaiting final confirmation):**

| Card | Question / Alignment Check | Options | Recommended |
| :--- | :--- | :--- | :--- |
| `C1` | Post-`abi3audit` strip mechanism (`D3.4: B`) | `A` `maturin build --strip` re-pack · `B` Unpack + OS `strip` + `RECORD` hash · `C` Pivot `D3.4: A` | `A` *(Clean cross-OS `RECORD` + SBOM)* |
| `C2` | Concise DRY wheel gate & smoketest architecture (`D3.1: A` + concise CI) | `A` One shared `python-ext:check-wheel` verb (all static checks + native-host `pytest`) · `B` Add Alpine Docker `musllinux` `pytest` · `C` Post-matrix Linux verify only | `A` *(DRY task, concise YAML, native tests)* |
| `C3` | `PyO3/maturin-action` pinning & minimal external deps (`D2.3: A`) | `A` SHA-pinned `maturin-action` + 3-line `python-ext.toml` read · `B` Drop `maturin-action` for manual Docker script · `C` Static Jinja pin + Renovate regex | `A` *(Reuses 1 pinned action cleanly)* |
| `C4` | Newcomer-focused Stage D essay blueprint (`docs/concepts/blocks/python-ext.md`) & post-strip smoketest | `A` Match `python.md`/`rust.md`/`cli.md` (zero gap jargon) + `pytest crates/python-ext/tests` · `B` + dual-workspace Mermaid · `C` Import-only smoketest | `A` *(Consistent newcomer arc + real wheel test)* |

- **Submitted Decisions (`D1.1`–`D4.3` — Pre-Loaded):**

| Group | Card | Topic / Scope | Maps To | Submitted Pick |
| :--- | :--- | :--- | :--- | :--- |
| `L1` | `D1.1` | Split `-core` + `fast` extra + `NATIVE` fallback vs. single mixed package | `G7`, `OQ3`, `R3` | `A` *(Keep split + fallback)* |
| `L1` | `D1.2` | Free-threaded Python (`3.14t`) & PEP 803 `abi3t` adoption scope | `G4`, `OQ1`, `R4` | `A` *(Enable `abi3t-py315` + FT classifier)* |
| `L1` | `D1.3` | Type stub generation pipeline (`pyo3-stub-gen` vs. `experimental-inspect`) | `G10`, `R3` | `A` *(Keep `pyo3-stub-gen` + `--check`)* |
| `L2` | `D2.1` | Linux `manylinux` baseline (CentOS 7 EOL migration) | `G5`, `OQ2`, `R5` | `A` *(Move `auto` -> `"2_28"` + `CHANGELOG.md`)* |
| `L2` | `D2.2` | Additional wheel targets (`musllinux-aarch64` & `windows-arm64`) | `G5`, `OQ2`, `R5` | `B` *(Add `musllinux-aarch64` + `windows-arm64`)* |
| `L2` | `D2.3` | CI `PyO3/maturin-action` `maturin-version` pinning | `G6`, `R6` | `A` *(Pin from `python-ext.toml` — see `C3`)* |
| `L3` | `D3.1` | Pre-publish wheel verification, smoketests & workspace `pyproject` lint | `G3`, `R7` | `A` *(Full gate — see `C2`; `python:lint` done)* |
| `L3` | `D3.2` | `uv` editable build `[tool.uv] cache-keys` completeness | `G2`, `R2` | `A` *(Add root `Cargo.{toml,lock}` + `block_folders['rust']`)* |
| `L3` | `D3.3` | PEP 639 `license-files` in binding `pyproject.toml` | `G1`, `R6` | `A` *(Resolved in baseline on disk)* |
| `L3` | `D3.4` | Wheel symbol stripping & `[tool.maturin] locked` placement | `G9`, `R7` | `B` *(Audit unstripped -&gt; post-strip — see `C1`)* |
| `L4` | `D4.1` | `fast` extra `<slug>-core` version coupling | `G7`, `OQ3`, `R8` | `A` *(Keep unpinned + document contract)* |
| `L4` | `D4.2` | `.github/SECRETS.md` dual PyPI Trusted Publisher checklist | `G7`, `R8` | `A` *(Update `repo:gen` for `<slug>` & `<slug>-core`)* |
| `L4` | `D4.3` | Protected-path Stage C rollout & `CHANGELOG.md` migration note | `G3`, `G5`–`G7` | `A` *(Approve protected Stage C + `CHANGELOG` note)* |

### Sign-Off Record

- **Decision Status:** `Approved`
- **Approved By:** Maintainer (`DECISIONS: T38` on `2026-11-30`)
- **Date:** `2026-11-30`
- **Notes:** Approved all 17 decisions (`C1:A, C2:A, C3:A, C4:A, D1.1:A, D1.2:A, D1.3:A, D2.1:A, D2.2:B, D2.3:A, D3.1:A, D3.2:A, D3.3:A, D3.4:B, D4.1:A, D4.2:A, D4.3:A`, `SETTLED_OVERRIDES: none`). Protected `template/.config/mise/tasks/repo/gen.jinja` (`D4.2: A`) and `.github/SECRETS.md` assertion applied cleanly by maintainer and synced via `mise run self && mise run snapshots`.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:**
  - `template/{% if 'rust' in enabled_blocks %}Cargo.toml{% endif %}.jinja`: added `"abi3t-py315"` feature alongside `"abi3-py<min>"` on `pyo3`.
  - `template/{% if enabled_blocks | select('in', ['cli', 'python-ext', 'wasm']) | list %}crates{% endif %}/{% if 'python-ext' in enabled_blocks %}python-ext{% endif %}/pyproject.toml.jinja`: added `"Programming Language :: Python :: Free Threading :: 3 - Stable"` classifier and updated `[tool.uv] cache-keys` to watch `../../Cargo.toml`, `../../Cargo.lock`, and dynamic `block_folders['rust']` core paths (`G1` `license-files = ["LICENSE", "NOTICE"]` already landed in baseline).
  - `blocks/python-ext/mise.toml.jinja`: added shared Bash 3.2–safe `python-ext:check-wheel` verb (`twine`, `check-wheel-contents`, `pydistcheck`, unstripped `abi3audit --strict`, and isolated `pytest -c crates/python-ext/pyproject.toml --noconftest crates/python-ext/tests`) and updated `python-ext:build` to audit unstripped first then re-pack stripped via `maturin build --strip`.
  - `includes/ci.jinja`: upgraded `wheel_targets` from `manylinux: "auto"` (`2014` EOL) to `"2_28"`, added `musllinux-aarch64` (`musllinux_1_2`) and `windows-arm64` (`windows-11-arm`), and added reusable `maturin_version()` macro reading `.config/mise/conf.d/python-ext.toml`.
  - `blocks/python-ext/ci/build.yml.jinja` & `template/.github/workflows/release.yml.jinja`: wired `ci.setup(tools=...)`, `ci.maturin_version()`, `maturin-version`, unstripped `python-ext:check-wheel` (with `--skip-runtime` on cross-libc `musllinux-*` and cross-arch `macos-x86_64`), and `--strip` repack prior to `actions/attest` and upload.
  - `template/.config/mise/tasks/repo/gen.jinja` & `.config/mise/tasks/repo/gen`: updated `secrets()` to emit the dual `<slug>` and `<slug>-core` PyPI Trusted Publisher checklist bullet whenever `python-ext` is enabled (`D4.2: A`), applied via maintainer patch and propagated with `mise run self && mise run snapshots`.
  - `CHANGELOG.md`: documented the `manylinux_2_28` (`glibc 2.28`) upgrade, new ARM64 targets, `abi3t-py315`, audit-then-strip `python-ext:check-wheel`, and dual PyPI publisher reminder under `## [Unreleased] -> ### Migrations`.
  - `tests/integration/test_render_structure.py`: updated `TestPythonExtBlock` assertions for `abi3t-py315`, Free Threading classifier, `../../Cargo.{toml,lock}` `cache-keys`, `.github/SECRETS.md` `<slug>-core`, 8-target `wheel_targets`, `maturin-version`, `python-ext:check-wheel`, and `--strip` (plus wrapped baseline E501 docstring at line 1129); refreshed snapshots via `mise run self && mise run snapshots`.
- **Checks Run:**
  - `mise run self --check && mise run check`: passed (`0` errors; `self --check`, `format --check`, `core:lint`, `python:lint`, `python:types`, `gen --check`, `docs:prose`, `256` unit tests)
  - `uv run pytest tests/integration/test_render_structure.py -k TestPythonExtBlock`: `65 passed, 245 skipped`
  - `uv run pytest tests/integration/test_github_files.py tests/integration/test_docs_site.py -k "TestWorkflowPolicy or test_release_hardening or TestSiteConfig"`: `1764 passed, 160 skipped`
  - `uv run pytest tests/renders/test_render_verbs.py -n 0 -k "polyglot and TestBindingAndCliVerbs and (python or root)"`: `4 passed, 281 deselected` (`python-ext:lint`, `python-ext:test-unit`, `python-ext:build` audit-then-strip + isolated wheel `pytest`, `test_root_package_uses_the_binding`)

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/blocks/python-ext.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile; newcomer-focused with zero internal gap-analysis jargon)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, `.config/vale/styles/config/vocabularies/Project/accept.txt`, [PRD](../docs-deep-dives-prd.md) (`T38` -> `Done`, `34 / 44`)
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [x] `mise run format --check && mise run check` (`161` MD, `59` Python, `6363` link entries / `1017` OK / `0` Errors)
  - [x] `mise run docs:build && mise run docs:links && mise run docs:prose` (`No issues found`; `14970 OK, 0 Errors`; `0` Vale errors in `91` files)
  - [x] `mise run self --check` (`self-hosted files are current`)

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
