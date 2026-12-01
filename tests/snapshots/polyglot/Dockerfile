# syntax=docker/dockerfile:1
# check=error=true
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
# Managed by markurtz/template (version in .copier-answers.yml) — local edits are kept by copier update but may conflict
# Built on Docker Hardened Images from dhi.io: run `docker login dhi.io` once with a
# Docker account. `mise run oci:build` builds it, and Renovate bumps the base tags.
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
    --mount=type=bind,source=crates/python-ext/pyproject.toml,target=crates/python-ext/pyproject.toml \
    --mount=type=bind,source=apps/api/pyproject.toml,target=apps/api/pyproject.toml \
    uv sync --frozen --no-install-project --no-default-groups --no-editable
# Exactly one wheel: build with `mise run oci:build`, which runs python:build first.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=dist,target=/dist \
    set -- /dist/template_polyglot-*.whl \
    && if [ "$#" -ne 1 ] || [ ! -f "$1" ]; then \
         echo "Need exactly one wheel in dist/: run mise run oci:build" >&2; exit 1; \
       fi \
    && uv pip install --python /app/.venv/bin/python --no-deps "$1"
# The compiled core when dist/ holds a wheel for this platform: python-ext:build makes
# this machine's, and a release downloads every platform's. Without one the package
# runs in pure Python, so a missing wheel is a note, not a failure.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=dist,target=/dist \
    uv pip install --python /app/.venv/bin/python --no-deps --no-index --find-links /dist \
      template_polyglot_core \
    || echo "No template-polyglot-core wheel for this platform in dist/: pure Python" >&2

FROM dhi.io/python:3.15 AS runtime
LABEL org.opencontainers.image.source="https://github.com/markurtz/template-polyglot" \
      org.opencontainers.image.description="Polyglot template with a Python root package, Rust crates, WebAssembly, a web app, an API, notebooks, a desktop app and a Zensical docs site" \
      org.opencontainers.image.licenses="Apache-2.0"
WORKDIR /app
COPY --from=build /app/.venv /app/.venv
COPY LICENSE NOTICE /usr/share/doc/template-polyglot/
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
# nonroot, by number: Kubernetes runAsNonRoot can only verify a numeric user.
USER 65532:65532
ENTRYPOINT ["template-polyglot"]
CMD ["--help"]
