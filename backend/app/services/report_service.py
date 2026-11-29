"""Commercial report creation shared by HTTP endpoints and scheduled jobs."""
from datetime import datetime, timedelta, timezone
import logging
from sqlalchemy.orm import Session
from app.db import models
from app.services.kpi_service import commercial_kpis

logger = logging.getLogger(__name__)

def report_html(kpis: dict, batch_id: str | None) -> str:
    totals = kpis["totals"]
    products = "".join(f"<tr><td>{x['label']}</td><td>{x['revenue']:,.2f}</td><td>{x['units']:,}</td></tr>" for x in kpis["by_product"])
    regions = "".join(f"<tr><td>{x['label']}</td><td>{x['revenue']:,.2f}</td><td>{x['units']:,}</td></tr>" for x in kpis["by_region"])
    return f"""<!doctype html><html><head><style>body{{font-family:Arial;color:#172033;margin:40px}}h1{{color:#173b66}}.cards{{display:flex;gap:15px}}.card{{padding:16px;background:#eef4fb;border-radius:8px;min-width:150px}}table{{width:100%;border-collapse:collapse;margin-top:12px}}th,td{{text-align:left;padding:8px;border-bottom:1px solid #ddd}}</style></head><body><h1>Commercial Analytics Report</h1><p>Batch: {batch_id or 'All data'}</p><div class='cards'><div class='card'>Revenue<br><b>{totals['revenue']:,.2f}</b></div><div class='card'>Units<br><b>{totals['units_sold']:,}</b></div><div class='card'>Transactions<br><b>{totals['transactions']:,}</b></div><div class='card'>Avg. price<br><b>{totals['average_selling_price']:,.2f}</b></div></div><h2>Product performance</h2><table><tr><th>Product</th><th>Revenue</th><th>Units</th></tr>{products}</table><h2>Regional performance</h2><table><tr><th>Region</th><th>Revenue</th><th>Units</th></tr>{regions}</table></body></html>"""

def create_report(db: Session, batch_id: str | None = None, report_type: str = "commercial") -> models.Report:
    report = models.Report(batch_id=batch_id, report_type=report_type, html_content=report_html(commercial_kpis(db, batch_id), batch_id))
    db.add(report); db.commit(); db.refresh(report)
    return report

def create_weekly_report(db: Session) -> models.Report | None:
    now = datetime.now(timezone.utc)
    week_start = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0).replace(tzinfo=None)
    existing = db.query(models.Report).filter(models.Report.report_type == "weekly", models.Report.status == "completed", models.Report.created_at >= week_start).first()
    if existing:
        logger.info("Weekly report already exists for this week: %s", existing.id)
        return None
    return create_report(db, report_type="weekly")
