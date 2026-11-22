// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

//! Write `_native/__init__.pyi` into the Python package (`mise run python-ext:stubs`).

fn main() -> pyo3_stub_gen::Result<()> {
    _native::stub_info()?.generate()?;
    Ok(())
}
