// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

//! WebAssembly binding of the core crate, published to npm as
//! `@markurtz/template-polyglot`.
//!
//! Every `#[wasm_bindgen]` item becomes an export of the package's JavaScript
//! module, with TypeScript types in `index.d.ts`.

// >>> template:demo
use serde::Serialize;
// <<< template:demo
use wasm_bindgen::prelude::*;
// >>> template:demo

#[wasm_bindgen(typescript_custom_section)]
const STATS: &str = r#"
/** Counts for one text; `topWords` is most common first, ties alphabetical. */
export interface Stats {
  /** Number of words. */
  words: number;
  /** Number of characters (Unicode code points). */
  chars: number;
  /** Number of lines, counted like Python's `str.splitlines`. */
  lines: number;
  /** The most common words with their counts. */
  topWords: [string, number][];
}
"#;

/// Counts for one text, serialized to the `Stats` interface above.
#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
struct Stats {
    words: usize,
    chars: usize,
    lines: usize,
    top_words: Vec<(String, usize)>,
}

/// Count the words, characters and lines of a text, and rank its `top` most
/// common words (10 when left out).
///
/// # Errors
///
/// Fails only if the result cannot be turned into a JavaScript object.
#[wasm_bindgen(unchecked_return_type = "Stats")]
pub fn analyze(text: &str, top: Option<usize>) -> Result<JsValue, JsError> {
    let stats = template_polyglot_core::analyze(text, top.unwrap_or(10));
    let stats = Stats {
        words: stats.words,
        chars: stats.chars,
        lines: stats.lines,
        top_words: stats.top_words,
    };
    Ok(serde_wasm_bindgen::to_value(&stats)?)
}
// <<< template:demo

/// The package's version, as published to npm.
#[wasm_bindgen]
#[must_use]
pub fn version() -> String {
    env!("CARGO_PKG_VERSION").to_string()
}
