# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project

<%
summary = " ".join((message or "schema change").replace('"""', "'''").split())
summary = summary[:1].upper() + summary[1:].rstrip(".")
revises = (
    ", ".join(down_revision)
    if isinstance(down_revision, (list, tuple))
    else (down_revision or "(none)")
)
%>\
"""${summary}.

Revision ID: ${up_revision}
Revises: ${revises}
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
${imports if imports else ""}
revision: str = ${repr(up_revision)}
down_revision: str | Sequence[str] | None = ${repr(down_revision)}
branch_labels: str | Sequence[str] | None = ${repr(branch_labels)}
depends_on: str | Sequence[str] | None = ${repr(depends_on)}


def upgrade() -> None:
    """Apply the migration."""
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    """Revert the migration."""
    ${downgrades if downgrades else "pass"}
