"""Add the links to an account, and who has signed in.

Every session ends once: a session from before cannot be found by the short name of its person, so it
would outlive a removal.

Revision ID: e8b3d5f1a962
Revises: d1f6b3c8a240
Create Date: 2026-12-29 20:00:00.000000
"""

import sqlalchemy as sa
from alembic import op
from alembic.operations import Operations
from sqlalchemy.dialects.postgresql import UUID

revision: str = "e8b3d5f1a962"
down_revision: str | None = "d1f6b3c8a240"


def _ops() -> Operations:
    """Return the typed operations of the running migration."""
    return Operations(op.get_context())


def upgrade() -> None:
    """Add both tables, and sign everybody out."""
    ops = _ops()
    ops.execute("SET LOCAL lock_timeout = '5s'")
    ops.create_table(
        "known_people",
        sa.Column("username", sa.String(100), primary_key=True),
        sa.Column("subject", sa.String(255), nullable=False),
        sa.Column("last_login_on", sa.Date(), nullable=False),
    )
    ops.create_index("ix_known_people_subject", "known_people", ["subject"])
    ops.create_table(
        "account_links",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("username", sa.String(100), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("created_by", sa.String(120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
    )
    ops.create_index(
        "ix_account_links_open",
        "account_links",
        ["kind", "username"],
        unique=True,
        postgresql_where=sa.text("used_at IS NULL"),
    )
    ops.execute("DELETE FROM login_sessions")


def downgrade() -> None:
    """Drop both. Open invitations stop working."""
    ops = _ops()
    ops.execute("SET LOCAL lock_timeout = '5s'")
    ops.drop_table("account_links")
    ops.drop_table("known_people")
