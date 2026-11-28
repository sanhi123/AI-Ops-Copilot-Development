from fastapi import APIRouter, HTTPException, Query
from ..services.kpi_service import get_kpi_sales_by_product

router = APIRouter()

@router.get("/kpi/sales_by_product", summary="Get sales KPI per product")
async def sales_by_product(batch_id: str = Query(..., description="Batch UUID")):
    try:
        result = await get_kpi_sales_by_product(batch_id)
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
