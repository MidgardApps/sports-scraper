"""Remember the prices and lengths that each source said last.

Revision ID: b3f8d1a6c527
Revises: a7e2c9d4f180
Create Date: 2026-12-28 12:00:00.000000
"""

import sqlalchemy as sa
from alembic import op
from alembic.operations import Operations
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "b3f8d1a6c527"
down_revision: str | None = "a7e2c9d4f180"


def _ops() -> Operations:
    """Return the typed operations of the running migration."""
    return Operations(op.get_context())


def upgrade() -> None:
    """Add the column. Null means that the source was stored before it existed."""
    ops = _ops()
    ops.execute("SET LOCAL lock_timeout = '5s'")
    ops.add_column("event_sources", sa.Column("announced_facts", JSONB(), nullable=True))


def downgrade() -> None:
    """Drop it. The sources say everything again on the next crawl."""
    ops = _ops()
    ops.execute("SET LOCAL lock_timeout = '5s'")
    ops.drop_column("event_sources", "announced_facts")
