"""What the class endpoints accept and return.
The sentences come from Part 7.6, screen SCR-13.
"""

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import CLASS_KINDS

KIND_MISSING = "Choose a kind."
SIZE_RULE = "Enter a whole number from 1 to 500."
GROUP_NAME_TWICE = "Group names must be different inside one class."
DIVISION_NEEDS_GROUP = "A division needs at least one group."


def check_kind(value: str) -> str:
    """One of the three kinds of class."""
    if value not in CLASS_KINDS:
        raise ValueError(KIND_MISSING)
    return value


def check_size(value: int | None) -> int | None:
    """How many students, if the department knows."""
    if value is None:
        return None
    if value < 1 or value > 500:
        raise ValueError(SIZE_RULE)
    return value


def check_code(value: str) -> str:
    """The short code a class is listed under, such as CSE1-S1."""
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Enter a code.")
    if len(cleaned) > 20:
        raise ValueError("Use at most 20 characters.")
    return cleaned


def check_class_name(value: str) -> str:
    """The full name of the class."""
    cleaned = value.strip()
    if len(cleaned) < 2:
        raise ValueError("Enter a name.")
    if len(cleaned) > 100:
        raise ValueError("Use at most 100 characters.")
    return cleaned


class GroupIn(BaseModel):
    """One group chip. `id` is null for a group that is being added."""

    id: int | None = None
    name: str
    size: int | None = None

    @field_validator("name")
    @classmethod
    def name_is_usable(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Enter a group name.")
        if len(cleaned) > 20:
            raise ValueError("Use at most 20 characters.")
        return cleaned

    @field_validator("size")
    @classmethod
    def size_is_usable(cls, value: int | None) -> int | None:
        return check_size(value)


class DivisionIn(BaseModel):
    """One division, with the groups it is made of."""

    id: int | None = None
    name: str | None = None
    groups: list[GroupIn]

    @field_validator("name")
    @classmethod
    def name_is_usable(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        cleaned = value.strip()
        if len(cleaned) > 40:
            raise ValueError("Use at most 40 characters.")
        return cleaned

    @field_validator("groups")
    @classmethod
    def has_a_group(cls, value: list[GroupIn]) -> list[GroupIn]:
        if not value:
            raise ValueError(DIVISION_NEEDS_GROUP)
        return value


class ClassIn(BaseModel):
    """The class form, with the whole divisions editor inside it."""

    code: str
    name: str
    kind: str
    size: int | None = None
    divisions: list[DivisionIn] = Field(default_factory=list)

    @field_validator("code")
    @classmethod
    def code_is_usable(cls, value: str) -> str:
        return check_code(value)

    @field_validator("name")
    @classmethod
    def name_is_usable(cls, value: str) -> str:
        return check_class_name(value)

    @field_validator("kind")
    @classmethod
    def kind_is_known(cls, value: str) -> str:
        return check_kind(value)

    @field_validator("size")
    @classmethod
    def size_is_usable(cls, value: int | None) -> int | None:
        return check_size(value)


class GroupOut(BaseModel):
    """One group of students."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    size: int | None


class DivisionOut(BaseModel):
    """One division and its groups."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str | None
    sort_order: int
    groups: list[GroupOut]


class ClassOut(BaseModel):
    """One class, as the Classes screen shows it."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    kind: str
    size: int | None
    sort_order: int
    divisions: list[DivisionOut]

    # The router fills this total from the lesson tables.
    lesson_count: int = 0
    periods_per_week: int = 0
