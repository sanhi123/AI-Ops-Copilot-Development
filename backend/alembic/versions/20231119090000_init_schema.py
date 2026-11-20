"""init schema migration

Revision ID: 20231119090000
Revises: 
Create Date: 2023-11-19 09:00:00.000000
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "20231119090000"
 down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # ### extensions ###
    op.execute("CREATE EXTENSION IF NOT EXISTS pgvector")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")

    # ### create tables ###
    op.create_table(
        "products",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("product_code", sa.String, nullable=False, unique=True),
        sa.Column("product_name", sa.String, nullable=False),
        sa.Column("category", sa.String, nullable=True),
    )

    op.create_table(
        "regions",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("region_code", sa.String, nullable=False, unique=True),
        sa.Column("region_name", sa.String, nullable=False),
    )

    op.create_table(
        "pipeline_runs",
        sa.Column("batch_id", sa.String, primary_key=True),
        sa.Column("started_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.Column("finished_at", sa.DateTime, nullable=True),
        sa.Column("trigger_type", sa.String, nullable=False),
        sa.Column("failure_reason", sa.Text, nullable=True),
    )
    op.create_index("ix_pipeline_runs_started_at", "pipeline_runs", ["started_at"], unique=False)

    op.create_table(
        "sales",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("sale_id", sa.String, nullable=False),
        sa.Column("product_id", sa.Integer, sa.ForeignKey("products.id"), nullable=False),
        sa.Column("region_id", sa.Integer, sa.ForeignKey("regions.id"), nullable=False),
        sa.Column("sale_date", sa.Date, nullable=False),
        sa.Column("units_sold", sa.Integer, nullable=False),
        sa.Column("price_per_unit", sa.Float, nullable=False),
        sa.Column("revenue", sa.Float, nullable=False),
        sa.Column("batch_id", sa.String, sa.ForeignKey("pipeline_runs.batch_id"), nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("sale_id", name="uq_sales_sale_id"),
    )
    op.create_index("ix_sales_product_region_date", "sales", ["product_id", "region_id", "sale_date"], unique=False)

    op.create_table(
        "dq_results",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("batch_id", sa.String, sa.ForeignKey("pipeline_runs.batch_id"), nullable=False),
        sa.Column("check_name", sa.String, nullable=False),
        sa.Column("severity", sa.String, nullable=False),
        sa.Column("passed", sa.Boolean, nullable=False),
        sa.Column("details", postgresql.JSONB, nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_dq_results_batch_severity", "dq_results", ["batch_id", "severity"], unique=False)

    op.create_table(
        "documents",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("title", sa.String, nullable=False),
        sa.Column("source_uri", sa.String, nullable=True),
        sa.Column("uploaded_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "doc_chunks",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("document_id", sa.Integer, sa.ForeignKey("documents.id"), nullable=False),
        sa.Column("chunk_index", sa.Integer, nullable=False),
        sa.Column("chunk_text", sa.Text, nullable=False),
        sa.Column("embedding", postgresql.ARRAY(sa.Float), nullable=False),
        sa.Column("search_vector", postgresql.TSVECTOR, nullable=True),
        sa.Column("source_location", sa.String, nullable=True),
    )
    # GIN index for full‑text search
    op.create_index(
        "ix_doc_chunks_search_vector",
        "doc_chunks",
        ["search_vector"],
        postgresql_using="gin",
    )
    # HNSW index for ANN on embedding (cosine distance is default)
    op.create_index(
        "ix_doc_chunks_embedding_hnsw",
        "doc_chunks",
        ["embedding"],
        postgresql_using="hnsw",
        postgresql_with="(m=16, ef_construction=200)",
    )


def downgrade():
    op.drop_table("doc_chunks")
    op.drop_table("documents")
    op.drop_table("dq_results")
    op.drop_table("sales")
    op.drop_table("pipeline_runs")
    op.drop_table("regions")
    op.drop_table("products")
    # extensions are not dropped automatically
