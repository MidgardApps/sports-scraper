"""Keep how to read each kind of list of results, and count its model calls apart.

Revision ID: d1f6b3c8a240
Revises: c4a9e2b7d831
Create Date: 2026-12-28 20:00:00.000000
"""

import sqlalchemy as sa
from alembic import op
from alembic.operations import Operations
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "d1f6b3c8a240"
down_revision: str | None = "c4a9e2b7d831"


def _ops() -> Operations:
    """Return the typed operations of the running migration."""
    return Operations(op.get_context())


def _allow(uses: str) -> None:
    """Replace the list of the uses. The table has one row for each use, so the check is quick."""
    ops = _ops()
    ops.execute("ALTER TABLE llm_profiles DROP CONSTRAINT llm_profiles_use")
    ops.execute(
        f"ALTER TABLE llm_profiles ADD CONSTRAINT llm_profiles_use CHECK (use IN ({uses})) NOT VALID"
    )
    ops.execute("ALTER TABLE llm_profiles VALIDATE CONSTRAINT llm_profiles_use")


def upgrade() -> None:
    """Add the table, the counter, and the use."""
    ops = _ops()
    ops.execute("SET LOCAL lock_timeout = '5s'")
    ops.create_table(
        "result_layouts",
        sa.Column("digest", sa.String(64), primary_key=True),
        sa.Column("platform", sa.String(60), nullable=False),
        sa.Column("roles", JSONB(), nullable=False),
        sa.Column("model", sa.String(100), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    ops.add_column(
        "llm_usage",
        sa.Column("results_calls", sa.Integer(), nullable=False, server_default="0"),
    )
    _allow("'worker', 'analysis', 'prefill', 'results'")


def downgrade() -> None:
    """Drop them, with the model that was chosen for the results."""
    ops = _ops()
    ops.execute("SET LOCAL lock_timeout = '5s'")
    ops.execute("DELETE FROM llm_profiles WHERE use = 'results'")
    _allow("'worker', 'analysis', 'prefill'")
    ops.drop_column("llm_usage", "results_calls")
    ops.drop_table("result_layouts")
