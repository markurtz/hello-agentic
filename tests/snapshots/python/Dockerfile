# syntax=docker/dockerfile:1
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-python project
# Managed by markurtz/template (version in .copier-answers.yml) — local edits are kept by copier update but may conflict
# Built on Docker Hardened Images from dhi.io: run `docker login dhi.io` once with a
# Docker account. `mise run oci:build` builds it, and Dependabot bumps the base tags.
#
# build:   the -dev image (shell, root). uv installs the locked runtime dependencies,
#          then the wheel `mise run python:build` checked, never the source tree.
# runtime: no shell and no package manager, runs as the nonroot user.

FROM dhi.io/uv:0.11 AS uv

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
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=dist,target=/dist \
    uv pip install --python /app/.venv/bin/python --no-deps /dist/template_python-*.whl

FROM dhi.io/python:3.15 AS runtime
LABEL org.opencontainers.image.source="https://github.com/markurtz/template-python" \
      org.opencontainers.image.description="Python package template with uv, ruff, ty, pytest and a Zensical docs site" \
      org.opencontainers.image.licenses="Apache-2.0"
WORKDIR /app
COPY --from=build /app/.venv /app/.venv
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
USER nonroot
ENTRYPOINT ["template-python"]
CMD ["--help"]
