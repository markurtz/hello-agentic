// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project
// hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file.

//! Integration tests: the crate's public API, as a dependent crate sees it.

use hello_agentic_polyglot_web_core::analyze;

#[test]
fn analyzes_a_paragraph() {
    let text = "It was the best of times, it was the worst of times.\nIt's done.";
    let stats = analyze(text, 3);
    assert_eq!(stats.words, 14);
    assert_eq!(stats.lines, 2);
    assert_eq!(
        stats.top_words,
        vec![
            ("it".to_string(), 2),
            ("of".to_string(), 2),
            ("the".to_string(), 2),
        ]
    );
}

#[test]
fn unicode_words_and_case() {
    let stats = analyze("Café café CAFÉ naïve", 1);
    assert_eq!(stats.words, 4);
    assert_eq!(stats.top_words, vec![("café".to_string(), 3)]);
}
