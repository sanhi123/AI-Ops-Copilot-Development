import io
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from sqlalchemy.orm import Session
from app.db import models
from app.db.session import get_db
from app.services.report_service import create_report

router = APIRouter()

@router.post("/reports/generate")
def generate_report(batch_id: str | None = None, db: Session = Depends(get_db)):
    report = create_report(db, batch_id)
    return {"id": report.id, "created_at": report.created_at, "status": report.status}

@router.get("/reports/latest")
def latest_report(db: Session = Depends(get_db)):
    item = db.query(models.Report).order_by(models.Report.created_at.desc()).first()
    if not item: raise HTTPException(404, "No report has been generated")
    return {"id": item.id, "batch_id": item.batch_id, "created_at": item.created_at, "status": item.status}

@router.get("/reports")
def report_history(db: Session = Depends(get_db)):
    return [{"id": r.id, "batch_id": r.batch_id, "created_at": r.created_at, "status": r.status} for r in db.query(models.Report).order_by(models.Report.created_at.desc()).all()]

@router.get("/reports/{report_id}", response_class=HTMLResponse)
def report_preview(report_id: int, db: Session = Depends(get_db)):
    report = db.get(models.Report, report_id)
    if not report: raise HTTPException(404, "Report not found")
    return report.html_content

@router.get("/reports/{report_id}/pdf")
def report_pdf(report_id: int, db: Session = Depends(get_db)):
    report = db.get(models.Report, report_id)
    if not report: raise HTTPException(404, "Report not found")
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                page = browser.new_page()
                page.set_content(report.html_content, wait_until="load")
                pdf = page.pdf(format="A4")
            finally:
                browser.close()
        return StreamingResponse(io.BytesIO(pdf), media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename=report-{report_id}.pdf"})
    except Exception as exc:
        raise HTTPException(500, f"PDF generation failed: {exc}") from exc
