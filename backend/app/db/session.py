import contextlib
from sqlalchemy.orm import Session
from .base import SessionLocal

def get_db() -> Session:
    """FastAPI dependency that provides a database session.

    Yields a SQLAlchemy Session and ensures it is closed after the request.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
