import pandas as pd
import pandera as pa
from sqlalchemy.orm import Session
from app.db.base import SessionLocal
from app.db import models
from datetime import datetime

# Define Pandera schemas for each table
product_schema = pa.DataFrameSchema(
    {
        "product_code": pa.Column(str, nullable=False, unique=True),
        "product_name": pa.Column(str, nullable=False),
        "category": pa.Column(str, nullable=True),
    }
)

region_schema = pa.DataFrameSchema(
    {
        "region_code": pa.Column(str, nullable=False, unique=True),
        "region_name": pa.Column(str, nullable=False),
    }
)

sale_schema = pa.DataFrameSchema(
    {
        "sale_id": pa.Column(str, nullable=False, unique=True),
        "product_id": pa.Column(int, nullable=False),
        "region_id": pa.Column(int, nullable=False),
        "sale_date": pa.Column(pa.DateTime, nullable=False),
        "units_sold": pa.Column(int, nullable=False, checks=pa.Check.gt(0)),
        "price_per_unit": pa.Column(float, nullable=False, checks=pa.Check.gt(0)),
        "revenue": pa.Column(float, nullable=False, checks=pa.Check(lambda df: (df["revenue"] == df["units_sold"] * df["price_per_unit"]).all())),
        "batch_id": pa.Column(str, nullable=False),
        "created_at": pa.Column(pa.DateTime, nullable=False),
    }
)

# Helper to record a DQ result
def _record_dq_result(session: Session, batch_id: str, check_name: str, severity: str, passed: bool, details: dict | None = None):
    dq = models.DQResult(
        batch_id=batch_id,
        check_name=check_name,
        severity=severity,
        passed=passed,
        details=details,
        created_at=datetime.utcnow(),
    )
    session.add(dq)
    session.flush()

def run_quality_checks(batch_id: str) -> bool:
    """Run all data‑quality checks for a given ingestion batch.

    Returns ``True`` if no *critical* failures were found, otherwise ``False``.
    """
    session = SessionLocal()
    all_passed = True
    try:
        # 1. Load data from DB for this batch
        sales_df = pd.read_sql(session.query(models.Sale).filter(models.Sale.batch_id == batch_id).statement, session.bind)
        # Validate schema
        try:
            sale_schema.validate(sales_df)
            _record_dq_result(session, batch_id, "sales_schema", "warning", True)
        except pa.errors.SchemaError as e:
            _record_dq_result(session, batch_id, "sales_schema", "critical", False, {"error": str(e)})
            all_passed = False

        # 2. Duplicate sale_id check (already enforced by DB, but we double‑check)
        dup_count = sales_df["sale_id"].duplicated().sum()
        if dup_count > 0:
            _record_dq_result(session, batch_id, "duplicate_sale_id", "critical", False, {"duplicates": dup_count})
            all_passed = False
        else:
            _record_dq_result(session, batch_id, "duplicate_sale_id", "warning", True)

        # 3. Freshness check – ensure a batch record exists and is recent (within 2 days)
        pipeline = session.query(models.PipelineRun).filter(models.PipelineRun.batch_id == batch_id).first()
        if not pipeline:
            _record_dq_result(session, batch_id, "pipeline_exists", "critical", False, {"msg": "No pipeline run found"})
            all_passed = False
        else:
            age_days = (datetime.utcnow() - pipeline.started_at).days
            if age_days > 2:
                _record_dq_result(session, batch_id, "batch_freshness", "warning", False, {"age_days": age_days})
                # not critical – just a warning
            else:
                _record_dq_result(session, batch_id, "batch_freshness", "warning", True)

        # Additional checks could be added here (e.g., outlier detection)

        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
    return all_passed
