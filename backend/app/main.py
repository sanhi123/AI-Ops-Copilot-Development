from fastapi import FastAPI
from app.api import ingest, kpi, health, reports, rag, dq

app = FastAPI(title="AI Ops Copilot Backend")

app.include_router(ingest.router, prefix="/api", tags=["ingest"])
app.include_router(kpi.router, prefix="/api", tags=["kpi"])
app.include_router(health.router, prefix="/api", tags=["health"])
app.include_router(reports.router, prefix="/api", tags=["reports"])
app.include_router(rag.router, prefix="/api", tags=["rag"])
app.include_router(dq.router, prefix="/api", tags=["dq"])

# Root endpoint for quick sanity check
@app.get("/")
async def root():
    return {"message": "AI Ops Copilot backend is running"}
