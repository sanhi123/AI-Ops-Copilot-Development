from fastapi import APIRouter, HTTPException, Query
from ..services.dq_service import run_quality_checks

router = APIRouter()

@router.get("/dq/run", summary="Run data quality checks for a batch")
async def dq_run(batch_id: str = Query(..., description="Batch UUID")):
    try:
        result = await run_quality_checks(batch_id)
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
