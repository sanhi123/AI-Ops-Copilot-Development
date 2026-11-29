"""Transactional CSV ingestion for product, region and sales uploads."""
from datetime import datetime
from io import BytesIO
import pandas as pd
import pandera as pa
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db import models

product_schema = pa.DataFrameSchema({"product_code": pa.Column(str, nullable=False, unique=True), "product_name": pa.Column(str, nullable=False), "category": pa.Column(str, nullable=True, required=False)}, strict=False)
region_schema = pa.DataFrameSchema({"region_code": pa.Column(str, nullable=False, unique=True), "region_name": pa.Column(str, nullable=False)}, strict=False)
sales_schema = pa.DataFrameSchema({"sale_id": pa.Column(str, nullable=False, unique=True), "product_code": pa.Column(str, nullable=False), "region_code": pa.Column(str, nullable=False), "sale_date": pa.Column(pa.DateTime, nullable=False), "units_sold": pa.Column(int, nullable=False, checks=pa.Check.gt(0)), "price_per_unit": pa.Column(float, nullable=False, checks=pa.Check.gt(0)), "revenue": pa.Column(float, nullable=False)}, strict=False)

def _read_csv(content: bytes, label: str) -> pd.DataFrame:
    if not content: raise ValueError(f"{label}.csv is empty")
    try:
        frame = pd.read_csv(BytesIO(content))
        if label == "sales":
            if "sale_date" not in frame.columns:
                raise ValueError("sales.csv must include a sale_date column")
            parsed = pd.to_datetime(frame["sale_date"], errors="coerce")
            invalid = frame.loc[parsed.isna(), "sale_date"].head(10).tolist()
            if invalid:
                raise ValueError(f"sales.csv has invalid sale_date value(s): {invalid}. Use ISO dates such as 2026-01-31")
            frame["sale_date"] = parsed
        return frame
    except ValueError:
        raise
    except Exception as exc: raise ValueError(f"Unable to read {label}.csv: {exc}") from exc

def _validate(frame: pd.DataFrame, schema: pa.DataFrameSchema, label: str) -> None:
    try: schema.validate(frame, lazy=True)
    except pa.errors.SchemaErrors as exc: raise ValueError(f"{label}.csv validation failed: {exc.failure_cases.head(10).to_dict('records')}") from exc
    if label == "sales":
        expected = frame["units_sold"].astype(float) * frame["price_per_unit"].astype(float)
        if not expected.round(2).eq(frame["revenue"].astype(float).round(2)).all():
            raise ValueError("sales.csv validation failed: revenue must equal units_sold × price_per_unit")

def ingest_csv_batch(db: Session, batch_id: str, products: bytes, regions: bytes, sales: bytes) -> dict:
    """Validate all input before writing; failure leaves no partial batch."""
    if db.get(models.PipelineRun, batch_id): raise ValueError(f"Batch {batch_id} already exists; each upload requires a new batch id")
    products_df, regions_df, sales_df = _read_csv(products, "products"), _read_csv(regions, "regions"), _read_csv(sales, "sales")
    _validate(products_df, product_schema, "products"); _validate(regions_df, region_schema, "regions"); _validate(sales_df, sales_schema, "sales")
    existing = set(db.scalars(select(models.Sale.sale_id).where(models.Sale.sale_id.in_(sales_df.sale_id.astype(str).tolist()))))
    if existing: raise ValueError(f"Duplicate sale_id already exists: {', '.join(sorted(existing)[:10])}")
    try:
        db.add(models.PipelineRun(batch_id=batch_id, trigger_type="upload", started_at=datetime.utcnow()))
        for row in products_df.fillna("").to_dict("records"):
            item = db.query(models.Product).filter_by(product_code=str(row["product_code"])).one_or_none()
            if item: item.product_name, item.category = str(row["product_name"]), row.get("category") or None
            else: db.add(models.Product(product_code=str(row["product_code"]), product_name=str(row["product_name"]), category=row.get("category") or None))
        for row in regions_df.to_dict("records"):
            item = db.query(models.Region).filter_by(region_code=str(row["region_code"])).one_or_none()
            if item: item.region_name = str(row["region_name"])
            else: db.add(models.Region(region_code=str(row["region_code"]), region_name=str(row["region_name"])))
        db.flush()
        products_by_code = dict(db.query(models.Product.product_code, models.Product.id).all()); regions_by_code = dict(db.query(models.Region.region_code, models.Region.id).all())
        missing_products = set(sales_df.product_code.astype(str)) - set(products_by_code); missing_regions = set(sales_df.region_code.astype(str)) - set(regions_by_code)
        if missing_products or missing_regions: raise ValueError(f"Unknown references — products: {sorted(missing_products)}, regions: {sorted(missing_regions)}")
        for row in sales_df.to_dict("records"):
            db.add(models.Sale(sale_id=str(row["sale_id"]), product_id=products_by_code[str(row["product_code"])], region_id=regions_by_code[str(row["region_code"])], sale_date=pd.Timestamp(row["sale_date"]).date(), units_sold=int(row["units_sold"]), price_per_unit=float(row["price_per_unit"]), revenue=float(row["revenue"]), batch_id=batch_id))
        db.flush()
        from app.services.dq_service import run_quality_checks
        quality = run_quality_checks(db, batch_id)
        db.get(models.PipelineRun, batch_id).finished_at = datetime.utcnow(); db.commit()
        return {"batch_id": batch_id, "products": len(products_df), "regions": len(regions_df), "sales": len(sales_df), "quality": quality}
    except Exception:
        db.rollback(); raise
