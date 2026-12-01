"""The dependencies FastAPI runs before an endpoint.
They hand over the database session and answer who is calling and what they may do.
"""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Cookie, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import errors
from app.database import SessionLocal
from app.models import User
from app.security import COOKIE_NAME, read_token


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


DbSession = Annotated[Session, Depends(get_db)]


def current_user(
    db: DbSession,
    cc_session: Annotated[str | None, Cookie()] = None,
) -> User:
    """The signed-in user, or 401.

    One answer covers a missing cookie, a changed or expired token, a user who
    was deleted and a deactivated account: a caller learns only that they are
    not signed in, never which of those it was.
    """
    if not cc_session:
        raise errors.not_authenticated()

    user_id = read_token(cc_session)
    if user_id is None:
        raise errors.not_authenticated()

    user = db.scalars(select(User).where(User.id == user_id)).first()
    if user is None or not user.is_active:
        raise errors.not_authenticated()

    return user


CurrentUser = Annotated[User, Depends(current_user)]


def active_session(user: CurrentUser) -> User:
    """The signed-in user, once their password is their own.

    A brand-new account carries a temporary password that a committee member
    has seen. Until it is replaced, every endpoint outside /auth refuses, so
    that password cannot be used to do real work.
    """
    if user.must_change_password:
        raise errors.forbidden(
            "Please change your password before you continue.",
            code="password_change_required",
        )
    return user


ActiveUser = Annotated[User, Depends(active_session)]


def require_committee(user: ActiveUser) -> User:
    """Only a committee member may pass."""
    if user.role != "committee":
        raise errors.forbidden("Only the routine committee may do this.")
    return user


def require_teacher(user: ActiveUser) -> User:
    """Only a teacher account may pass."""
    if user.role != "teacher":
        raise errors.forbidden("Only a teacher may do this.")
    return user


CommitteeUser = Annotated[User, Depends(require_committee)]
TeacherUser = Annotated[User, Depends(require_teacher)]
