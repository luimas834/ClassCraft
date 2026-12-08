"""Request schemas for routine versions."""

from pydantic import BaseModel, Field, field_validator


class RoutineCreate(BaseModel):
    name: str = Field(min_length=1)
    copy_of: int | None = None

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Enter a routine name.")
        return value


class RoutinePatch(BaseModel):
    name: str | None = None
    note: str | None = None

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("Enter a routine name.")
        return value


class PlacementPut(BaseModel):
    """Where one card should go, and the state of the draft it was dragged in."""

    day_id: int
    period_id: int
    # Left out, the server keeps the room the card already has when it is free
    # and otherwise takes the first free room of the lesson's group.
    room_id: int | None = None
    revision: int
    # True after the committee answered "Place anyway" to a clash warning.
    force: bool = False


class LockPut(BaseModel):
    """Whether one card is pinned where it is."""

    locked: bool
    revision: int


class LockAllPut(BaseModel):
    """Lock or unlock many cards at once, optionally within one view."""

    locked: bool
    revision: int
    class_id: int | None = None
    teacher_id: int | None = None
