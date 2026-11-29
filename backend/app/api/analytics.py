from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.core.config import settings
from app.db.session import get_db
from app.services.sql_service import execute_select, validate_select
router = APIRouter()
class AnalyticsQuestion(BaseModel): question: str = Field(min_length=3)
@router.post("/analytics/query")
def analytics_query(payload: AnalyticsQuestion, db: Session = Depends(get_db)):
    if not settings.GEMINI_API_KEY: raise HTTPException(503, "GEMINI_API_KEY is not configured")
    try:
        import google.generativeai as genai
        genai.configure(api_key=settings.GEMINI_API_KEY)
        schema = "sales(sale_id, product_id, region_id, sale_date, units_sold, price_per_unit, revenue, batch_id); products(id, product_code, product_name, category); regions(id, region_code, region_name)."
        prompt = f"Return only one PostgreSQL SELECT for this question. Use only: {schema} Question: {payload.question}"
        generated = genai.GenerativeModel(settings.GEMINI_MODEL).generate_content(prompt).text
        if not generated:
            raise RuntimeError("Gemini returned no SQL")
        sql = generated.strip().removeprefix("```sql").removesuffix("```").strip()
        sql = validate_select(sql); rows = execute_select(db, sql)
        return {"sql": sql, "results": rows, "explanation": f"Returned {len(rows)} evidence row(s) from the commercial database."}
    except ValueError as exc: raise HTTPException(422, str(exc))
    except Exception as exc: raise HTTPException(502, f"Gemini analytics request failed: {exc}")
