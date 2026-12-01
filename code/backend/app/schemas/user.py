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


class TeacherBrief(BaseModel):
    """Just enough of a teacher to name them next to an account."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str


class UserRow(UserOut):
    """One line of the account list, with the facts the Users screen shows."""

    is_active: bool
    last_login_at: datetime | None
    teacher: TeacherBrief | None = None


def check_full_name(value: str) -> str:
    """The shared name rule, so create and edit cannot drift apart."""
    cleaned = value.strip()
    if len(cleaned) < 2 or len(cleaned) > 100:
        raise ValueError("Use 2 to 100 characters.")
    return cleaned


class UserCreate(BaseModel):
    """The new-account form. The committee creates every account."""

    email: EmailStr
    full_name: str
    role: str
    teacher_id: int | None = None

    @field_validator("full_name")
    @classmethod
    def name_is_usable(cls, value: str) -> str:
        return check_full_name(value)

    @field_validator("role")
    @classmethod
    def role_is_known(cls, value: str) -> str:
        if value not in ("committee", "teacher"):
            raise ValueError("Choose committee or teacher.")
        return value


class UserUpdate(BaseModel):
    """The edit-account form. Every field may be left out.

    The role and the teacher behind an account never change: a wrong role is
    fixed by deactivating the account and creating the right one.
    """

    email: EmailStr | None = None
    full_name: str | None = None
    is_active: bool | None = None

    @field_validator("full_name")
    @classmethod
    def name_is_usable(cls, value: str | None) -> str | None:
        return None if value is None else check_full_name(value)


class UserCreated(BaseModel):
    """The answer to creating an account: the account and its one-time password."""

    user: UserRow
    temporary_password: str


class TemporaryPassword(BaseModel):
    """The answer to resetting a password."""

    temporary_password: str


class BulkTeachersIn(BaseModel):
    """Make accounts for many teachers at once.

    Either name the teachers, or ask for every teacher who has an email
    address and no account yet.
    """

    teacher_ids: list[int] | None = None
    all_with_email: bool = False


class BulkCreated(BaseModel):
    """One account that was made, with the password to hand over."""

    email: str
    full_name: str
    temporary_password: str


class BulkSkipped(BaseModel):
    """One teacher that was passed over, and why."""

    teacher: TeacherBrief
    reason: str


class BulkTeachersOut(BaseModel):
    """What the bulk run did: the accounts made and the teachers left out."""

    created: list[BulkCreated]
    skipped: list[BulkSkipped]
