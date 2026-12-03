// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-rust project

//! Generates shell completions and the manual page for `hello-agentic-polyglot-rust` on the build host.

#[path = "../src/cli.rs"]
#[allow(dead_code)]
mod cli;

use anyhow::{Context, Result};
use clap::CommandFactory;
use clap_complete::{Shell, generate_to};
use clap_mangen::Man;
use std::path::PathBuf;

fn main() -> Result<()> {
    let out_dir = std::env::args_os()
        .nth(1)
        .map_or_else(|| PathBuf::from("target/cli-assets"), PathBuf::from);
    let completions_dir = out_dir.join("completions");
    let man_dir = out_dir.join("man");
    std::fs::create_dir_all(&completions_dir)
        .with_context(|| format!("creating {}", completions_dir.display()))?;
    std::fs::create_dir_all(&man_dir).with_context(|| format!("creating {}", man_dir.display()))?;

    let mut command = cli::Cli::command();
    let bin = "hello-agentic-polyglot-rust";
    for shell in [Shell::Bash, Shell::Zsh, Shell::Fish, Shell::PowerShell] {
        generate_to(shell, &mut command, bin, &completions_dir)
            .with_context(|| format!("generating {shell} completion"))?;
    }

    let man_path = man_dir.join("hello-agentic-polyglot-rust.1");
    let mut man_bytes = Vec::new();
    Man::new(command)
        .render(&mut man_bytes)
        .context("rendering man page")?;
    std::fs::write(&man_path, man_bytes)
        .with_context(|| format!("writing {}", man_path.display()))?;
    Ok(())
}
