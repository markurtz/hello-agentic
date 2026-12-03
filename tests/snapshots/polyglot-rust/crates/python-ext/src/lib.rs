// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-rust project

//! Python binding of the core crate, imported as `hello_agentic_polyglot_rust_core._native`.
//!
//! Each `#[gen_stub_*]` item is also written to `_native/__init__.pyi` by the `stub_gen`
//! binary (`mise run python-ext:stubs`).

use pyo3::prelude::*;
use pyo3_stub_gen::define_stub_info_gatherer;
// >>> hello-agentic:demo
use pyo3::pybacked::PyBackedStr;
use pyo3_stub_gen::derive::{gen_stub_pyclass, gen_stub_pyfunction};

/// Counts for one text; `top_words` is most common first, ties alphabetical.
#[gen_stub_pyclass]
#[pyclass(module = "hello_agentic_polyglot_rust_core._native", frozen, get_all)]
pub struct Stats {
    /// Number of words.
    pub words: usize,
    /// Number of characters.
    pub chars: usize,
    /// Number of lines, counted like `str.splitlines`.
    pub lines: usize,
    /// The most common words with their counts.
    pub top_words: Vec<(String, usize)>,
}

#[pymethods]
impl Stats {
    fn __repr__(&self) -> String {
        format!(
            "Stats(words={}, chars={}, lines={}, top_words={:?})",
            self.words, self.chars, self.lines, self.top_words
        )
    }
}

/// Count the words, characters and lines of a text, and rank its `top` most
/// common words.
#[gen_stub_pyfunction(module = "hello_agentic_polyglot_rust_core._native")]
#[pyfunction]
#[pyo3(signature = (text, top = 10))]
#[allow(
    clippy::needless_pass_by_value,
    reason = "PyO3 hands over an owned PyBackedStr"
)]
fn analyze(py: Python<'_>, text: PyBackedStr, top: usize) -> Stats {
    // The work needs no Python objects, so other threads run meanwhile.
    let stats = py.detach(|| hello_agentic_polyglot_rust::analyze(&text, top));
    Stats {
        words: stats.words,
        chars: stats.chars,
        lines: stats.lines,
        top_words: stats.top_words,
    }
}
// <<< hello-agentic:demo

/// The `_native` extension module.
#[pymodule]
#[pyo3(name = "_native")]
#[allow(
    clippy::unnecessary_wraps,
    reason = "adding items can fail, so the module keeps its PyResult once none are left"
)]
fn native(module: &Bound<'_, PyModule>) -> PyResult<()> {
    // >>> hello-agentic:demo
    module.add_class::<Stats>()?;
    module.add_function(wrap_pyfunction!(analyze, module)?)?;
    // <<< hello-agentic:demo
    // Keeps `module` used once hello-agentic:strip removes the demo.
    let _ = module;
    Ok(())
}

define_stub_info_gatherer!(stub_info);
