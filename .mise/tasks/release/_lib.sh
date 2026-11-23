# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
# Rendered from markurtz/template's own blocks by `mise run self`: change the template, then rerun.
# shellcheck shell=bash
#
# Shared helpers for the release tasks. Sourced, never run.
#
#   release_version <tag>   check a vX.Y.Z or vX.Y.Z-rc.N tag and print X.Y.Z[-rc.N]
#   release_notes <version> print the version's CHANGELOG.md section, heading excluded

release_version() {
	local tag=$1
	if ! [[ "$tag" =~ ^v[0-9]+\.[0-9]+\.[0-9]+(-(alpha|beta|rc)\.[0-9]+)?$ ]]; then
		echo "release: $tag is not a vX.Y.Z or vX.Y.Z-rc.N tag" >&2
		return 2
	fi
	printf '%s\n' "${tag#v}"
}

release_notes() {
	awk -v version="$1" '
		/^## / { if (found) exit; if (index($0, "## [" version "]") == 1) { found = 1; next } }
		found { print }
	' CHANGELOG.md
}
