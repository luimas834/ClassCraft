"""The connection to PostgreSQL.
Gives the app one engine, a session maker, and the base class for the tables.
"""

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

# pool_pre_ping asks the database whether a reused connection is still alive.
# Without it the first request after a database restart fails.
engine = create_engine(settings.database_url, pool_pre_ping=True, future=True)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Every table class inherits from this one."""


def defer_unique(db: Session, *constraints: str) -> None:
    """Have PostgreSQL check these uniqueness rules at the end of the transaction.

    A list that is renumbered in one pass holds the same number twice for a
    moment: giving day 2 the position 1 before day 1 has moved away from it.
    The rule still holds once the change is finished, so this only moves the
    moment it is checked. The names are written in our own code, never taken
    from a request.
    """
    db.execute(text(f"set constraints {', '.join(constraints)} deferred"))
