from datetime import date
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.db import models

def commercial_kpis(db: Session, batch_id: str | None = None, start: date | None = None, end: date | None = None) -> dict:
    query = db.query(models.Sale)
    if batch_id: query = query.filter(models.Sale.batch_id == batch_id)
    if start: query = query.filter(models.Sale.sale_date >= start)
    if end: query = query.filter(models.Sale.sale_date <= end)
    revenue, units, transactions = query.with_entities(func.coalesce(func.sum(models.Sale.revenue), 0), func.coalesce(func.sum(models.Sale.units_sold), 0), func.count(models.Sale.id)).one()
    product = query.join(models.Product).with_entities(models.Product.product_code.label("name"), models.Product.product_name.label("label"), func.sum(models.Sale.revenue).label("revenue"), func.sum(models.Sale.units_sold).label("units")).group_by(models.Product.product_code, models.Product.product_name).order_by(func.sum(models.Sale.revenue).desc()).all()
    region = query.join(models.Region).with_entities(models.Region.region_code.label("name"), models.Region.region_name.label("label"), func.sum(models.Sale.revenue).label("revenue"), func.sum(models.Sale.units_sold).label("units")).group_by(models.Region.region_code, models.Region.region_name).order_by(func.sum(models.Sale.revenue).desc()).all()
    trend = query.with_entities(func.date_trunc("month", models.Sale.sale_date).label("period"), func.sum(models.Sale.revenue).label("revenue"), func.sum(models.Sale.units_sold).label("units")).group_by("period").order_by("period").all()
    rows = lambda values: [{"name": r.name, "label": r.label, "revenue": float(r.revenue), "units": int(r.units)} for r in values]
    return {"totals": {"revenue": float(revenue), "units_sold": int(units), "transactions": int(transactions), "average_selling_price": float(revenue) / int(units) if units else 0}, "by_product": rows(product), "by_region": rows(region), "trend": [{"period": r.period.date().isoformat(), "revenue": float(r.revenue), "units": int(r.units)} for r in trend]}
