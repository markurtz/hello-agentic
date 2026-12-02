// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the template-polyglot-web project
// template:demo-file: `mise run template:strip` removes this file.

//! Count the words, characters and lines of a text with `template_polyglot_web_core::analyze`.

const TEXT: &str = "The cat and the hat.\nThe end.";

fn main() {
    let stats = template_polyglot_web_core::analyze(TEXT, 2);
    let (words, chars, lines) = (stats.words, stats.chars, stats.lines);
    println!("{words} words, {chars} characters, {lines} lines");
    for (word, count) in &stats.top_words {
        println!("{count:>3}  {word}");
    }
    assert_eq!((words, chars, lines), (7, 29, 2));
    assert_eq!(stats.top_words, [("the".into(), 3), ("and".into(), 1)]);
}
