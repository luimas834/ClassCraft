"""What the course endpoints accept and return.
The sentences come from Part 7.6, screen SCR-14.
"""

from pydantic import BaseModel, ConfigDict, field_validator

from app.models import COLOUR_COUNT, COURSE_KINDS

KIND_MISSING = "Choose a kind."
CODE_MISSING = "Enter a course code."


def check_kind(value: str) -> str:
    """Theory, lab or other."""
    if value not in COURSE_KINDS:
        raise ValueError(KIND_MISSING)
    return value


def check_code(value: str) -> str:
    """The course code, such as "CSE 4105"."""
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(CODE_MISSING)
    if len(cleaned) > 30:
        raise ValueError("Use at most 30 characters.")
    return cleaned


def check_title(value: str | None) -> str | None:
    """The spoken name of the course. The committee may leave it out."""
    if value is None or not value.strip():
        return None
    cleaned = value.strip()
    if len(cleaned) > 120:
        raise ValueError("Use at most 120 characters.")
    return cleaned


def check_colour(value: int | None) -> int | None:
    """One of the twelve swatches, or None for "Automatic"."""
    if value is None:
        return None
    if value < 0 or value >= COLOUR_COUNT:
        raise ValueError(f"Choose a colour from 0 to {COLOUR_COUNT - 1}.")
    return value


class CourseIn(BaseModel):
    """The add-course form."""

    code: str
    title: str | None = None
    kind: str
    colour: int | None = None

    @field_validator("code")
    @classmethod
    def code_is_usable(cls, value: str) -> str:
        return check_code(value)

    @field_validator("title")
    @classmethod
    def title_is_usable(cls, value: str | None) -> str | None:
        return check_title(value)

    @field_validator("kind")
    @classmethod
    def kind_is_known(cls, value: str) -> str:
        return check_kind(value)

    @field_validator("colour")
    @classmethod
    def colour_is_usable(cls, value: int | None) -> int | None:
        return check_colour(value)


class CourseUpdate(BaseModel):
    """The edit-course form. Every field may be left out."""

    code: str | None = None
    title: str | None = None
    kind: str | None = None
    colour: int | None = None

    @field_validator("code")
    @classmethod
    def code_is_usable(cls, value: str | None) -> str | None:
        return None if value is None else check_code(value)

    @field_validator("title")
    @classmethod
    def title_is_usable(cls, value: str | None) -> str | None:
        return check_title(value)

    @field_validator("kind")
    @classmethod
    def kind_is_known(cls, value: str | None) -> str | None:
        return None if value is None else check_kind(value)

    @field_validator("colour")
    @classmethod
    def colour_is_usable(cls, value: int | None) -> int | None:
        return check_colour(value)


class CourseOut(BaseModel):
    """One course, as the Courses screen shows it."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    title: str | None
    kind: str
    colour: int | None

    # The router fills this total from the lesson tables.
    lesson_count: int = 0
    periods_per_week: int = 0
