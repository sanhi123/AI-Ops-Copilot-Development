from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
import io
from datetime import datetime
from playwright.sync_api import sync_playwright

router = APIRouter()

def _render_html(batch_id: str) -> str:
    """Return a minimal HTML representation for a batch report.
    In a real implementation this would query the database and format tables,
    charts, etc. For now it provides a placeholder with the batch identifier.
    """
    return f"""
    <html>
      <head><title>Report for batch {batch_id}</title></head>
      <body>
        <h1>Report for batch {batch_id}</h1>
        <p>Generated at {datetime.utcnow().isoformat()}Z</p>
      </body>
    </html>
    """

@router.get("/{batch_id}", summary="Generate PDF report for a batch")
def generate_report(batch_id: str):
    """Generate a PDF report for the given ``batch_id``.
    Returns a streaming PDF response with a ``Content‑Disposition`` header so the
    browser downloads the file as ``report_<batch_id>.pdf``.
    """
    html = _render_html(batch_id)
    try:
        # Lazy import Playwright to avoid import‑time failures
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.set_content(html)
            pdf_bytes = page.pdf()
            browser.close()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {exc}")
    stream = io.BytesIO(pdf_bytes)
    filename = f"report_{batch_id}.pdf"
    return StreamingResponse(
        stream,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=\"{filename}\""},
    )
