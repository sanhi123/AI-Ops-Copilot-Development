from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.db import models
from app.db.session import get_db
from app.services.rag_service import answer_question, ingest_documents
router = APIRouter()
@router.post("/documents/upload")
async def upload_documents(files: list[UploadFile] = File(...), db: Session = Depends(get_db)):
    try: return {"documents": ingest_documents(db, [(f.filename or "untitled", await f.read()) for f in files])}
    except ValueError as exc: raise HTTPException(422, str(exc))
    except Exception as exc: raise HTTPException(500, str(exc))
@router.get("/documents")
def list_documents(db: Session = Depends(get_db)):
    return [{"id": d.id, "title": d.title, "uploaded_at": d.uploaded_at} for d in db.query(models.Document).order_by(models.Document.uploaded_at.desc()).all()]
class DocumentQuestion(BaseModel): question: str = Field(min_length=3); top_k: int = Field(5, ge=1, le=10)
@router.post("/documents/query")
def ask_documents(payload: DocumentQuestion, db: Session = Depends(get_db)):
    try: return answer_question(db, payload.question, payload.top_k)
    except RuntimeError as exc: raise HTTPException(503, str(exc))
