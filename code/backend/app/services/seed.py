"""Puts the rows an empty database needs before anyone can sign in.
Run as: python -m app.services.seed --bootstrap
"""

import argparse
import logging
from datetime import time

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.audit import log_activity
from app.config import settings
from app.database import SessionLocal
from app.models import SETTINGS_ID, AppSettings, Day, Period, User
from app.security import hash_password

logger = logging.getLogger(__name__)

# The default week: Monday to Friday are taught, the weekend is switched off
# but kept, so a department that later teaches on Saturday only ticks it on.
DEFAULT_DAYS = (
    ("Monday", "Mon", True),
    ("Tuesday", "Tue", True),
    ("Wednesday", "Wed", True),
    ("Thursday", "Thu", True),
    ("Friday", "Fri", True),
    ("Saturday", "Sat", False),
    ("Sunday", "Sun", False),
)

# The IUT grid: six periods with lunch after the fourth. A lesson of two or
# three periods may begin at period 1, 3 or 5.
DEFAULT_PERIODS = (
    (time(8, 0), time(9, 15), True, False),
    (time(9, 15), time(10, 30), False, False),
    (time(10, 30), time(11, 45), True, False),
    (time(11, 45), time(13, 0), False, True),
    (time(14, 30), time(15, 45), True, False),
    (time(15, 45), time(17, 0), False, False),
)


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


def ensure_default_grid(db: Session) -> bool:
    """Write the default week and day when the grid is still empty.

    Returns True when it wrote the grid. A grid the committee has already
    changed is never touched, so this is safe to run at every start.
    """
    if db.scalars(select(Day)).first() is not None:
        return False

    for position, (name, short_name, is_active) in enumerate(DEFAULT_DAYS, start=1):
        db.add(Day(name=name, short_name=short_name, sort_order=position, is_active=is_active))

    for number, (start, end, starts_block, break_after) in enumerate(DEFAULT_PERIODS, start=1):
        db.add(
            Period(
                number=number,
                start_time=start,
                end_time=end,
                starts_block=starts_block,
                break_after=break_after,
            )
        )

    logger.info("Created the default period grid.")
    return True


def bootstrap() -> None:
    """Prepare an empty database: the settings row, the account and the grid."""
    db = SessionLocal()
    try:
        ensure_settings_row(db)
        ensure_first_committee_account(db)
        ensure_default_grid(db)
        db.commit()
    finally:
        db.close()


def main() -> None:
    """Read the command line and do what it asks."""
    parser = argparse.ArgumentParser(description="Load the rows a new database needs.")
    parser.add_argument(
        "--bootstrap",
        action="store_true",
        help="create the settings row, the first committee account and the grid",
    )
    arguments = parser.parse_args()

    logging.basicConfig(level=settings.log_level.upper())
    if arguments.bootstrap:
        bootstrap()


if __name__ == "__main__":
    main()
