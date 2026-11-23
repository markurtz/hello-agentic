// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
//! Runs the built `template-polyglot` binary like a user would.

use std::io::Write;
use std::process::{Command, Stdio};

fn run(args: &[&str], stdin: &str) -> (bool, String, String) {
    let mut child = Command::new(env!("CARGO_BIN_EXE_template-polyglot"))
        .args(args)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .expect("the binary starts");
    child
        .stdin
        .take()
        .expect("stdin is piped")
        .write_all(stdin.as_bytes())
        .expect("stdin takes the text");
    let output = child.wait_with_output().expect("the binary finishes");
    (
        output.status.success(),
        String::from_utf8_lossy(&output.stdout).into_owned(),
        String::from_utf8_lossy(&output.stderr).into_owned(),
    )
}

#[test]
fn prints_its_version() {
    let (ok, stdout, _) = run(&["--version"], "");
    assert!(ok);
    // The command is named template-polyglot, whatever the crate is called.
    let expected = format!("template-polyglot {}", env!("CARGO_PKG_VERSION"));
    assert_eq!(stdout.trim(), expected);
}

// >>> template:demo
#[test]
fn stats_reads_standard_input() {
    let (ok, stdout, _) = run(&["stats", "-", "--top", "1"], "the cat and the hat\n");
    assert!(ok);
    assert!(stdout.contains("words  5"));
    assert!(stdout.contains("2  the"));
}

#[test]
fn stats_prints_json() {
    let (ok, stdout, _) = run(&["stats", "-", "--json"], "a b a");
    assert!(ok);
    let value: serde_json::Value = serde_json::from_str(&stdout).expect("valid JSON");
    assert_eq!(value["words"], 3);
    assert_eq!(value["top_words"][0][0], "a");
}

#[test]
fn missing_file_fails_with_a_message() {
    let (ok, _, stderr) = run(&["stats", "no-such-file.txt"], "");
    assert!(!ok);
    assert!(stderr.contains("no-such-file.txt"));
}
// <<< template:demo
