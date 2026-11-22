# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-apache2.0 project
# Managed by markurtz/template (version in .copier-answers.yml) — local edits are kept by copier update but may conflict
# shellcheck shell=bash
#
# Shared helpers for the gh-pages tasks. Sourced, never run. Bash 3.2 compatible.
#
#   pages_open             check out gh-pages (fetched from origin when it exists,
#                          a new orphan branch otherwise) into a temporary worktree
#                          at $PAGES_DIR; an EXIT trap removes it however the task ends
#   pages_close <message> <push>
#                          commit the worktree's changes and push when <push> is true

PAGES_DIR=""

pages_cleanup() {
	if [ -n "$PAGES_DIR" ] && [ -d "$PAGES_DIR" ]; then
		git worktree remove --force "$PAGES_DIR" 2>/dev/null || rm -rf "$PAGES_DIR"
		git worktree prune
	fi
}

pages_open() {
	PAGES_DIR=$(mktemp -d)
	trap pages_cleanup EXIT
	git fetch --quiet origin gh-pages:gh-pages 2>/dev/null || true
	if ! git show-ref --verify --quiet refs/heads/gh-pages; then
		# Start the branch from a root commit with an empty tree. Unlike
		# `worktree add --orphan` (git 2.42+; macOS ships 2.39) this works on
		# any git and in a repo with no commits yet.
		local root
		root=$(git commit-tree -m "docs: start gh-pages" "$(git mktree </dev/null)")
		git branch --quiet gh-pages "$root"
	fi
	git worktree add --quiet "$PAGES_DIR" gh-pages
	touch "$PAGES_DIR/.nojekyll"
}

pages_close() {
	local message=$1 push=$2
	git -C "$PAGES_DIR" add -A
	if git -C "$PAGES_DIR" diff --cached --quiet; then
		printf '%s\n' "-- docs: gh-pages unchanged"
		return
	fi
	# The site is generated output; the repo's hooks and their config live on main.
	git -C "$PAGES_DIR" commit --quiet --no-verify --message "$message"
	if [ "$push" = "true" ]; then
		git -C "$PAGES_DIR" push --quiet origin gh-pages
	fi
	printf '%s\n' "-- docs: $message"
}
