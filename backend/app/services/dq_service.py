from datetime import datetime
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.db import models

def run_quality_checks(db: Session, batch_id: str) -> dict:
    run = db.get(models.PipelineRun, batch_id)
    if not run: raise ValueError("Unknown batch")
    db.query(models.DQResult).filter_by(batch_id=batch_id).delete(synchronize_session=False)
    sales = db.query(models.Sale).filter_by(batch_id=batch_id); count = sales.count(); checks = []
    def add(name, severity, passed, details):
        checks.append({"check_name": name, "severity": severity, "passed": passed, "details": details})
        db.add(models.DQResult(batch_id=batch_id, check_name=name, severity=severity, passed=passed, details=details))
    add("records_present", "critical", count > 0, {"records": count})
    invalid = sales.filter((models.Sale.units_sold <= 0) | (models.Sale.price_per_unit <= 0) | (func.abs(models.Sale.revenue - models.Sale.units_sold * models.Sale.price_per_unit) > 0.01)).count()
    add("commercial_values", "critical", invalid == 0, {"invalid_records": invalid})
    duplicate_groups = db.query(models.Sale.sale_id).filter_by(batch_id=batch_id).group_by(models.Sale.sale_id).having(func.count(models.Sale.id) > 1).count()
    add("duplicate_sale_ids", "critical", duplicate_groups == 0, {"duplicate_groups": duplicate_groups})
    invalid_refs = sales.outerjoin(models.Product, models.Sale.product_id == models.Product.id).outerjoin(models.Region, models.Sale.region_id == models.Region.id).filter((models.Product.id == None) | (models.Region.id == None)).count() # noqa: E711
    add("foreign_key_references", "critical", invalid_refs == 0, {"invalid_records": invalid_refs})
    age_hours = (datetime.utcnow() - run.started_at).total_seconds() / 3600
    add("data_freshness", "warning", age_hours <= 48, {"age_hours": round(age_hours, 1)})
    return {"batch_id": batch_id, "score": round(100 * sum(c["passed"] for c in checks) / len(checks), 1), "critical_failures": sum(not c["passed"] and c["severity"] == "critical" for c in checks), "checks": checks}

def quality_summary(db: Session, batch_id: str) -> dict:
    results = db.query(models.DQResult).filter_by(batch_id=batch_id).order_by(models.DQResult.created_at.desc()).all()
    if not results: return run_quality_checks(db, batch_id)
    checks = [{"check_name": r.check_name, "severity": r.severity, "passed": r.passed, "details": r.details or {}} for r in results]
    return {"batch_id": batch_id, "score": round(100 * sum(c["passed"] for c in checks) / len(checks), 1), "critical_failures": sum(not c["passed"] and c["severity"] == "critical" for c in checks), "checks": checks}
