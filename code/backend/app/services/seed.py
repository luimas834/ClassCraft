"""Puts the rows an empty database needs before anyone can sign in.
Run as: python -m app.services.seed --bootstrap
"""

import argparse
import logging

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.audit import log_activity
from app.config import settings
from app.database import SessionLocal
from app.models import SETTINGS_ID, AppSettings, User
from app.security import hash_password

logger = logging.getLogger(__name__)


def ensure_settings_row(db: Session) -> AppSettings:
    """Make sure the one settings row exists, and return it."""
    existing = db.get(AppSettings, SETTINGS_ID)
    if existing is not None:
        return existing

    row = AppSettings(id=SETTINGS_ID)
    db.add(row)
    logger.info("Created the settings row.")
    return row


def ensure_first_committee_account(db: Session) -> User | None:
    """Create the first committee account from .env, unless one already exists.

    Returns the new account, or None when a committee account was already
    there. The password comes from FIRST_ADMIN_PASSWORD and must be replaced
    at the first sign-in, so the value in .env stops working immediately.
    """
    already_there = db.scalars(select(User).where(User.role == "committee")).first()
    if already_there is not None:
        return None

    email = settings.first_admin_email.strip().lower()
    taken = db.scalars(select(User).where(func.lower(User.email) == email)).first()
    if taken is not None:
        return None

    account = User(
        email=email,
        full_name=settings.first_admin_name,
        role="committee",
        password_hash=hash_password(settings.first_admin_password),
        must_change_password=True,
    )
    db.add(account)
    db.flush()
    log_activity(
        db,
        None,
        "user.created",
        f"The first committee account {email} was created at first start.",
        "user",
        account.id,
    )
    # The address is useful in the log; the password never is.
    logger.info("Created the first committee account %s.", email)
    return account


def bootstrap() -> None:
    """Prepare an empty database: the settings row and the first account."""
    db = SessionLocal()
    try:
        ensure_settings_row(db)
        ensure_first_committee_account(db)
        db.commit()
    finally:
        db.close()


def main() -> None:
    """Read the command line and do what it asks."""
    parser = argparse.ArgumentParser(description="Load the rows a new database needs.")
    parser.add_argument(
        "--bootstrap",
        action="store_true",
        help="create the settings row and the first committee account if they are missing",
    )
    arguments = parser.parse_args()

    logging.basicConfig(level=settings.log_level.upper())
    if arguments.bootstrap:
        bootstrap()


if __name__ == "__main__":
    main()
