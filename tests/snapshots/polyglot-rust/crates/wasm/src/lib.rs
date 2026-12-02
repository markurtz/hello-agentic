// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-rust project

//! WebAssembly binding of the core crate, published to npm as
//! `@markurtz/hello-agentic-polyglot-rust`.
//!
//! Every `#[wasm_bindgen]` item becomes an export of the package's JavaScript
//! module, with TypeScript types in `index.d.ts`.

// >>> hello-agentic:demo
use serde::{Deserialize, Serialize};
use tsify::{Ts, Tsify};
// <<< hello-agentic:demo
use wasm_bindgen::prelude::*;
// >>> hello-agentic:demo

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
/// Fails if `top` is not a finite non-negative integer within `u32::MAX`, or
/// if the result cannot be turned into a JavaScript object.
#[wasm_bindgen]
pub fn analyze(text: &str, top: Option<f64>) -> Result<Ts<Stats>, JsError> {
    let top = match top {
        None => 10,
        Some(value) => {
            if !value.is_finite()
                || value < 0.0
                || value.fract() != 0.0
                || value > f64::from(u32::MAX)
            {
                return Err(JsError::new("top must be a non-negative integer"));
            }
            #[allow(
                clippy::cast_possible_truncation,
                clippy::cast_sign_loss,
                reason = "validated finite, non-negative, integral, and <= u32::MAX"
            )]
            {
                value as usize
            }
        }
    };
    let stats = hello_agentic_polyglot_rust::analyze(text, top);
    Ok(Stats {
        words: stats.words,
        chars: stats.chars,
        lines: stats.lines,
        top_words: stats.top_words,
    }
    .into_ts()?)
}
// <<< hello-agentic:demo

/// The package's version, as published to npm.
#[wasm_bindgen]
#[must_use]
pub fn version() -> String {
    env!("CARGO_PKG_VERSION").to_string()
}
