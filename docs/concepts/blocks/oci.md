---
title: "The oci Block: Hardened Images and Compose"
description: "How markurtz/hello-agentic builds shell-less non-root Docker Hardened Images, enforces CIS Compose confinement, separates linters cleanly, and publishes multi-arch SLSA v1.2 containers."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# The `oci` Block: Hardened Images and Compose

Container setups rarely fail because an application cannot start. They break when build secrets leak into image layers, runtime containers run as root on writable filesystems, Compose stacks expose ports on every network interface, and third-party CI scanners turn into credential exfiltration vectors. The `oci` block pairs minimal multi-stage images with locked-down Compose runtime defaults behind one consistent `mise` interface locally and in GitHub Actions.

- **Shell-less, numeric non-root runtimes:** Multi-stage builds compile wheels in a `-dev` stage and ship into minimal Apache 2.0 Docker Hardened Images running as numeric `65532:65532` with root-owned application environments.
- **Defense in depth across Compose and E2E:** Three layered Compose files separate shared security controls from local build overrides and deployment policies using `cap_drop: [ALL]`, `read_only: true`, `noexec` temporary mounts, `pids_limit`, and loopback-bound ports.
- **Self-contained checks and fork-safe publishing:** Static linting stays credential-free on every pull request, `mise`-pinned scanning avoids compromised action tags, and trunk/tag builds publish multi-arch GHCR images with `actions/attest` provenance.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Developers, platform engineers, and maintainers looking for a clear overview of the container design, its security rationale, and how to adopt or extend it internally.
> - **Reference Surface:** `Dockerfile`, `.dockerignore`, `compose.yaml`, `compose.override.yaml`, `compose.deploy.yaml`, `.config/{cst,hadolint,dclint}.yaml`, `.config/mise/conf.d/oci.toml`, `blocks/oci/{block.toml,mise.toml.jinja,tools.toml.jinja,ci/*.yml.jinja}`, `includes/ci.jinja`, and `apps/api/Dockerfile` / `examples/compose.yaml` when enabled.
> - **Standards & Specifications:** [OCI Image Spec Annotations](https://github.com/opencontainers/image-spec/blob/main/annotations.md), [Compose Specification](https://compose-spec.io/), [SLSA `v1.2` Build Track](https://slsa.dev/spec/v1.2/build-track-basics), [OpenSSF OSPS Baseline](https://baseline.openssf.org/), [PEP 656](https://peps.python.org/pep-0656/), and [Kubernetes](https://kubernetes.io/) `runAsNonRoot`.

## Why Container Setups Drift and Break

Even small containerized services hit four recurring failure modes as they move from developer laptops to automated pipelines:

1. **Full OS bases and "zero-CVE" illusions hide risk:** Shipping package managers and shells inside production images gives attackers ready-made tools while accumulating OS package advisories. Conversely, minimal distroless images strip package databases (`apk`/`dpkg`), which can blind traditional OS scanners to statically linked libraries—so zero-CVE base images still require rebuild cadence and application-dependency scanning.
2. **Runtime escapes exploit privileges and writable filesystems:** Container runtime bugs such as `Leaky Vessels` (`CVE-2024-21626` in `runc` and `CVE-2024-23651` in BuildKit), the November `2025` `runc` mount-race cluster (`CVE-2025-31133`, `CVE-2025-52565`, `CVE-2025-52881`), and `CVE-2026-41579` repeatedly weaponize root execution, unnecessary Linux capabilities, cache-mount races, and writable runtime directories.
3. **Permissive contexts and fork-PR credentials expose secrets:** Copying an entire repo with `COPY . .` pulls `.git`, `.env`, and local virtual environments into the build daemon, while granting registry tokens to pull requests leaks credentials on fork builds (`OSPS-BR-01.03`).
4. **Mutable scanner actions and missing timestamps break CI trust:** In March `2026`, `CVE-2026-33634` ([CISA KEV](https://www.cisa.gov/known-exploited-vulnerabilities-catalog)) poisoned `76` of `77` mutable version tags in `aquasecurity/trivy-action` to exfiltrate CI secrets, proving that scanning tools themselves need SHA or lockfile pinning—while non-Docker-Hub registries that omit image creation timestamps can stall update bots configured with strict release cooldowns.

## Architecture and Lifecycle Overview

The `oci` block separates static verification (daemon-free on every pull request), authenticated local/CI builds (`dhi.io`), and multi-arch publishing (`main.yml` and `release.yml`):

```mermaid
flowchart LR
    src["Dockerfile and Compose sources"] --> lint["oci-quality hadolint dclint and Trivy IaC"]
    lint --> bld["oci-build BuildKit checks under dhi auth"]
    bld --> test["oci-test-e2e structure test and trivy image"]
    test --> pub["GHCR publish bullfrog egress and SLSA v1.2"]
```

Every layer runs through standard `mise` verbs locally and inside GitHub Actions:

| Layer | Enforcing Task / Workflow | Design Responsibility |
| :--- | :--- | :--- |
| **Build Context & Base** | `.dockerignore`, `Dockerfile`, `oci:lint` | Starts from `*` allowlists, `# syntax=docker/dockerfile:1` + `# check=error=true`, Apache 2.0 `dhi.io` stages, and numeric `USER 65532:65532`. |
| **Static Verification** | `oci:format`, `oci:lint`, `core:security` | Pairs `hadolint` (`trustedRegistries: [dhi.io]`) with `dclint` (`no-unbound-port-interfaces: 2` across root and example Compose) and Dockerfile-scoped `trivy config`. |
| **Build & Structure Tests** | `oci:build`, `oci:test-e2e`, `oci:security` | Builds via BuildKit (`docker buildx`), skips safely without Docker or `dhi.io` login, validates `USER`/`ENTRYPOINT`/absent `/bin/sh` via `cst.yaml`, and scans built images with `mise`-pinned `trivy`. |
| **Compose Hardening** | `compose.yaml`, `compose.override.yaml`, `compose.deploy.yaml` | Separates base service topology and CIS limits (`cap_drop: [ALL]`, `read_only: true`, `noexec` `tmpfs`, `pids_limit`, loopback ports) from local and production overrides. |
| **Publishing & Updates** | `includes/ci.jinja`, `main.yml`, `release.yml`, `dependencies.yml` | Builds multi-arch GHCR images with zero shared PR cache, `bullfrog` egress allowlists, BuildKit SBOM + `actions/attest` SLSA `v1.2` provenance, and cooldown-safe Renovate digest pins. |

## Core Design Pillars

### 1. Multi-Stage Hardened Images and Build-Context Hygiene

Build tooling belongs strictly in the builder stage, never the shipped artifact:

- **Apache 2.0 Docker Hardened Images (`dhi.io`):** Following Docker's December `2025` open-sourcing of [Docker Hardened Images](https://www.docker.com/blog/a-safer-container-ecosystem-with-docker-free-docker-hardened-images/), repositories use `dhi.io/uv`, Debian-based `dhi.io/python:<ver>-dev` builders, and shell-less `dhi.io/python:<ver>` runtimes (matching the shared workspace root minor pin in `.config/mise/conf.d/core.toml`). Using Debian glibc runtimes avoids Alpine `musl` wheel-build friction for Python packages lacking PEP 656 `musllinux` wheels, while non-Python starters begin on current [Alpine Linux](https://alpinelinux.org/) (`dhi.io/alpine-base:3.24` per the [DHI catalog](https://github.com/docker-hardened-images/catalog)).
- **Numeric `USER 65532:65532` and root-owned artifacts:** Builders copy pre-compiled virtual environments (`/app/.venv`) as root and drop to numeric `65532:65532` right before `ENTRYPOINT` (exec form, since `/bin/sh` is removed). Kubernetes rejects named `USER nonroot` under `runAsNonRoot: true`, and root ownership keeps the runtime process from rewriting its installed code.
- **Minimal context and `uv` BuildKit mounts:** `.dockerignore` starts with `*` and allowlists only `pyproject.toml`, `uv.lock`, workspace manifests, wheels in `dist/`, and legal notices. Following the [Astral `uv` Docker guide](https://docs.astral.sh/uv/guides/integration/docker/), builder `RUN` steps set `UV_COMPILE_BYTECODE=1` and `UV_LINK_MODE=copy`, bind-mount lockfiles rather than copying source trees, and install built wheels into `/app/.venv` alongside `org.opencontainers.image.*` labels and bundled `LICENSE` + `NOTICE`.

### 2. Three-File Compose Architecture and CIS Runtime Confinement

Under the Compose Specification (spanning v2 and the `v5.8.0` [Docker Compose](https://github.com/docker/compose/releases) line), environments stay split cleanly without duplicating service graphs:

1. **Base topology and confinement (`compose.yaml`):** Defines `app`, optional `api`/`migrate` services, optional `dhi.io/postgres:19` ([PostgreSQL](https://www.postgresql.org/), using native `dhi.io` UID `70`), health checks, `127.0.0.1:` loopback bindings, `cap_drop: [ALL]`, `read_only: true`, `security_opt: [no-new-privileges:true]`, bounded `pids_limit` (`100` for app/API/migrations/examples; `200` for `db`), and `rw,noexec,nosuid,nodev` `tmpfs` mounts for `/tmp` (blocking execution from writable scratch mounts). When running `api:test-e2e`, `docker run` mirrors `--read-only`, `--cap-drop ALL`, and `--security-opt no-new-privileges:true`.
2. **Local vs. production overlays:** Docker Compose auto-loads `compose.override.yaml` locally (`pull_policy: never` against local builds), whereas integration/deployment workflows pass `-f compose.yaml -f compose.deploy.yaml` (`pull_policy: always` and restart policies).
3. **Measured database exceptions:** When `db` is enabled, `compose.yaml` retains Postgres's `CHOWN`, `DAC_OVERRIDE`, `FOWNER`, `SETGID`, and `SETUID` `cap_add` entries alongside `cap_drop: [ALL]` unless a live `dhi.io/postgres:19` fresh-volume test proves narrower capabilities succeed under host volume permissions.

### 3. Complementary Static Linters, Structure Tests, and Self-Contained Scanning

No single tool audits Dockerfiles, shell snippets inside `RUN`, Compose YAML, built container invariants, and CVEs together:

```dockerfile
# syntax=docker/dockerfile:1
# check=error=true
# 1. Line 1 selects BuildKit syntax; line 2 turns BuildKit Check warnings into hard build errors.
# 2. ShellCheck rules inside RUN are handled statically without a daemon by hadolint.
FROM dhi.io/python:3.15 AS runtime
```

1. **Static linting and Build Checks:** `oci:lint` runs [`hadolint`](https://github.com/hadolint/hadolint/releases) (`trustedRegistries: [dhi.io]` plus embedded ShellCheck) and [`dclint`](https://github.com/zavoloklom/docker-compose-linter/releases) (`no-unbound-port-interfaces: 2`) across `compose*.yaml` and `examples/compose.yaml`, optionally running `docker compose config --quiet` when Compose is installed, while `# check=error=true` promotes [Docker Build Checks](https://docs.docker.com/build/checks/) to build-time errors.
2. **Clear Trivy config boundaries:** Per [Trivy's configuration reference](https://trivy.dev/latest/docs/references/configuration/config-file/), `trivy config` audits Dockerfiles, Kubernetes, Terraform, and Helm rather than Docker Compose—so `dclint` and `TestOciBlock` own Compose hygiene while `core:security` scans Dockerfiles and IaC cleanly.
3. **Runtime assertions and self-contained scanning:** After `oci:build` builds locally (skipping `--sbom`/`--provenance` automatically on classic Docker image stores without a containerd `snapshotter`, and expanding optional array flags in POSIX/Bash 3.2 style), `oci:test-e2e` validates user UID, working directory, entrypoint, legal notices, and absent `/bin/sh` via [Container Structure Test](https://github.com/GoogleContainerTools/container-structure-test/releases), and `oci:security` runs `mise`-pinned `trivy image` (`--scanners vuln,secret --exit-code 1`) without external VEX Hub fetches.

### 4. Fork-Safe CI, Zero-Cache Publishing, and Digest Automation

Pull requests, trunk builds, and tagged releases balance feedback speed with strict secret and cache boundaries:

- **Fork-safe PR separation:** Pull requests always run credential-free `oci-quality` (`oci:format --check` + `oci:lint`), while `oci-build` runs in the `dhi` environment and skips gracefully with a workflow notice on fork PRs lacking `DHI_TOKEN` (documented in the [DHI quickstart](https://docs.docker.com/dhi/get-started/)).
- **Zero-cache multi-arch publishing and SLSA `v1.2`:** Shared publishing macros (`image_publish` in `includes/ci.jinja`) enforce zero-SaaS `bullfrog` egress allowlists (`dhi.io`, `docker.io`, `ghcr.io`, Sigstore), build `linux/amd64,linux/arm64` with `cache-mode: none` (preventing cross-branch PR cache poisoning), emit [BuildKit SBOM and max-mode provenance](https://docs.docker.com/build/metadata/attestations/), set `artifact-metadata: write` + environment package URLs, and sign image provenance with [`actions/attest`](https://github.com/actions/attest) (`gh attestation verify oci://...`).
- **Cooldown-safe digest pinning:** Under [Renovate `minimumReleaseAge`](https://docs.renovatebot.com/key-concepts/minimum-release-age/) (`42+`), `repo:gen` exempts `pinDigest` updates (`null`) and sets global `timestamp-optional`, so missing registry creation timestamps never stall `dhi.io` digest pinning while preserving cooldown buffers whenever timestamps exist.

## Trade-Offs and Alternatives

| Choice Area | `oci` Block Model | Notable Alternatives | Rationale & Trade-Off |
| :--- | :--- | :--- | :--- |
| **Hardened Base Registry** | Apache 2.0 `dhi.io` (`docker login dhi.io`) | **Chainguard (`cgr.dev`)**, **Distroless**, **Debian Slim** | `dhi.io` offers pinned `3.11`–`3.15` Python `-dev`/runtime pairs and `postgres` at zero license cost; free Chainguard limits tags to `:latest`, while anonymous pulls on fork PRs are traded for hardened bases. |
| **Daemon Builder** | BuildKit (`docker buildx` + `# check=error=true`) | **Buildah/Podman**, **[Kaniko](https://github.com/GoogleContainerTools/kaniko)** *(archived `2025-06-03`)* | BuildKit integrates natively with GitHub runners, cache/bind mounts, Build Checks, and OCI attestations without cluster-daemonless setup. |
| **Image Scanning & VEX** | `mise`-pinned `trivy image` (`--scanners vuln,secret`) | **Docker Scout**, **Grype + Syft**, **`--vex repo`** | Avoids external VEX Hub fetches in offline scans (`DHI` [VEX](https://docs.docker.com/dhi/core-concepts/vex/) is not auto-inherited by locally derived `:local` images); [DHI scanning](https://docs.docker.com/dhi/how-to/scan/) with `--vex` remains an easy manual opt-in. |
| **Container Signing** | `actions/attest` (`SLSA v1.2`) + BuildKit SBOM + digest pinning | **Cosign keyless/keyring (`registry.scout.docker.com`) + post-push `syft` attestations** | Zero-secret OIDC provenance keeps GHCR publish jobs fast with no extra CLI binaries or external keyring hosts; clusters enforcing Kyverno `cosign` policies must add signing explicitly. |
| **Compose Port Linting** | `dclint` (`no-unbound-port-interfaces: 2`) | **Custom OPA/Rego policies in Trivy** | Keeps Compose linting in one Node-based tool instead of duplicating checks across custom Rego bundles. |

> [!WARNING]
> **When to Adapt These Defaults**
> Repositories requiring live image builds on unprivileged external fork PRs without `DHI_TOKEN`, workloads spawning more than `100` concurrent processes/threads or executing binaries inside `/tmp`, Kubernetes clusters enforcing [DHI Cosign keyring verification](https://docs.docker.com/dhi/how-to/verify/) or Kyverno admission policies, or high-churn pipelines hitting base-OS false positives that benefit from `--vex` export should override `dhi.io` bases, `pids_limit`/`tmpfs` flags, or `oci:security` flags explicitly per service.

## Adopting Externally and Extending Internally

### Adopting Outside `markurtz/hello-agentic`

You can apply the same hardened container model in any standalone repository:

1. **Isolate build and runtime stages:** Begin `Dockerfile` with `# syntax=docker/dockerfile:1` and `# check=error=true`, default `.dockerignore` to `*` with explicit `!` allowlists, compile dependencies in a `-dev` stage, copy root-owned `/app/.venv` into a shell-less runtime, and end with `USER 65532:65532`.
2. **Harden Compose defaults centrally:** Put `cap_drop: [ALL]`, `read_only: true`, `security_opt: [no-new-privileges:true]`, bounded `pids_limit`, `rw,noexec,nosuid,nodev` `tmpfs` mounts, and `127.0.0.1:` ports in `compose.yaml`, keeping local `pull_policy: never` in `compose.override.yaml` and prod policies in `compose.deploy.yaml`.
3. **Separate linters, structure tests, and OIDC attestations:** Gate PRs statically with `hadolint` and `dclint` (`no-unbound-port-interfaces: 2`), verify `USER`/`/bin/sh` absence with `container-structure-test`, scan images via lockfile-pinned `trivy`, and publish multi-arch tags with zero shared cache plus `actions/attest`.

### Extending Internally in `markurtz/hello-agentic`

When tailoring a generated repository or adding new containerized services inside this template:

- **Adding a new service to Compose:** Add the service under `compose.yaml`, `compose.override.yaml`, and `compose.deploy.yaml` keeping `name:` uniform, loopback-binding published ports (`127.0.0.1:`), and setting `cap_drop: [ALL]`, `read_only: true`, `security_opt: [no-new-privileges:true]`, `pids_limit`, and hardened `tmpfs` options so `dclint` and `TestOciBlock` stay green.
- **Customizing API, DB, or non-Python images:** Non-Python projects extend `dhi.io/alpine-base:3.24` by adding a `-dev` build stage above `AS runtime`; `api` + `db` projects mirror the same hardening across `apps/api/Dockerfile` and `api:test-e2e`.
- **Adjusting tool versions or `dhi.io` updates:** Tool pins for `hadolint`, `container-structure-test`, and `dclint` live in seed-once `.config/mise/conf.d/oci.toml`, while `repo:gen` preserves Renovate's `pinDigest` and global `timestamp-optional` rules across `.github/renovate.json5`.

## See Also and References

- **Peer block & supply-chain guides:** [The `python` Block: Packaging and Quality Gates](python.md) · [End-to-End Supply-Chain Defense and SLSA](../tooling/supply-chain-defense-in-depth.md) · [Security Policy, Security Insights, and OSPS Baseline](../tooling/security-and-osps-baseline.md) · [Licensing, REUSE 3.3, SPDX and NOTICE](../tooling/licensing-reuse-and-notices.md)
- **Workflow & automation guides:** [The Staged CI Pipeline and PR Gate](../workflows/ci-pipeline-and-pr-checks.md) · [Release Engineering and Trusted Publishing](../workflows/release-workflows.md) · [Dependency Automation, Cooldowns and Update Pipelines](../workflows/dependency-automation.md)
- **User guides & reference:** [Verifying Releases](../../guides/verifying-releases.md) · [Architecture Overview](../../project/architecture.md) · [Blocks Reference](../../reference/blocks.md) · [Verbs Reference](../../reference/verbs.md)
