from uuid import uuid4
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.services.ingest import ingest_csv_batch
from app.db import models
router = APIRouter()
@router.post("/ingest/upload")
async def upload_csvs(products: UploadFile = File(...), regions: UploadFile = File(...), sales: UploadFile = File(...), db: Session = Depends(get_db)):
    for name, file in {"products": products, "regions": regions, "sales": sales}.items():
        if not (file.filename or "").lower().endswith(".csv"): raise HTTPException(400, f"{name} must be a CSV file")
    try: return ingest_csv_batch(db, str(uuid4()), await products.read(), await regions.read(), await sales.read())
    except ValueError as exc: raise HTTPException(422, str(exc))
    except Exception as exc: raise HTTPException(500, f"Ingestion failed: {exc}")

@router.get("/ingest/batches")
def list_batches(db: Session = Depends(get_db)):
    return [{"batch_id": run.batch_id, "started_at": run.started_at, "finished_at": run.finished_at, "trigger_type": run.trigger_type, "failure_reason": run.failure_reason} for run in db.query(models.PipelineRun).order_by(models.PipelineRun.started_at.desc()).limit(100).all()]
