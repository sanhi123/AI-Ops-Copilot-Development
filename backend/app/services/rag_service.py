"""RAG persistence and Gemini answering, using MiniLM embeddings only."""
from io import BytesIO
from pathlib import Path
from typing import Iterable
from sentence_transformers import SentenceTransformer
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.config import settings
from app.db import models

_model = None
def _embed(text: str) -> list[float]:
    global _model
    if _model is None: _model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    vector = _model.encode(text).tolist()
    if len(vector) != 384: raise RuntimeError("Unexpected embedding dimension")
    return vector
def _chunks(text: str, size: int = 900, overlap: int = 180) -> Iterable[str]:
    start = 0
    while start < len(text):
        value = text[start:start + size].strip()
        if value: yield value
        start += size - overlap
def extract_text(filename: str, content: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".txt": return content.decode("utf-8", errors="replace")
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise RuntimeError("PDF support is unavailable; install backend requirements") from exc
        return "\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(content)).pages)
    raise ValueError("Only PDF and TXT files are supported")
def ingest_documents(db: Session, files: list[tuple[str, bytes]]) -> list[dict]:
    created = []
    try:
        for filename, content in files:
            text = extract_text(filename, content)
            chunks = list(_chunks(text))
            if not chunks: raise ValueError(f"{filename} contains no extractable text")
            doc = models.Document(title=filename, source_uri=filename); db.add(doc); db.flush()
            for index, chunk in enumerate(chunks): db.add(models.DocChunk(document_id=doc.id, chunk_index=index, chunk_text=chunk, embedding=_embed(chunk), source_location=f"chunk {index + 1}"))
            created.append({"id": doc.id, "title": filename, "chunks": len(chunks)})
        db.commit(); return created
    except Exception: db.rollback(); raise
def retrieve(db: Session, question: str, top_k: int = 5) -> list[dict]:
    vector = _embed(question)
    distance = models.DocChunk.embedding.cosine_distance(vector).label("distance")
    rows = db.execute(select(models.Document, models.DocChunk, distance).join(models.DocChunk, models.Document.id == models.DocChunk.document_id).order_by(distance).limit(top_k)).all()
    return [{"document_id": doc.id, "title": doc.title, "chunk_index": chunk.chunk_index, "text": chunk.chunk_text, "similarity": round(1 - float(distance), 4)} for doc, chunk, distance in rows]
def answer_question(db: Session, question: str, top_k: int = 5) -> dict:
    evidence = retrieve(db, question, top_k)
    if not evidence: return {"answer": "I could not find uploaded documents relevant to that question.", "citations": [], "evidence": []}
    if not settings.GEMINI_API_KEY: raise RuntimeError("GEMINI_API_KEY is not configured; document retrieval is available, but answer generation is disabled")
    import google.generativeai as genai
    genai.configure(api_key=settings.GEMINI_API_KEY)
    context = "\n\n".join(f"[{i + 1}] {item['title']} — {item['text']}" for i, item in enumerate(evidence))
    prompt = f"Answer only from the evidence below. If it does not support an answer, say so. Cite sources as [1], [2].\n\nQuestion: {question}\n\nEvidence:\n{context}"
    try:
        response = genai.GenerativeModel(settings.GEMINI_MODEL).generate_content(prompt)
        answer = (response.text or "").strip()
        if not answer:
            raise RuntimeError("Gemini returned an empty answer")
    except Exception as exc:
        raise RuntimeError(f"Gemini answer generation failed: {exc}") from exc
    return {"answer": answer, "citations": [{"index": i + 1, "title": x["title"], "chunk_index": x["chunk_index"]} for i, x in enumerate(evidence)], "evidence": evidence}
