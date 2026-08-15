"""Add assignee name and designation to tasks."""

import sqlalchemy as sa
from alembic import op

revision = "002"
down_revision = "001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("tasks", sa.Column("assignee_name", sa.String(255), nullable=True))
    op.add_column("tasks", sa.Column("assignee_designation", sa.String(255), nullable=True))


def downgrade() -> None:
    op.drop_column("tasks", "assignee_designation")
    op.drop_column("tasks", "assignee_name")
