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

# Updating Rendered Repos

Every rendered repo receives template changes through a weekly `copier update` PR on a `copier/update` branch.

## How a change reaches your repo

1. A generator release tags `vX.Y.Z` and lists any **Migrations** in the changelog.
1. The weekly maintenance job runs `copier update --trust --defaults --conflict inline` and opens or updates the PR, copying the migrations section into the PR body.
1. Conflicts stay as inline markers and the PR is labelled for a human or an agent.

## Local edits

Vendored files carry a header line, `Managed by markurtz/template vX.Y.Z`. copier keeps your edits to them, but an edit near a template change can conflict. Prefer the hand-written sections that derived files keep between `<!-- agents:keep:<id> -->` markers.

## Migrations

A release that moves files or needs manual steps is a major version. Its migrations run inside `copier update`, are idempotent, and are covered by the generator's update tests.
