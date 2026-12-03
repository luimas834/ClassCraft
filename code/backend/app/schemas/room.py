"""What the room and room-group endpoints accept and return.
The sentences come from Part 7.6, screen SCR-12.
"""

from pydantic import BaseModel, ConfigDict, field_validator

from app.models import ROOM_KINDS
from app.schemas.fields import check_name

KIND_MISSING = "Choose a type."


def check_kind(value: str) -> str:
    """One of the three room types."""
    if value not in ROOM_KINDS:
        raise ValueError(KIND_MISSING)
    return value


def check_capacity(value: int | None) -> int | None:
    """How many students fit, if the committee knows."""
    if value is None:
        return None
    if value < 1 or value > 1000:
        raise ValueError("Enter a whole number from 1 to 1000.")
    return value


class RoomGroupIn(BaseModel):
    """The room-group form."""

    name: str
    kind: str

    @field_validator("name")
    @classmethod
    def name_is_usable(cls, value: str) -> str:
        return check_name(value, "Enter a group name.", limit=40)

    @field_validator("kind")
    @classmethod
    def kind_is_known(cls, value: str) -> str:
        return check_kind(value)


class RoomGroupOut(BaseModel):
    """One room group, with how many rooms it holds."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    kind: str
    room_count: int = 0


class RoomIn(BaseModel):
    """The add-room form."""

    name: str
    kind: str
    room_group_id: int | None = None
    capacity: int | None = None

    @field_validator("name")
    @classmethod
    def name_is_usable(cls, value: str) -> str:
        return check_name(value, "Enter a room name.", limit=40)

    @field_validator("kind")
    @classmethod
    def kind_is_known(cls, value: str) -> str:
        return check_kind(value)

    @field_validator("capacity")
    @classmethod
    def capacity_is_usable(cls, value: int | None) -> int | None:
        return check_capacity(value)


class RoomUpdate(BaseModel):
    """The edit-room form. Every field may be left out."""

    name: str | None = None
    kind: str | None = None
    room_group_id: int | None = None
    capacity: int | None = None
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def name_is_usable(cls, value: str | None) -> str | None:
        return None if value is None else check_name(value, "Enter a room name.", limit=40)

    @field_validator("kind")
    @classmethod
    def kind_is_known(cls, value: str | None) -> str | None:
        return None if value is None else check_kind(value)

    @field_validator("capacity")
    @classmethod
    def capacity_is_usable(cls, value: int | None) -> int | None:
        return check_capacity(value)


class RoomOut(BaseModel):
    """One room, as the Rooms screen shows it."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    kind: str
    room_group_id: int | None
    capacity: int | None
    is_active: bool

    # The router fills this total from the lesson tables.
    lesson_count: int = 0
    periods_per_week: int = 0
