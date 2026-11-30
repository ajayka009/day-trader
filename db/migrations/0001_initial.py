"""Initial schema: every table of docs/spec/DATA-MODEL.md, generated into sql/0001_initial.sql.

Revision ID: 0001
Revises:
"""

from pathlib import Path

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

SQL = Path(__file__).with_name("sql") / "0001_initial.sql"


def upgrade() -> None:
    # Run on the driver connection so the multi-statement script and its $$-quoted function body pass
    # through unparsed (psycopg uses the simple query protocol when no parameters are given).
    op.get_bind().connection.driver_connection.execute(SQL.read_text())


def downgrade() -> None:
    raise NotImplementedError("forward-only migrations")
