// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-rust project
//! Runs the built `hello-agentic-polyglot-rust` binary like a user would.

use std::io::Write;
use std::process::{Command, Stdio};

fn run(args: &[&str], stdin: &str) -> (bool, String, String) {
    let mut child = Command::new(env!("CARGO_BIN_EXE_hello-agentic-polyglot-rust"))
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
    // The command is named hello-agentic-polyglot-rust, whatever the crate is called.
    let expected = format!("hello-agentic-polyglot-rust {}", env!("CARGO_PKG_VERSION"));
    assert_eq!(stdout.trim(), expected);
}

// >>> hello-agentic:demo
#[test]
fn invalid_log_level_fails() {
    let output = Command::new(env!("CARGO_BIN_EXE_hello-agentic-polyglot-rust"))
        .args(["--log-level", "not[valid", "stats", "-"])
        .stdin(Stdio::piped())
        .env_remove("RUST_LOG")
        .output()
        .expect("the binary finishes");
    assert!(!output.status.success());
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(stderr.contains("--log-level"));
}

#[test]
fn no_color_disables_ansi_in_stderr() {
    let mut child = Command::new(env!("CARGO_BIN_EXE_hello-agentic-polyglot-rust"))
        .args(["--log-level", "debug", "stats", "-"])
        .env("NO_COLOR", "1")
        .env_remove("RUST_LOG")
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .expect("the binary starts");
    child
        .stdin
        .take()
        .expect("stdin is piped")
        .write_all(b"hello\n")
        .expect("stdin takes text");
    let output = child.wait_with_output().expect("the binary finishes");
    assert!(output.status.success());
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(stderr.contains("parsed the command line"));
    assert!(!stderr.contains("\x1b["));
}

#[test]
fn broken_pipe_exits_cleanly() {
    let mut child = Command::new(env!("CARGO_BIN_EXE_hello-agentic-polyglot-rust"))
        .args(["stats", "-", "--top", "1"])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .expect("the binary starts");
    drop(child.stdout.take());
    child
        .stdin
        .take()
        .expect("stdin is piped")
        .write_all(b"the cat and the hat\n")
        .expect("stdin takes the text");
    let output = child.wait_with_output().expect("the binary finishes");
    assert!(output.status.success());
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(!stderr.contains("panicked"));
}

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
// <<< hello-agentic:demo
