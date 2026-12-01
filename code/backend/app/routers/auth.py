"""Signing in, signing out, and changing your own password.
These are the only endpoints a caller may reach without a usable session.
"""

from datetime import UTC, datetime

from fastapi import APIRouter, Response, status
from sqlalchemy import func, select

from app import errors
from app.audit import log_activity
from app.deps import CurrentUser, DbSession
from app.models import User
from app.schemas.user import ChangePasswordIn, LoginIn, UserOut
from app.security import (
    clear_session_cookie,
    create_token,
    hash_password,
    password_matches,
    set_session_cookie,
)

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/login", response_model=UserOut)
def login(body: LoginIn, response: Response, db: DbSession) -> User:
    """Check the password, then put a signed token in a cookie."""
    # Addresses are stored in lower case, so the comparison uses lower case too.
    email = body.email.strip().lower()
    user = db.scalars(select(User).where(func.lower(User.email) == email)).first()

    # The same answer for an unknown address and a wrong password: otherwise
    # this endpoint would tell a stranger which addresses have an account.
    if user is None or not password_matches(user.password_hash, body.password):
        raise errors.AppError(401, "invalid_credentials", "Email or password is wrong.")

    if not user.is_active:
        raise errors.AppError(
            403,
            "account_disabled",
            "This account has been deactivated. Contact the routine committee.",
        )

    user.last_login_at = datetime.now(UTC)
    log_activity(db, user, "user.signed_in", f"{user.full_name} signed in.", "user", user.id)
    db.commit()

    set_session_cookie(response, create_token(user.id, user.role))
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response) -> None:
    """Remove the cookie. A token already sent stays valid until it expires."""
    clear_session_cookie(response)


@router.get("/me", response_model=UserOut)
def read_me(user: CurrentUser) -> User:
    """Who the cookie belongs to. Works while the password must still change."""
    return user


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(body: ChangePasswordIn, user: CurrentUser, db: DbSession) -> None:
    """Replace your own password, after proving you know the current one."""
    if not password_matches(user.password_hash, body.current_password):
        raise errors.validation_error({"current_password": "The current password is wrong."})

    if body.new_password == body.current_password:
        raise errors.validation_error(
            {"new_password": "Choose a password you have not used here before."}
        )

    user.password_hash = hash_password(body.new_password)
    user.must_change_password = False
    log_activity(
        db,
        user,
        "user.password_changed",
        f"{user.full_name} changed their password.",
        "user",
        user.id,
    )
    db.commit()
