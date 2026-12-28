"""Keep signed-in browsers and the tokens of programs and calendar links.

Revision ID: c4a9e2b7d831
Revises: b3f8d1a6c527
Create Date: 2026-12-28 13:00:00.000000
"""

import sqlalchemy as sa
from alembic import op
from alembic.operations import Operations

revision: str = "c4a9e2b7d831"
down_revision: str | None = "b3f8d1a6c527"


def _ops() -> Operations:
    """Return the typed operations of the running migration."""
    return Operations(op.get_context())


def upgrade() -> None:
    """Add both tables."""
    ops = _ops()
    ops.create_table(
        "login_sessions",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("subject", sa.String(255), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    ops.create_index("ix_login_sessions_expires_at", "login_sessions", ["expires_at"])
    ops.create_table(
        "access_tokens",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("owner", sa.String(255), nullable=False),
        sa.Column("owner_name", sa.String(120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_used_on", sa.Date(), nullable=True),
    )
    ops.create_index("ix_access_tokens_kind_owner", "access_tokens", ["kind", "owner"])


def downgrade() -> None:
    """Drop both. Everybody signs in again, and programs need new tokens."""
    ops = _ops()
    ops.drop_table("access_tokens")
    ops.drop_table("login_sessions")
