# backend/app/services/rag_service.py
"""RAG (Retrieval‑Augmented Generation) service implementation.

This module provides two primary functions:
- ``ingest_documents``: reads a file (CSV, txt, pdf, etc.), splits the content into
  overlapping chunks, generates a MiniLM embedding for each chunk, and stores the
  chunk together with the embedding in the ``doc_chunks`` table.
- ``query_documents``: given a natural‑language query, computes its embedding,
  performs a similarity search against stored chunk embeddings using the pgvector
  ``cosine_distance`` operator, and returns the top‑k most similar chunks along
  with an actual similarity score (1‑cosine_distance).

The implementation deliberately avoids ``subprocess`` calls – all heavy‑lifting
is performed in‑process using the ``sentence_transformers`` model.  The database
schema is defined in ``backend/app/db/models.py`` where ``DocChunk.embedding`` is a
``ARRAY(Float)`` column that will be converted to the ``VECTOR`` type via an Alembic
migration.
"""

from typing import List, Tuple

from sentence_transformers import SentenceTransformer
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.db import models
from app.db.base import SessionLocal

# Load the embedding model once – re‑use for all calls.
_model = SentenceTransformer("all-MiniLM-L6-v2")


def _get_embedding(text: str) -> List[float]:
    """Return a list of floats representing the embedding for *text*.

    The ``SentenceTransformer`` model returns a NumPy array; we ``tolist()`` it to
    store it in the ``ARRAY(Float)`` column.
    """
    return _model.encode(text).tolist()


def ingest_documents(file_obj, source_uri: str | None = None) -> None:
    """Ingest a document file into the database.

    Parameters
    ----------
    file_obj: ``UploadFile`` or any file‑like object with a ``read`` method.
    source_uri: optional identifier for the source (e.g., original filename).
    """
    # Read the entire file as text. For simplicity we assume UTF‑8 plain text.
    content = file_obj.read().decode("utf-8")
    # Very simple chunking: 500‑character windows with 200‑character overlap.
    chunk_size = 500
    overlap = 200
    chunks = []
    i = 0
    while i < len(content):
        chunk_text = content[i : i + chunk_size]
        chunks.append(chunk_text)
        i += chunk_size - overlap

    db: Session = SessionLocal()
    try:
        # Create a Document record if it does not already exist.
        doc = models.Document(title=source_uri or getattr(file_obj, "filename", "unknown"), source_uri=source_uri)
        db.add(doc)
        db.flush()  # obtain doc.id

        for idx, chunk_text in enumerate(chunks):
            embedding = _get_embedding(chunk_text)
            db_chunk = models.DocChunk(
                document_id=doc.id,
                chunk_index=idx,
                chunk_text=chunk_text,
                embedding=embedding,
                source_location=None,
            )
            db.add(db_chunk)
        db.commit()
    finally:
        db.close()


def query_documents(query: str, top_k: int = 5) -> List[Tuple[models.DocChunk, float]]:
    """Return the *top_k* most similar document chunks for *query*.

    The similarity score is computed as ``1 - cosine_distance`` (range 0‑1 where 1
    is identical).  The function returns a list of ``(DocChunk, score)`` tuples.
    """
    q_vec = _get_embedding(query)
    db: Session = SessionLocal()
    try:
        stmt = (
            select(models.DocChunk, func.cosine_distance(models.DocChunk.embedding, q_vec).label("distance"))
            .order_by(func.cosine_distance(models.DocChunk.embedding, q_vec))
            .limit(top_k)
        )
        results = db.execute(stmt).all()
        # Convert distance to similarity (1 - distance).
        return [(row[0], 1 - float(row[1])) for row in results]
    finally:
        db.close()
