// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
// template:demo-file: `mise run template:strip` removes this file.

//! Fuzz `analyze` with arbitrary UTF-8: it must not panic, and its counts must agree.

#![no_main]

use libfuzzer_sys::fuzz_target;

fuzz_target!(|text: &str| {
    let stats = template_polyglot_core::analyze(text, usize::MAX);
    let total: usize = stats.top_words.iter().map(|(_, count)| count).sum();
    assert_eq!(total, stats.words);
    assert_eq!(stats.chars, text.chars().count());
    assert!(stats.lines <= stats.chars);
});
