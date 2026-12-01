"""Passwords and session tokens.
Hashes passwords with argon2 and signs a short-lived token kept in a cookie.
"""

import secrets
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error
from fastapi import Response

from app.config import settings

# The name of the cookie that carries the session token.
COOKIE_NAME = "cc_session"

# Short passwords are the easiest ones to guess, so the rule is in one place.
MINIMUM_PASSWORD_LENGTH = 10

TEMPORARY_PASSWORD_LENGTH = 12

# Letters and digits that cannot be mistaken for one another. A committee
# member reads this password aloud or copies it from a dialog, so 0 and O,
# and 1, l and I, are all left out.
_SAFE_CHARACTERS = "abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"

JWT_ALGORITHM = "HS256"

# argon2 is slow on purpose: a stolen database stays expensive to attack.
_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """Turn a password into a one-way hash. The password itself is never stored."""
    return _hasher.hash(password)


def password_matches(password_hash: str, password: str) -> bool:
    """Say whether this password produced that hash.

    Every argon2 failure means the same thing to the caller — wrong password —
    so a damaged hash cannot be told apart from a wrong guess.
    """
    try:
        return _hasher.verify(password_hash, password)
    except Argon2Error:
        return False


def temporary_password() -> str:
    """A fresh password for a new account, shown to the committee once.

    `secrets` is used rather than `random`: the latter is predictable, so a
    guessed sequence could produce someone else's temporary password.
    """
    return "".join(secrets.choice(_SAFE_CHARACTERS) for _ in range(TEMPORARY_PASSWORD_LENGTH))


def create_token(user_id: int, role: str) -> str:
    """Sign a token that names the user, the role and when it stops being valid."""
    expires_at = datetime.now(UTC) + timedelta(minutes=settings.access_token_minutes)
    payload = {"sub": str(user_id), "role": role, "exp": expires_at}
    return jwt.encode(payload, settings.secret_key, algorithm=JWT_ALGORITHM)


def read_token(token: str) -> int | None:
    """Return the user id inside a valid token, or None.

    None covers every bad case together: a changed signature, an expired
    token, or something that is not a token at all.
    """
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError:
        return None

    subject = payload.get("sub")
    if subject is None:
        return None
    try:
        return int(subject)
    except (TypeError, ValueError):
        return None


def set_session_cookie(response: Response, token: str) -> None:
    """Put the token in the browser in a way page scripts cannot read.

    httponly keeps JavaScript out, so a script injected into the page cannot
    steal the session. samesite="lax" stops another site from using the cookie
    for a silent request. secure is on in production, where HTTPS is used.
    """
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=settings.access_token_minutes * 60,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    """Remove the cookie, with the same flags the browser stored it under."""
    response.delete_cookie(
        key=COOKIE_NAME,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )
