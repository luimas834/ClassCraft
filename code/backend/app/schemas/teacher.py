"""What the teacher endpoints accept and return.
The sentences come from Part 7.6, screen SCR-11.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator

from app.schemas.fields import check_code, check_email, check_name

NAME_MISSING = "Enter the teacher's name."


class TeacherIn(BaseModel):
    """The add-teacher form."""

    code: str
    name: str
    tag: str | None = None
    is_external: bool = False
    is_placeholder: bool = False
    email: str | None = None

    @field_validator("code")
    @classmethod
    def code_is_usable(cls, value: str) -> str:
        return check_code(value)

    @field_validator("name")
    @classmethod
    def name_is_usable(cls, value: str) -> str:
        if len(value.strip()) < 2:
            raise ValueError(NAME_MISSING)
        return check_name(value, NAME_MISSING)

    @field_validator("tag")
    @classmethod
    def tag_is_short(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        if len(value.strip()) > 10:
            raise ValueError("Use at most 10 characters.")
        return value.strip()

    @field_validator("email")
    @classmethod
    def email_is_usable(cls, value: str | None) -> str | None:
        return check_email(value)


class TeacherUpdate(BaseModel):
    """The edit-teacher form. Every field may be left out."""

    code: str | None = None
    name: str | None = None
    tag: str | None = None
    is_external: bool | None = None
    is_placeholder: bool | None = None
    email: str | None = None
    is_active: bool | None = None

    @field_validator("code")
    @classmethod
    def code_is_usable(cls, value: str | None) -> str | None:
        return None if value is None else check_code(value)

    @field_validator("name")
    @classmethod
    def name_is_usable(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if len(value.strip()) < 2:
            raise ValueError(NAME_MISSING)
        return check_name(value, NAME_MISSING)

    @field_validator("tag")
    @classmethod
    def tag_is_short(cls, value: str | None) -> str | None:
        return TeacherIn.tag_is_short(value)

    @field_validator("email")
    @classmethod
    def email_is_usable(cls, value: str | None) -> str | None:
        return check_email(value)


class TeacherOut(BaseModel):
    """One teacher, as the Teachers screen shows them."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    tag: str | None
    is_external: bool
    is_placeholder: bool
    email: str | None
    is_active: bool
    availability_submitted_at: datetime | None

    # Lessons arrive in IT-18; until then these are honestly zero.
    lesson_count: int = 0
    periods_per_week: int = 0
    has_account: bool = False
