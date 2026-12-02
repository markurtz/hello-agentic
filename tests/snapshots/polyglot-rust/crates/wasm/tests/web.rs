// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-rust project

//! The binding's exports, run on wasm32 by wasm-bindgen-test: in Node
//! (`mise run wasm:test-unit`) and in headless Chrome (`mise run wasm:test-int`).
#![cfg(target_arch = "wasm32")]

use wasm_bindgen_test::wasm_bindgen_test;

#[wasm_bindgen_test]
fn reports_the_crate_version() {
    assert_eq!(hello_agentic_polyglot_rust_wasm::version(), env!("CARGO_PKG_VERSION"));
}
// >>> hello-agentic:demo

#[wasm_bindgen_test]
fn analyze_returns_a_stats_object() {
    let stats = hello_agentic_polyglot_rust_wasm::analyze("the cat and the hat", Some(1.0))
        .unwrap()
        .to_rust()
        .unwrap();
    assert_eq!(stats.words, 5);
    assert_eq!(stats.top_words, vec![("the".to_string(), 2)]);
}

#[wasm_bindgen_test]
fn analyze_rejects_invalid_top() {
    assert!(hello_agentic_polyglot_rust_wasm::analyze("a", Some(-1.0)).is_err());
    assert!(hello_agentic_polyglot_rust_wasm::analyze("a", Some(1.5)).is_err());
    assert!(hello_agentic_polyglot_rust_wasm::analyze("a", Some(f64::NAN)).is_err());
    assert!(hello_agentic_polyglot_rust_wasm::analyze("a", Some(f64::from(u32::MAX) + 1.0)).is_err());
}
// <<< hello-agentic:demo
