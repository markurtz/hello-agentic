# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-apache2.0 project
# Managed by markurtz/template (version in .copier-answers.yml) — local edits are kept by copier update but may conflict
# shellcheck shell=bash
#
# Shared helpers for the core file tasks. Sourced, never run: mise only runs
# executable files, and this one is not.
#
#   core_files <pathspec>...   tracked and untracked (not ignored) files that
#                              match, one per line. Honors:
#                                usage_files    explicit files from the task args
#                                CHANGED_ONLY=1 only files changed since CHANGED_BASE
#                                CHANGED_BASE   merge-base ref (default origin/main)
#   core_shell_files           shell scripts: *.sh, *.bash and file tasks whose
#                              shebang runs sh or bash
#   core_run <label> <cmd>...  run a command with a one-line label, or report a
#                              skip when the command has no files to work on
#   core_read <array> <cmd>... read a command's output lines into <array>
#
# Bash 3.2 compatible (macOS /bin/bash): no mapfile, and arrays that may be
# empty expand as ${name[@]+"${name[@]}"} so `set -u` accepts them.

core_read() {
	local __name=$1 __line
	shift
	eval "$__name=()"
	while IFS= read -r __line; do
		eval "$__name+=(\"\$__line\")"
	done < <("$@")
}

core_files() {
	if [ -n "${usage_files:-}" ]; then
		# Explicit files win; keep only the ones the pathspecs match. mise passes
		# them shell-quoted in one string, so eval splits them back into words.
		local -a __files
		eval "__files=(${usage_files})"
		git ls-files --cached --others --exclude-standard -- "$@" | grep -Fxf <(printf '%s\n' ${__files[@]+"${__files[@]}"}) || true
		return
	fi
	if [ "${CHANGED_ONLY:-0}" = "1" ]; then
		local base
		base=$(git merge-base HEAD "${CHANGED_BASE:-origin/main}" 2>/dev/null \
			|| git rev-parse --verify --quiet HEAD 2>/dev/null || true)
		{
			if [ -n "$base" ]; then
				git diff --name-only --diff-filter=d "$base" -- "$@"
			else
				git ls-files --cached -- "$@" # no commits yet: everything staged is new
			fi
			git ls-files --others --exclude-standard -- "$@"
		} | sort -u
		return
	fi
	git ls-files --cached --others --exclude-standard -- "$@" | while IFS= read -r path; do
		if [ -f "$path" ]; then printf '%s\n' "$path"; fi
	done
}

core_shell_files() {
	core_files '*.sh' '*.bash' '.mise/tasks/**' | while IFS= read -r path; do
		case "$path" in
			*.sh | *.bash) printf '%s\n' "$path" ;;
			*) if head -n 1 "$path" | grep -qE '^#!.*[/ ](ba)?sh( |$)'; then printf '%s\n' "$path"; fi ;;
		esac
	done
}

core_run() {
	local label=$1
	shift
	printf '%s\n' "-- core: ${label}"
	"$@"
}
