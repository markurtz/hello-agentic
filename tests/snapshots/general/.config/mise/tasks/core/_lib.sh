# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-apache2.0 project
# Managed by markurtz/template (version in .copier-answers.yml) — local edits are kept by copier update but may conflict
# shellcheck shell=bash
#
# Shared helpers for the core file tasks. Sourced, never run: mise only runs
# executable files, and this one is not.
#
#   core_files <pathspec>...   tracked and untracked (not ignored) files that
#                              match, one per line, leaving out files that
#                              .gitattributes marks skip-checks. Honors:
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
	local __name=$1 __line __out
	shift
	eval "$__name=()"
	# A plain substitution, not <(...): the command's exit status reaches the caller.
	__out=$("$@") || return
	[ -n "$__out" ] || return 0
	while IFS= read -r __line; do
		eval "$__name+=(\"\$__line\")"
	done <<<"$__out"
}

# git with paths printed as they are (non-ASCII names unquoted).
__core_git() {
	git -c core.quotepath=off "$@"
}

core_files() {
	__core_candidates "$@" | __core_unskipped
}

# Drop the files .gitattributes marks `skip-checks` (rendered snapshots, vendored
# code): formatters and linters never touch them.
__core_unskipped() {
	if git rev-parse --git-dir >/dev/null 2>&1; then
		__core_git check-attr --stdin skip-checks | awk -F': skip-checks: ' '$2 != "set" && $2 != "true" { print $1 }'
	else
		cat
	fi
}

__core_candidates() {
	if [ -n "${usage_files:-}" ]; then
		# Explicit files win; keep only the ones the pathspecs match. mise passes
		# them shell-quoted in one string, so eval splits them back into words.
		# A ./ prefix or a trailing / is dropped, and a folder stands for its files.
		local -a __files
		local __wanted="" __file __path __want
		eval "__files=(${usage_files})"
		for __file in ${__files[@]+"${__files[@]}"}; do
			__file=${__file#./}
			__wanted+="${__file%/}"$'\n'
		done
		__core_git ls-files --cached --others --exclude-standard -- "$@" | while IFS= read -r __path; do
			while IFS= read -r __want; do
				[ -n "$__want" ] || continue
				case "$__path" in
					"$__want" | "$__want"/*)
						printf '%s\n' "$__path"
						break
						;;
				esac
			done <<<"$__wanted"
		done
		return
	fi
	if [ "${CHANGED_ONLY:-0}" = "1" ]; then
		local base
		base=$(git merge-base HEAD "${CHANGED_BASE:-origin/main}" 2>/dev/null \
			|| git rev-parse --verify --quiet HEAD 2>/dev/null || true)
		{
			if [ -n "$base" ]; then
				__core_git diff --name-only --diff-filter=d "$base" -- "$@"
			else
				__core_git ls-files --cached -- "$@" # no commits yet: everything staged is new
			fi
			__core_git ls-files --others --exclude-standard -- "$@"
		} | sort -u
		return
	fi
	__core_git ls-files --cached --others --exclude-standard -- "$@" | while IFS= read -r path; do
		if [ -f "$path" ]; then printf '%s\n' "$path"; fi
	done
}

core_shell_files() {
	core_files '*.sh' '*.bash' '.config/mise/tasks/**' | while IFS= read -r path; do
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
