// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

//! WebAssembly binding of the core crate, published to npm as
//! `@markurtz/template-polyglot`.
//!
//! Every `#[wasm_bindgen]` item becomes an export of the package's JavaScript
//! module, with TypeScript types in `index.d.ts`.

// >>> template:demo
use serde::{Deserialize, Serialize};
use tsify::{Ts, Tsify};
// <<< template:demo
use wasm_bindgen::prelude::*;
// >>> template:demo

/// Counts for one text; `topWords` is most common first, ties alphabetical.
#[derive(Debug, PartialEq, Eq, Serialize, Deserialize, Tsify)]
#[serde(rename_all = "camelCase")]
pub struct Stats {
    /// Number of words.
    pub words: usize,
    /// Number of characters (Unicode code points).
    pub chars: usize,
    /// Number of lines, counted like Python's `str.splitlines`.
    pub lines: usize,
    /// The most common words with their counts.
    pub top_words: Vec<(String, usize)>,
}

/// Count the words, characters and lines of a text, and rank its `top` most
/// common words (10 when left out).
///
/// # Errors
///
/// Fails only if the result cannot be turned into a JavaScript object.
#[wasm_bindgen]
pub fn analyze(text: &str, top: Option<usize>) -> Result<Ts<Stats>, JsError> {
    let stats = template_polyglot_core::analyze(text, top.unwrap_or(10));
    Ok(Stats {
        words: stats.words,
        chars: stats.chars,
        lines: stats.lines,
        top_words: stats.top_words,
    }
    .into_ts()?)
}
// <<< template:demo

/// The package's version, as published to npm.
#[wasm_bindgen]
#[must_use]
pub fn version() -> String {
    env!("CARGO_PKG_VERSION").to_string()
}
