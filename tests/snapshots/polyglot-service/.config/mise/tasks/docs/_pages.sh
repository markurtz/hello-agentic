# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
# Managed by markurtz/hello-agentic (version in .copier-answers.yml) — local edits are kept by copier update but may conflict
# shellcheck shell=bash
#
# Shared helpers for the gh-pages tasks. Sourced, never run. Bash 3.2 compatible.
#
#   pages_open             check out gh-pages (fetched from origin when it exists,
#                          a new orphan branch otherwise) into a temporary worktree
#                          at $PAGES_DIR; an EXIT trap removes it however the task ends
#   pages_noindex <dir>    insert <meta name="robots" content="noindex, nofollow">
#                          into HTML files in <dir> (for PR previews)
#   pages_close <message> <push>
#                          commit the worktree's changes and push when <push> is true

PAGES_DIR=""

pages_noindex() {
	python3 - "$1" <<'PY'
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1])
meta = '<meta name="robots" content="noindex, nofollow">'
has_noindex = re.compile(
    r'<meta\b(?=[^>]*\bname=["\']robots["\'])(?=[^>]*\bcontent=["\'][^"\']*\bnoindex\b)[^>]*>',
    re.I,
)
head_end = re.compile(r"</head>", re.I)
for path in root.rglob("*.html"):
    if path.is_symlink() or not path.is_file():
        continue
    text = path.read_text(encoding="utf-8", errors="ignore")
    if has_noindex.search(text):
        continue
    updated, count = head_end.subn(f"{meta}\n</head>", text, count=1)
    if count:
        path.write_text(updated, encoding="utf-8")
PY
}

pages_cleanup() {
	if [ -n "$PAGES_DIR" ] && [ -d "$PAGES_DIR" ]; then
		git worktree remove --force "$PAGES_DIR" 2>/dev/null || rm -rf "$PAGES_DIR"
		git worktree prune
	fi
}

pages_open() {
	PAGES_DIR=$(mktemp -d)
	trap pages_cleanup EXIT
	# Only a missing remote branch starts a new one: an unreachable origin or a
	# failed fetch stops here, so a push can never replace the site with an empty tree.
	if git remote get-url origin >/dev/null 2>&1; then
		local status=0
		git ls-remote --exit-code --heads origin gh-pages >/dev/null || status=$?
		case $status in
			0)
				if ! git fetch --quiet origin gh-pages:gh-pages; then
					echo "docs: cannot update the local gh-pages from origin (diverged?); fix it or delete the local branch" >&2
					exit 1
				fi
				;;
			2) ;; # origin has no gh-pages yet
			*)
				echo "docs: cannot read gh-pages from origin (exit $status)" >&2
				exit 1
				;;
		esac
	fi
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
