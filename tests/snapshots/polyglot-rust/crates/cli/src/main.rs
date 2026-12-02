// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-rust project

//! `hello-agentic-polyglot-rust`: the command line of hello-agentic-polyglot-rust.
//!
//! Logs go to stderr through `tracing`; `--log-level` or `RUST_LOG` sets the level.

mod cli;

use anyhow::{Context, Result};
use clap::Parser;
use cli::Cli;
// >>> hello-agentic:demo
use cli::Command;
use std::io::{Read, Write};
use std::path::Path;
// <<< hello-agentic:demo
use std::io::{ErrorKind, IsTerminal};
use tracing_subscriber::EnvFilter;

fn main() -> Result<()> {
    if let Err(err) = try_main() {
        if err.chain().any(|cause| {
            cause
                .downcast_ref::<std::io::Error>()
                .is_some_and(|io_err| io_err.kind() == ErrorKind::BrokenPipe)
        }) {
            return Ok(());
        }
        return Err(err);
    }
    Ok(())
}

fn try_main() -> Result<()> {
    let cli = Cli::parse();
    let filter = match std::env::var_os("RUST_LOG") {
        Some(_) => {
            EnvFilter::try_from_default_env().context("invalid RUST_LOG filter directive")?
        }
        None => EnvFilter::try_new(&cli.log_level)
            .with_context(|| format!("invalid --log-level filter {:?}", cli.log_level))?,
    };
    let ansi = std::io::stderr().is_terminal()
        && std::env::var_os("NO_COLOR").is_none_or(|value| value.is_empty());
    tracing_subscriber::fmt()
        .with_ansi(ansi)
        .with_env_filter(filter)
        .with_writer(std::io::stderr)
        .try_init()
        .map_err(|err| anyhow::anyhow!("initializing tracing subscriber: {err}"))?;
    tracing::debug!(?cli, "parsed the command line");
    if let Some(command) = cli.command {
        match command {
            // >>> hello-agentic:demo
            Command::Stats { path, top, json } => stats(&path, top, json)?,
            // <<< hello-agentic:demo
        }
    }
    Ok(())
}
// >>> hello-agentic:demo

/// Print the statistics of one file, or of standard input for `-`.
fn stats(path: &Path, top: usize, json: bool) -> Result<()> {
    let text = if path.as_os_str() == "-" {
        let mut text = String::new();
        std::io::stdin()
            .read_to_string(&mut text)
            .context("reading standard input")?;
        text
    } else {
        std::fs::read_to_string(path).with_context(|| format!("reading {}", path.display()))?
    };
    tracing::debug!(bytes = text.len(), "read the text");
    let stats = hello_agentic_polyglot_rust::analyze(&text, top);
    let mut stdout = std::io::stdout().lock();
    if json {
        let top_words: Vec<_> = stats
            .top_words
            .iter()
            .map(|(word, count)| serde_json::json!([word, count]))
            .collect();
        let value = serde_json::json!({
            "words": stats.words,
            "chars": stats.chars,
            "lines": stats.lines,
            "top_words": top_words,
        });
        writeln!(stdout, "{value}")?;
    } else {
        writeln!(stdout, "words  {}", stats.words)?;
        writeln!(stdout, "chars  {}", stats.chars)?;
        writeln!(stdout, "lines  {}", stats.lines)?;
        for (word, count) in &stats.top_words {
            writeln!(stdout, "{count:>6}  {word}")?;
        }
    }
    Ok(())
}
// <<< hello-agentic:demo
