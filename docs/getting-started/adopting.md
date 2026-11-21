<!--
Copyright 2026 markurtz

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
-->

# Adopting an Existing Repo

copier cannot update a repo it did not create, so an existing repo needs one adoption PR. After that it gets the weekly `copier update` PR like any rendered repo.

!!! info "Arrives in phase 2"
    `mise run template:adopt` ships with the python block, because the first repos to adopt (git-versioned and disdantic) are Python repos.

## What adoption does

1. Infers answers from the repo: name and package from `pyproject.toml`, blocks from the files present, and owner from the git remote. It writes a draft answers file for you to check.
1. Runs `copier copy --trust` onto a new branch over the existing tree, keeping your files where copier would conflict and writing `.rej` files.
1. Applies the scripted moves for the repo, such as `tests/python/` to `tests/`.
1. Opens one PR with a checklist of the manual steps that remain.
