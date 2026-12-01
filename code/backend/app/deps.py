"""The dependencies FastAPI runs before an endpoint.
For now only the database session; the sign-in checks arrive with IT-09.
"""

from collections.abc import Iterator

from sqlalchemy.orm import Session

from app.database import SessionLocal


def get_db() -> Iterator[Session]:
    """Give the endpoint one session and close it afterwards, whatever happens.

    The endpoint commits when it changed something. If it raises, the session
    is closed without committing, so a half-finished change is never stored.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
