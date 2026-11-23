// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

//! Core library of template-polyglot.
// >>> template:demo
//!
//! Text statistics, the demo every showcase shares: [`analyze`] counts the words,
//! characters and lines of a text and ranks its most common words. Words are runs
//! of letters, digits, underscores and apostrophes, compared case-insensitively,
//! the same rule as the Python package, so both give the same numbers.
//!
//! ```
//! let stats = template_polyglot_core::analyze("the cat and the hat", 10);
//! assert_eq!(stats.words, 5);
//! assert_eq!(stats.top_words[0], ("the".to_string(), 2));
//! ```

use std::collections::HashMap;

/// Counts for one text; `top_words` is most common first, ties alphabetical.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Stats {
    /// Number of words.
    pub words: usize,
    /// Number of characters (Unicode scalar values).
    pub chars: usize,
    /// Number of lines, counted like Python's `str.splitlines`.
    pub lines: usize,
    /// The most common words with their counts.
    pub top_words: Vec<(String, usize)>,
}

/// Count the words, characters and lines of `text`, and rank its `top` most
/// common words.
#[must_use]
pub fn analyze(text: &str, top: usize) -> Stats {
    let words: Vec<String> = text
        .split(|c: char| !is_word_char(c))
        .filter(|word| !word.is_empty())
        .map(str::to_lowercase)
        .collect();
    let mut counts: HashMap<&str, usize> = HashMap::new();
    for word in &words {
        *counts.entry(word.as_str()).or_default() += 1;
    }
    let mut ranked: Vec<(String, usize)> = counts
        .into_iter()
        .map(|(word, count)| (word.to_string(), count))
        .collect();
    ranked.sort_by(|a, b| b.1.cmp(&a.1).then_with(|| a.0.cmp(&b.0)));
    ranked.truncate(top);
    Stats {
        words: words.len(),
        chars: text.chars().count(),
        lines: count_lines(text),
        top_words: ranked,
    }
}

/// A word character: a letter, digit, underscore or apostrophe.
fn is_word_char(c: char) -> bool {
    c.is_alphanumeric() || c == '_' || c == '\''
}

/// Count lines the way Python's `str.splitlines` splits them.
fn count_lines(text: &str) -> usize {
    let mut lines = 0;
    let mut open = false;
    let mut chars = text.chars().peekable();
    while let Some(c) = chars.next() {
        match c {
            '\r' => {
                if chars.peek() == Some(&'\n') {
                    chars.next();
                }
                lines += 1;
                open = false;
            }
            '\n' | '\u{0b}' | '\u{0c}' | '\u{1c}' | '\u{1d}' | '\u{1e}' | '\u{85}' | '\u{2028}'
            | '\u{2029}' => {
                lines += 1;
                open = false;
            }
            _ => open = true,
        }
    }
    lines + usize::from(open)
}

// <<< template:demo

/// The crate's version, as published.
pub const VERSION: &str = env!("CARGO_PKG_VERSION");

// The README is this crate's page on crates.io: its Rust samples run as doctests.
#[doc = include_str!("../README.md")]
#[cfg(doctest)]
pub struct ReadmeDoctests;

#[cfg(test)]
mod tests {
    use super::*;
    // >>> template:demo
    use proptest::prelude::*;

    #[test]
    fn counts_words_chars_and_lines() {
        let stats = analyze("One two\ntwo three three three\n", 10);
        assert_eq!(stats.words, 6);
        assert_eq!(stats.chars, 30);
        assert_eq!(stats.lines, 2);
        assert_eq!(stats.top_words[0], ("three".to_string(), 3));
    }

    #[test]
    fn ties_rank_alphabetically_and_top_truncates() {
        let stats = analyze("b a c a b", 2);
        assert_eq!(
            stats.top_words,
            vec![("a".to_string(), 2), ("b".to_string(), 2)]
        );
    }

    #[test]
    fn empty_text() {
        assert_eq!(
            analyze("", 10),
            Stats {
                words: 0,
                chars: 0,
                lines: 0,
                top_words: vec![]
            }
        );
    }

    #[test]
    fn lines_split_like_python() {
        assert_eq!(count_lines("a\r\nb\rc\u{2028}d"), 4);
        assert_eq!(count_lines("a\n\n"), 2);
    }

    proptest! {
        #[test]
        fn word_counts_add_up(text in ".{0,200}") {
            let stats = analyze(&text, usize::MAX);
            let total: usize = stats.top_words.iter().map(|(_, count)| count).sum();
            prop_assert_eq!(total, stats.words);
            prop_assert_eq!(stats.chars, text.chars().count());
        }
    }
    // <<< template:demo

    #[test]
    fn version_is_the_package_version() {
        assert_eq!(VERSION, env!("CARGO_PKG_VERSION"));
    }
}
