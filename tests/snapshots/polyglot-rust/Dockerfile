# syntax=docker/dockerfile:1
# check=error=true
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-rust project
# Managed by markurtz/hello-agentic (version in .copier-answers.yml) — local edits are kept by copier update but may conflict
# Built on Docker Hardened Images from dhi.io: run `docker login dhi.io` once with a
# Docker account. `mise run oci:build` builds it; Renovate's pinDigests rule pins and
# bumps base image digests (with Dependabot or none, pin @sha256:... digests by hand).
#
# build:   the -dev image (shell, root). uv installs the locked runtime dependencies,
#          then the wheel `mise run python:build` checked, never the source tree.
# runtime: no shell and no package manager, runs as the nonroot user (65532).

# The uv minor matches the uv pin in .config/mise/conf.d/core.toml, which wrote uv.lock.
FROM dhi.io/uv:0.13 AS uv

FROM dhi.io/python:3.15-dev AS build
COPY --from=uv /usr/local/bin/uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv
WORKDIR /src
# --frozen: python:setup (uv sync --locked) checks uv.lock in CI, and checking it here
# would need every workspace member's sources; their pyproject.toml are enough.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=packages/python/pyproject.toml,target=packages/python/pyproject.toml \
    --mount=type=bind,source=crates/python-ext/pyproject.toml,target=crates/python-ext/pyproject.toml \
    uv sync --frozen --package hello-agentic-polyglot-rust --no-install-workspace --no-default-groups --no-editable
# Exactly one wheel: build with `mise run oci:build`, which runs python:build first.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=dist,target=/dist \
    set -- /dist/hello_agentic_polyglot_rust-*.whl \
    && if [ "$#" -ne 1 ] || [ ! -f "$1" ]; then \
         echo "Need exactly one wheel in dist/: run mise run oci:build" >&2; exit 1; \
       fi \
    && uv pip install --python /app/.venv/bin/python --no-deps "$1"
# The compiled core when dist/ holds a Linux wheel for this architecture:
# python-ext:build makes this machine's (macOS hosts produce macosx wheels, not Linux),
# and a release downloads every platform's. Absent means pure Python; a broken
# matching wheel fails the build instead of falling back silently.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=dist,target=/dist \
    arch=$(uname -m); found=0; \
    for w in /dist/hello_agentic_polyglot_rust_core-*-manylinux_*"$arch"*.whl /dist/hello_agentic_polyglot_rust_core-*-linux_"$arch"*.whl; do \
      if [ -f "$w" ]; then found=1; break; fi; \
    done; \
    if [ "$found" -eq 1 ]; then \
      uv pip install --python /app/.venv/bin/python --no-deps --no-index --find-links /dist \
        hello_agentic_polyglot_rust_core; \
    else \
      echo "No hello-agentic-polyglot-rust-core wheel for linux/$arch in dist/: pure Python" >&2; \
    fi

FROM dhi.io/python:3.15 AS runtime
LABEL org.opencontainers.image.source="https://github.com/markurtz/hello-agentic-polyglot-rust" \
      org.opencontainers.image.description="Rust-first polyglot template with a root Rust crate, a CLI, a Python package and PyO3 binding, a WebAssembly package, a Zensical docs site and a container image" \
      org.opencontainers.image.licenses="Apache-2.0"
WORKDIR /app
COPY --from=build /app/.venv /app/.venv
COPY LICENSE NOTICE /usr/share/doc/hello-agentic-polyglot-rust/
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
# nonroot, by number: Kubernetes runAsNonRoot can only verify a numeric user.
USER 65532:65532
ENTRYPOINT ["hello-agentic-polyglot-rust"]
CMD ["--help"]
