// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

//! Write `_native/__init__.pyi` into the Python package (`mise run python-ext:stubs`).

fn main() -> pyo3_stub_gen::Result<()> {
    let mut info = _native::stub_info()?;
    // `python-ext:stubs --check` writes into a scratch folder, so the committed
    // stub never changes while other checks read it.
    if let Some(root) = std::env::var_os("STUB_GEN_ROOT") {
        info.python_root = root.into();
    }
    info.generate()?;
    Ok(())
}
