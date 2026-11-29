# AI Ops Copilot

Commercial analytics MVP for pharmaceutical sales operations. It ingests validated product, region, and sales CSVs; calculates commercial KPIs; stores data-quality checks; supports evidence-grounded PDF/TXT document Q&A; and creates HTML/PDF commercial reports.

## Run locally

1. Copy `.env.example` to `.env` and set `DATABASE_URL`. Set `GEMINI_API_KEY` to enable document answers and natural-language SQL analytics.
2. Start the stack with `docker compose up --build`.
3. Open `http://localhost:5173`; backend API documentation is at `http://localhost:8000/docs`.

The backend applies Alembic migrations at startup. Playwright Chromium is installed in the backend image for PDF export.

## CSV contract

Upload all three files together from **Data Management**:

- `products.csv`: `product_code`, `product_name`, optional `category`
- `regions.csv`: `region_code`, `region_name`
- `sales.csv`: `sale_id`, `product_code`, `region_code`, `sale_date`, `units_sold`, `price_per_unit`, `revenue`

`units_sold` and `price_per_unit` must be positive, `revenue` must equal their product, and sales IDs must be unique globally. Uploads are transactional: invalid data creates no partial batch.

## Key API endpoints

- `POST /api/ingest/upload` — multipart CSV batch upload
- `GET /api/kpi/commercial` — live commercial KPI data, optionally filtered by batch/date
- `GET /api/dq/{batch_id}` — persisted data-quality result
- `POST /api/documents/upload`, `POST /api/documents/query` — document intelligence
- `POST /api/analytics/query` — Gemini-generated, SQLGlot-validated read-only analytics SQL
- `POST /api/reports/generate`, `GET /api/reports/latest` — commercial reports

## Verification

Run backend tests with `backend/.venv/bin/python -m pytest -q` and build the frontend with `npm run build` from `frontend/`.
