<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# GitHub Setup and Releasing

A render works locally as soon as `mise run setup` finishes. On GitHub it needs one setup pass: the repository settings, the bots app and the secrets. Until then the jobs that need them skip with a notice, so nothing fails, but nothing is published and the weekly update PRs never open.

## 1. Push and apply the settings

```bash
gh repo create my-org/my-project --public --source . --push
mise run repo:apply --dry-run   # print every call it would make
mise run repo:apply             # needs gh signed in with admin rights on the repo
```

`repo:apply` reads `.github/settings.toml` and sets the merge rules, security switches, Actions policy, Pages, the environments with their reviewers and branch rules, the rulesets and the labels. It is safe to rerun. The weekly `settings-drift` job runs `repo:apply --check` and opens an issue when GitHub and the file differ; change the file, not the settings page.

## 2. Create the bots app

Release tags, Renovate (the `renovate.yml` workflow, which opens the dependency, mise pin and template update PRs) and the drift issue use a GitHub App token, so their pushes and PRs start CI (the default `GITHUB_TOKEN` does not). Renovate runs in the repo itself: there is no Mend app to install and no account to create.

1. Create a GitHub App owned by the repo owner, with the permissions `SECRETS.md` lists, and install it on the repo.
1. Set the repository variable `BOTS_APP_CLIENT_ID` to its Client ID.
1. Add its private key as the secret `BOTS_APP_PRIVATE_KEY` in the `bots` environment.
1. Put its slug in `[bots] app_slug` in `.github/settings.toml` and rerun `repo:apply`, so the app may bypass the rulesets it needs to.

## 3. Add the secrets

`SECRETS.md` is generated from the blocks you turned on: every secret and variable, the environment it lives in and how to create it. `mise run repo:apply` warns about each one that is still missing. The usual ones:

| Secret or variable | Environment | For |
| :-- | :-- | :-- |
| `DHI_USERNAME`, `DHI_TOKEN` | `dhi`, `ghcr` and `bots` (for Renovate) | Pulling Docker Hardened Images (oci) |
| `ANTHROPIC_API_KEY` (or the engine's key) | `agents` | The CI agent jobs |

Package registries need no tokens: PyPI, crates.io and npm publish through trusted publishing (OIDC). Register the repo, the `release.yml` workflow and its environment (`pypi`, `crates` or `npm`) as a trusted publisher on each registry before the first release.

## 4. Release

1. Write the release's section in `CHANGELOG.md` under its version.
1. Run the **release-manual** workflow and enter the version. It checks the changelog section and pushes the `vX.Y.Z` tag with the bots app token.
1. The tag starts **release**: it verifies, builds every package, waits for the owner's approval in the `release` environment, publishes to each registry, uploads the assets with their attestations to a draft GitHub release and publishes it last, then deploys the versioned docs.

The `release-pr` workflow (one release PR kept up to date from the Conventional Commits) stays off until gitversioned ships it; set the variable `RELEASE_PR_ENABLED=true` to try it.

## 5. Badges

The README's badges come from `.config/readme.toml` and the repo itself, and `mise run repo:gen` keeps them current. Two of them need a step on another site:

- **OpenSSF Scorecard** shows once the weekly `security` workflow has published a result, which it does for public repositories.
- **OpenSSF Best Practices** is a self-certification. Sign in at [bestpractices.dev](https://www.bestpractices.dev), add the project and answer its questions, then set `bestpractices_id` in `.config/readme.toml` to the project's number (or pass `--data bestpractices_id=12345` when rendering) and run `mise run repo:gen`. Until then the badge stays hidden.
