from fastapi import FastAPI
from .ingest import router as ingest_router
from .kpi import router as kpi_router
from .dq import router as dq_router
from .rag import router as rag_router

def include_routers(app: FastAPI):
    app.include_router(ingest_router, prefix="/api")
    app.include_router(kpi_router, prefix="/api")
    app.include_router(dq_router, prefix="/api")
    app.include_router(rag_router, prefix="/api")
