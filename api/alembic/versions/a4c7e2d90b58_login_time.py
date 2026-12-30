"""Keep when a person gave the password.

An admin removes the second factor of somebody else only a moment after a sign-in. A session from before
has no time, so its admin signs in once more.

Revision ID: a4c7e2d90b58
Revises: e8b3d5f1a962
Create Date: 2026-12-30 12:00:00.000000
"""

import sqlalchemy as sa
from alembic import op
from alembic.operations import Operations

revision: str = "a4c7e2d90b58"
down_revision: str | None = "e8b3d5f1a962"


def _ops() -> Operations:
    """Return the typed operations of the running migration."""
    return Operations(op.get_context())


def upgrade() -> None:
    """Add the time."""
    ops = _ops()
    ops.execute("SET LOCAL lock_timeout = '5s'")
    ops.add_column(
        "login_sessions", sa.Column("signed_in_at", sa.DateTime(timezone=True), nullable=True)
    )


def downgrade() -> None:
    """Drop it."""
    ops = _ops()
    ops.execute("SET LOCAL lock_timeout = '5s'")
    ops.drop_column("login_sessions", "signed_in_at")
