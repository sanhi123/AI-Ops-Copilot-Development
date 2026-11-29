from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.api import ingest, kpi, health, reports, rag, dq, analytics
from app.core.config import settings
from app.services.scheduler_service import create_scheduler

@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler = None
    if settings.REPORT_SCHEDULER_ENABLED:
        scheduler = create_scheduler()
        scheduler.start()
        app.state.scheduler = scheduler
    try:
        yield
    finally:
        if scheduler:
            scheduler.shutdown(wait=False)

app = FastAPI(title="AI Ops Copilot Backend", lifespan=lifespan)

app.include_router(ingest.router, prefix="/api", tags=["ingest"])
app.include_router(kpi.router, prefix="/api", tags=["kpi"])
app.include_router(health.router, prefix="/api", tags=["health"])
app.include_router(reports.router, prefix="/api", tags=["reports"])
app.include_router(rag.router, prefix="/api", tags=["rag"])
app.include_router(dq.router, prefix="/api", tags=["dq"])
app.include_router(analytics.router, prefix="/api", tags=["analytics"])

# Root endpoint for quick sanity check
@app.get("/")
async def root():
    return {"message": "AI Ops Copilot backend is running"}
