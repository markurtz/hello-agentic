// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot project

//! Command-line argument definition shared with the host asset generator.

use clap::{Parser, Subcommand};
// >>> hello-agentic:demo
use std::path::PathBuf;
// <<< hello-agentic:demo

/// Polyglot template with a Python root package, Rust crates, WebAssembly, a web app, an API, notebooks, a desktop app and a Zensical docs site
// The doc line is --help's about text (the project description), so it stays prose.
#[allow(clippy::doc_markdown)]
#[derive(Debug, Parser)]
// The binary name is always hello-agentic-polyglot, even when the crate is hello-agentic-polyglot.
#[command(name = "hello-agentic-polyglot")]
#[command(version, about, arg_required_else_help = true)]
pub(crate) struct Cli {
    /// Log level or `tracing` filter directive for stderr logs (overridden by `RUST_LOG`).
    #[arg(long, global = true, default_value = "warn")]
    pub(crate) log_level: String,

    /// Subcommand to execute.
    #[command(subcommand)]
    pub(crate) command: Option<Command>,
}

/// Top-level subcommands for `hello-agentic-polyglot`.
#[derive(Debug, Subcommand)]
pub(crate) enum Command {
    // >>> hello-agentic:demo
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
    // <<< hello-agentic:demo
}
