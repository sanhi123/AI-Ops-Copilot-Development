import sys
import os
# Ensure the backend directory is on PYTHONPATH
backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if backend_path not in sys.path:
    sys.path.append(backend_path)

from app.main import app
from app.db.base import Base
from app.core.config import settings
from app.api.ingest import router as ingest_router
from app.api.health import router as health_router
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Override get_db dependency to use in‑memory SQLite for fast tests

def get_test_db():
    engine = create_engine('sqlite:///:memory:', connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

# Apply routers with overridden dependency (health already included in app)
app.dependency_overrides["app.db.base.SessionLocal"] = get_test_db
# Ensure routers are included (they already are in main)
client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
