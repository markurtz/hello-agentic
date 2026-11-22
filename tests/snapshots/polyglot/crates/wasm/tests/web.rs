// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

//! The binding's exports, run on wasm32 by wasm-bindgen-test: in Node
//! (`mise run wasm:test-unit`) and in headless Chrome (`mise run wasm:test-int`).
#![cfg(target_arch = "wasm32")]

use wasm_bindgen_test::wasm_bindgen_test;

#[wasm_bindgen_test]
fn reports_the_crate_version() {
    assert_eq!(template_polyglot_wasm::version(), env!("CARGO_PKG_VERSION"));
}
// >>> template:demo

#[wasm_bindgen_test]
fn analyze_returns_a_stats_object() {
    let stats = template_polyglot_wasm::analyze("the cat and the hat", Some(1)).unwrap();
    let words = js_sys::Reflect::get(&stats, &"words".into()).unwrap();
    assert_eq!(words.as_f64(), Some(5.0));
    let top = js_sys::Reflect::get(&stats, &"topWords".into()).unwrap();
    assert_eq!(js_sys::Array::from(&top).length(), 1);
}
// <<< template:demo
