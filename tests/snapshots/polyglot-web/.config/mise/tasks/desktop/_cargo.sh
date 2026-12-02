# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project
# Managed by markurtz/hello-agentic (version in .copier-answers.yml) — local edits are kept by copier update but may conflict
# shellcheck shell=bash
#
# Sourced by the desktop tasks, never run. Sets cargo_args for the desktop crate's
# own workspace: its manifest, and --locked once its Cargo.lock exists (a fresh
# render writes the lockfile on its first build).

# shellcheck disable=SC2034 # read by the task that sources this file
cargo_args=(--manifest-path apps/desktop/src-tauri/Cargo.toml)
if [ -f apps/desktop/src-tauri/Cargo.lock ]; then
	cargo_args+=(--locked)
fi
