import csv
import os
from pathlib import Path
from typing import List

import pandas as pd
import pandera as pa
from sqlalchemy.orm import Session

from app.db.base import SessionLocal
from app.db import models
from app.core.config import settings

# Pandera schema for products
product_schema = pa.DataFrameSchema(
    {
        "product_code": pa.Column(str, nullable=False, unique=True),
        "product_name": pa.Column(str, nullable=False),
        "category": pa.Column(str, nullable=True),
    }
)

# Pandera schema for regions
region_schema = pa.DataFrameSchema(
    {
        "region_code": pa.Column(str, nullable=False, unique=True),
        "region_name": pa.Column(str, nullable=False),
    }
)

# Pandera schema for sales – revenue must equal units*price
sales_schema = pa.DataFrameSchema(
    {
        "sale_id": pa.Column(str, nullable=False, unique=True),
        "product_code": pa.Column(str, nullable=False),
        "region_code": pa.Column(str, nullable=False),
        "sale_date": pa.Column(pa.DateTime, nullable=False),
        "units_sold": pa.Column(int, nullable=False, checks=pa.Check.gt(0)),
        "price_per_unit": pa.Column(float, nullable=False, checks=pa.Check.gt(0)),
        "revenue": pa.Column(float, nullable=False, checks=pa.Check(lambda df: (df["revenue"] == df["units_sold"] * df["price_per_unit"]).all())),
    }
)

def _load_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path)

def _upsert(session: Session, model, obj_dict: dict):
    """Insert or update a row based on primary/unique keys."""
    instance = session.query(model).filter_by(**{k: v for k, v in obj_dict.items() if k in getattr(model, "__table__").c and model.__table__.c[k].primary_key or model.__table__.c[k].unique}).first()
    if instance:
        for key, value in obj_dict.items():
            setattr(instance, key, value)
    else:
        instance = model(**obj_dict)
        session.add(instance)
    return instance

def ingest_batch(batch_id: str, data_dir: str) -> None:
    """Ingest CSV files for a given batch.

    Expected files in ``data_dir``:
        - products.csv
        - regions.csv
        - sales.csv
    ``batch_id`` is recorded in ``pipeline_runs`` and referenced by ``sales`` and ``dq_results``.
    """
    session = SessionLocal()
    try:
        # Record pipeline run metadata
        pipeline = models.PipelineRun(
            batch_id=batch_id,
            trigger_type="manual",
            started_at=pd.Timestamp.utcnow(),
        )
        session.add(pipeline)
        session.flush()  # obtain PK if needed

        # Load and validate products
        products_df = _load_csv(Path(data_dir) / "products.csv")
        product_schema.validate(products_df)
        for _, row in products_df.iterrows():
            _upsert(session, models.Product, {
                "product_code": row["product_code"],
                "product_name": row["product_name"],
                "category": row.get("category"),
            })

        # Load and validate regions
        regions_df = _load_csv(Path(data_dir) / "regions.csv")
        region_schema.validate(regions_df)
        for _, row in regions_df.iterrows():
            _upsert(session, models.Region, {
                "region_code": row["region_code"],
                "region_name": row["region_name"],
            })

        # Load and validate sales
        sales_df = _load_csv(Path(data_dir) / "sales.csv")
        sales_schema.validate(sales_df)
        # Resolve FK lookups for product_id and region_id
        product_lookup = {p.product_code: p.id for p in session.query(models.Product).all()}
        region_lookup = {r.region_code: r.id for r in session.query(models.Region).all()}
        for _, row in sales_df.iterrows():
            product_id = product_lookup.get(row["product_code"])  # type: ignore
            region_id = region_lookup.get(row["region_code"])  # type: ignore
            if product_id is None or region_id is None:
                raise ValueError("Product or region code not found for sale record")
            _upsert(session, models.Sale, {
                "sale_id": row["sale_id"],
                "product_id": product_id,
                "region_id": region_id,
                "sale_date": row["sale_date"],
                "units_sold": int(row["units_sold"]),
                "price_per_unit": float(row["price_per_unit"]),
                "revenue": float(row["revenue"]),
                "batch_id": batch_id,
            })

        session.commit()
    except Exception as e:
        session.rollback()
        raise
    finally:
        session.close()
