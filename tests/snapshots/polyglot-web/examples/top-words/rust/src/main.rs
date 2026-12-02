// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project
// hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file.

//! List the most common words of a file with `hello_agentic_polyglot_web_core::analyze`.

const SAMPLE: &str = include_str!("../../sample.txt");

fn main() {
    let stats = hello_agentic_polyglot_web_core::analyze(SAMPLE, 3);
    for (word, count) in &stats.top_words {
        println!("{count:>3}  {word}");
    }
    let expected = [("the", 3), ("dog", 2), ("brown", 1)];
    let expected = expected.map(|(word, count)| (word.to_string(), count));
    assert_eq!(stats.top_words, expected);
}
