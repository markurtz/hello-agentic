# syntax=docker/dockerfile:1
# check=error=true
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-python project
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
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    uv sync --locked --no-install-project --no-default-groups --no-editable
# Exactly one wheel: build with `mise run oci:build`, which runs python:build first.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=dist,target=/dist \
    set -- /dist/hello_agentic_python-*.whl \
    && if [ "$#" -ne 1 ] || [ ! -f "$1" ]; then \
         echo "Need exactly one wheel in dist/: run mise run oci:build" >&2; exit 1; \
       fi \
    && uv pip install --python /app/.venv/bin/python --no-deps "$1"

FROM dhi.io/python:3.15 AS runtime
LABEL org.opencontainers.image.source="https://github.com/markurtz/hello-agentic-python" \
      org.opencontainers.image.description="Python package template with uv, ruff, ty, pytest, a Zensical docs site and a container image" \
      org.opencontainers.image.licenses="Apache-2.0"
WORKDIR /app
COPY --from=build /app/.venv /app/.venv
COPY LICENSE NOTICE /usr/share/doc/hello-agentic-python/
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
# nonroot, by number: Kubernetes runAsNonRoot can only verify a numeric user.
USER 65532:65532
ENTRYPOINT ["hello-agentic-python"]
CMD ["--help"]
