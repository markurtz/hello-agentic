# syntax=docker/dockerfile:1
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
# Managed by markurtz/template (version in .copier-answers.yml) — local edits are kept by copier update but may conflict
# The API image, built from the repo root: `mise run api:build`. Docker Hardened
# Images from dhi.io, like the root Dockerfile.
#
# build:   uv installs the API's locked dependencies, then the root package's and
#          the API's wheels from dist/ (python:build and api:build), never the
#          source tree.
# runtime: no shell and no package manager, runs as the nonroot user on port 8000.
#          template-polyglot-api-migrate applies the migrations it carries.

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
    uv sync --frozen --package template-polyglot-api --no-install-workspace --no-default-groups --no-editable
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=dist,target=/dist \
    uv pip install --python /app/.venv/bin/python --no-deps \
      /dist/template_polyglot-*.whl /dist/template_polyglot_api-*.whl

FROM dhi.io/python:3.15 AS runtime
LABEL org.opencontainers.image.source="https://github.com/markurtz/template-polyglot" \
      org.opencontainers.image.description="HTTP API of template-polyglot" \
      org.opencontainers.image.licenses="Apache-2.0"
WORKDIR /app
COPY --from=build /app/.venv /app/.venv
# The migrations, for template-polyglot-api-migrate (compose's migrate service).
COPY apps/api/alembic.ini /app/alembic.ini
COPY apps/api/migrations /app/migrations
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    API_HOST=0.0.0.0 \
    API_PORT=8000
USER nonroot
EXPOSE 8000
ENTRYPOINT ["template-polyglot-api"]
