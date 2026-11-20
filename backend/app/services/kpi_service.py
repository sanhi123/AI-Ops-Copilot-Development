import pandas as pd
from sqlalchemy.orm import Session
from app.db.base import SessionLocal
from app.db import models

def get_kpi_sales_by_product(batch_id: str) -> pd.DataFrame:
    """Return total revenue per product for the given batch."""
    session = SessionLocal()
    try:
        query = (
            session.query(models.Product.product_code, models.Product.product_name, models.Sale.revenue)
            .join(models.Sale, models.Product.id == models.Sale.product_id)
            .filter(models.Sale.batch_id == batch_id)
        )
        df = pd.read_sql(query.statement, session.bind)
        result = df.groupby(["product_code", "product_name"]).agg({"revenue": "sum"}).reset_index()
        return result
    finally:
        session.close()
