"""What the account endpoints accept and return.
The sentences here are the ones Part 7.5 prints under the fields.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, field_validator

from app.security import MINIMUM_PASSWORD_LENGTH


class LoginIn(BaseModel):
    """The sign-in form."""

    email: EmailStr
    password: str

    @field_validator("password")
    @classmethod
    def password_is_given(cls, value: str) -> str:
        if not value:
            raise ValueError("Enter your password.")
        return value


class ChangePasswordIn(BaseModel):
    """The change-password form. The server checks the current password again."""

    current_password: str
    new_password: str

    @field_validator("current_password")
    @classmethod
    def current_is_given(cls, value: str) -> str:
        if not value:
            raise ValueError("Enter your current password.")
        return value

    @field_validator("new_password")
    @classmethod
    def new_is_long_enough(cls, value: str) -> str:
        if len(value) < MINIMUM_PASSWORD_LENGTH:
            raise ValueError(f"Use at least {MINIMUM_PASSWORD_LENGTH} characters.")
        return value


class UserOut(BaseModel):
    """Who is signed in, as /auth/me answers it."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: str
    teacher_id: int | None
    must_change_password: bool


class UserRow(UserOut):
    """One line of the account list, with the facts the Users screen shows."""

    is_active: bool
    last_login_at: datetime | None
