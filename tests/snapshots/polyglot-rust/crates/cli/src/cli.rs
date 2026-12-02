// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the template-polyglot-rust project

//! Command-line argument definition shared with the host asset generator.

use clap::{Parser, Subcommand};
// >>> template:demo
use std::path::PathBuf;
// <<< template:demo

/// Rust-first polyglot template with a root Rust crate, a CLI, a Python package and PyO3 binding, a WebAssembly package, a Zensical docs site and a container image
#[derive(Debug, Parser)]
// The binary name is always template-polyglot-rust, even when the crate is template-polyglot-rust-cli.
#[command(name = "template-polyglot-rust")]
#[command(version, about, arg_required_else_help = true)]
pub(crate) struct Cli {
    /// Log level or `tracing` filter directive for stderr logs (overridden by `RUST_LOG`).
    #[arg(long, global = true, default_value = "warn")]
    pub(crate) log_level: String,

    /// Subcommand to execute.
    #[command(subcommand)]
    pub(crate) command: Option<Command>,
}

/// Top-level subcommands for `template-polyglot-rust`.
#[derive(Debug, Subcommand)]
pub(crate) enum Command {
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
