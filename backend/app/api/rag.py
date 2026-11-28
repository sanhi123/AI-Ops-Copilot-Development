from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Query
from typing import List
from sqlalchemy.orm import Session
from ..db.session import get_db
from ..services.rag_service import ingest_documents, query_documents
from pydantic import BaseModel

router = APIRouter()

class QueryResponse(BaseModel):
    document_id: int
    chunk_index: int
    chunk_text: str
    similarity: float

@router.post("/rag/ingest", summary="Ingest one or more documents for RAG")
def rag_ingest(files: List[UploadFile] = File(...), db: Session = Depends(get_db)):
    """Ingest multiple uploaded files.
    ``ingest_documents`` is synchronous, so we call it directly.
    """
    try:
        ingest_documents(db, files)
        return {"detail": "Documents ingested successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/rag/query", response_model=List[QueryResponse], summary="Query RAG index")
def rag_query(
    q: str = Query(..., description="Search query"),
    top_k: int = Query(5, ge=1, le=20, description="Number of results"),
    db: Session = Depends(get_db)
):
    """Query the RAG index and return chunks with similarity scores."""
    try:
        results = query_documents(db, q, top_k=top_k)
        return [
            QueryResponse(
                document_id=doc.id,
                chunk_index=chunk.chunk_index,
                chunk_text=chunk.chunk_text,
                similarity=similarity,
            )
            for doc, chunk, similarity in results
        ]
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
