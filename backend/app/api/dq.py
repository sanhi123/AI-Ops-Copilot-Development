from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.services.dq_service import quality_summary, run_quality_checks
router = APIRouter()
@router.get("/dq/{batch_id}")
def get_quality(batch_id: str, db: Session = Depends(get_db)):
    try: return quality_summary(db, batch_id)
    except ValueError as exc: raise HTTPException(404, str(exc))
@router.post("/dq/{batch_id}/run")
def run_quality(batch_id: str, db: Session = Depends(get_db)):
    try:
        result = run_quality_checks(db, batch_id); db.commit(); return result
    except ValueError as exc: raise HTTPException(404, str(exc))
