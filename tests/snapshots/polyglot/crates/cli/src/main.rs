// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

//! `template-polyglot`: the command line of template-polyglot.
//!
//! Logs go to stderr through `tracing`; `--log-level` or `RUST_LOG` sets the level.

use anyhow::Result;
use clap::{Parser, Subcommand};
// >>> template:demo
use anyhow::Context;
use std::io::Read;
use std::path::{Path, PathBuf};
// <<< template:demo
use tracing_subscriber::EnvFilter;

/// Polyglot template with a Python root package, Rust crates, WebAssembly, a web app, an API, notebooks, a desktop app and a Zensical docs site
#[derive(Debug, Parser)]
// The command name is the crate name, template-polyglot.
#[command(name = "template-polyglot")]
#[command(version, about, arg_required_else_help = true)]
struct Cli {
    /// Log level for messages on stderr (overridden by `RUST_LOG`).
    #[arg(long, global = true, default_value = "warn")]
    log_level: String,

    #[command(subcommand)]
    command: Option<Command>,
}

#[derive(Debug, Subcommand)]
enum Command {
    // >>> template:demo
    /// Count the words, characters and lines of a file, and list its most common words.
    Stats {
        /// The file to read, or `-` for standard input.
        path: PathBuf,
        /// How many of the most common words to list.
        #[arg(long, default_value_t = 10)]
        top: usize,
        /// Print JSON instead of text.
        #[arg(long)]
        json: bool,
    },
    // <<< template:demo
}

#[allow(
    clippy::unnecessary_wraps,
    reason = "commands return errors, so main keeps its Result once none are left"
)]
fn main() -> Result<()> {
    let cli = Cli::parse();
    let filter =
        EnvFilter::try_from_default_env().unwrap_or_else(|_| EnvFilter::new(&cli.log_level));
    tracing_subscriber::fmt()
        .with_env_filter(filter)
        .with_writer(std::io::stderr)
        .init();
    tracing::debug!(?cli, "parsed the command line");
    match cli.command {
        // >>> template:demo
        Some(Command::Stats { path, top, json }) => stats(&path, top, json),
        // <<< template:demo
        None => Ok(()),
    }
}
// >>> template:demo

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
    tracing::debug!(chars = text.len(), "read the text");
    let stats = template_polyglot_core::analyze(&text, top);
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
        println!("{value}");
    } else {
        println!("words  {}", stats.words);
        println!("chars  {}", stats.chars);
        println!("lines  {}", stats.lines);
        for (word, count) in &stats.top_words {
            println!("{count:>6}  {word}");
        }
    }
    Ok(())
}
// <<< template:demo
