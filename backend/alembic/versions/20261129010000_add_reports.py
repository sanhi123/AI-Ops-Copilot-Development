"""add persisted commercial reports

Revision ID: 20261129010000
Revises: 20231121093100
"""
from alembic import op
import sqlalchemy as sa

revision = "20261129010000"
down_revision = "20231121093100"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        "reports",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("batch_id", sa.String, sa.ForeignKey("pipeline_runs.batch_id"), nullable=True),
        sa.Column("report_type", sa.String, nullable=False, server_default="commercial"),
        sa.Column("html_content", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.Column("status", sa.String, nullable=False, server_default="completed"),
    )
    op.create_index("ix_reports_created_at", "reports", ["created_at"])

def downgrade():
    op.drop_index("ix_reports_created_at", table_name="reports")
    op.drop_table("reports")
