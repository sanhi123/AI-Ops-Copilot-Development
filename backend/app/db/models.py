from datetime import datetime
from typing import List, Optional

from sqlalchemy import Column, Integer, String, Date, DateTime, Float, Text, ForeignKey, Boolean, UniqueConstraint, Index
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from pgvector.sqlalchemy import Vector

# pgvector type
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.ext.mutable import MutableList

# Import Base from our db.base module
from app.db.base import Base

# Helper function for HNSW index (will be added via Alembic migration)

class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, autoincrement=True)
    product_code = Column(String, unique=True, nullable=False)
    product_name = Column(String, nullable=False)
    category = Column(String, nullable=True)
    # Additional fields can be added later

    def __repr__(self) -> str:
        return f"<Product {self.product_code}>"

class Region(Base):
    __tablename__ = "regions"
    id = Column(Integer, primary_key=True, autoincrement=True)
    region_code = Column(String, unique=True, nullable=False)
    region_name = Column(String, nullable=False)

    def __repr__(self) -> str:
        return f"<Region {self.region_code}>"

class PipelineRun(Base):
    __tablename__ = "pipeline_runs"
    batch_id = Column(String, primary_key=True)  # e.g., UUID string
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    finished_at = Column(DateTime, nullable=True)
    trigger_type = Column(String, nullable=False)  # e.g., "scheduled", "manual"
    failure_reason = Column(Text, nullable=True)

    __table_args__ = (
        Index("ix_pipeline_runs_started_at", "started_at"),
    )

    def __repr__(self) -> str:
        return f"<PipelineRun {self.batch_id}>"

class Sale(Base):
    __tablename__ = "sales"
    id = Column(Integer, primary_key=True, autoincrement=True)
    sale_id = Column(String, nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    region_id = Column(Integer, ForeignKey("regions.id"), nullable=False)
    sale_date = Column(Date, nullable=False)
    units_sold = Column(Integer, nullable=False)
    price_per_unit = Column(Float, nullable=False)
    revenue = Column(Float, nullable=False)
    batch_id = Column(String, ForeignKey("pipeline_runs.batch_id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("sale_id", name="uq_sales_sale_id"),
        Index("ix_sales_product_region_date", "product_id", "region_id", "sale_date"),
    )

    def __repr__(self) -> str:
        return f"<Sale {self.sale_id}>"

class DQResult(Base):
    __tablename__ = "dq_results"
    id = Column(Integer, primary_key=True, autoincrement=True)
    batch_id = Column(String, ForeignKey("pipeline_runs.batch_id"), nullable=False)
    check_name = Column(String, nullable=False)
    severity = Column(String, nullable=False)  # "critical" or "warning"
    passed = Column(Boolean, nullable=False)
    details = Column(JSONB, nullable=True)  # optional JSON details
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_dq_results_batch_severity", "batch_id", "severity"),
    )

    def __repr__(self) -> str:
        return f"<DQResult {self.check_name} ({self.severity})>"

class Document(Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String, nullable=False)
    source_uri = Column(String, nullable=True)
    uploaded_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        return f"<Document {self.title}>"

class DocChunk(Base):
    __tablename__ = "doc_chunks"
    id = Column(Integer, primary_key=True, autoincrement=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    chunk_text = Column(Text, nullable=False)
    # Embedding vector (pgvector)
    embedding = Column(Vector(384), nullable=False)
    # Full‑text search vector
    search_vector = Column(TSVECTOR)
    source_location = Column(String, nullable=True)  # e.g., page number or section

    __table_args__ = (
        # GIN index for full‑text search (added via migration)
        Index("ix_doc_chunks_search_vector", "search_vector", postgresql_using="gin"),
        # HNSW index for ANN (added via migration)
    )

    def __repr__(self) -> str:
        return f"<DocChunk doc={self.document_id} idx={self.chunk_index}>"


class Report(Base):
    __tablename__ = "reports"
    id = Column(Integer, primary_key=True, autoincrement=True)
    batch_id = Column(String, ForeignKey("pipeline_runs.batch_id"), nullable=True)
    report_type = Column(String, nullable=False, default="commercial")
    html_content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    status = Column(String, nullable=False, default="completed")

    __table_args__ = (Index("ix_reports_created_at", "created_at"),)
