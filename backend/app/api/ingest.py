from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..core.config import settings
from ..db.base import SessionLocal
from ..services.ingest import ingest_batch

router = APIRouter()

class IngestRequest(BaseModel):
    data_dir: str  # Path to directory containing CSV files

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("/ingest/{batch_id}", tags=["ingest"])
def ingest_endpoint(batch_id: str, payload: IngestRequest, db: Session = Depends(get_db)):
    """Trigger CSV ingestion for a given batch.
    The service expects CSV files (products.csv, regions.csv, sales.csv) in the given data_dir.
    """
    try:
        ingest_batch(db=db, batch_id=batch_id, data_dir=payload.data_dir)
        return {"status": "success", "batch_id": batch_id}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
