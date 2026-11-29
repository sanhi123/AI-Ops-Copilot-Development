from datetime import date
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.services.kpi_service import commercial_kpis
router = APIRouter()
@router.get("/kpi/commercial")
def get_commercial_kpis(batch_id: str | None = None, start: date | None = Query(None), end: date | None = Query(None), db: Session = Depends(get_db)):
    return commercial_kpis(db, batch_id, start, end)
