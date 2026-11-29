"""Guardrails for Gemini-produced commercial analytics SQL."""
from sqlalchemy import text
from sqlalchemy.orm import Session

ALLOWED_TABLES = {"sales", "products", "regions", "pipeline_runs"}
def validate_select(sql: str) -> str:
    try:
        import sqlglot
        from sqlglot import exp
        expressions = sqlglot.parse(sql, read="postgres")
    except Exception as exc: raise ValueError(f"Invalid SQL: {exc}") from exc
    if len(expressions) != 1 or not isinstance(expressions[0], (exp.Select, exp.Union, exp.Subquery)):
        raise ValueError("Only one read-only SELECT statement is allowed")
    statement = expressions[0]
    tables = {table.name.lower() for table in statement.find_all(exp.Table)}
    if not tables.issubset(ALLOWED_TABLES): raise ValueError("Query references a table outside the commercial analytics allowlist")
    return statement.limit(500).sql(dialect="postgres")
def execute_select(db: Session, sql: str) -> list[dict]:
    validated = validate_select(sql)
    return [dict(row._mapping) for row in db.execute(text(validated)).fetchall()]
