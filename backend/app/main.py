from fastapi import FastAPI
from app.api import chat, kpis, health, reports, data_health

app = FastAPI(title="AI Ops Copilot Backend")

app.include_router(chat.router, prefix="/chat", tags=["chat"])
app.include_router(kpis.router, prefix="/dashboard/kpis", tags=["kpis"])
app.include_router(health.router, prefix="/health", tags=["health"])
app.include_router(reports.router, prefix="/reports", tags=["reports"])
app.include_router(data_health.router, prefix="/data-health", tags=["data-health"])

# Root endpoint for quick sanity check
@app.get("/")
async def root():
    return {"message": "AI Ops Copilot backend is running"}
