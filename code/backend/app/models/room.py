"""The rooms and room groups tables.
Rooms in one group are interchangeable, so a lesson may be put in any of them.
"""

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

ROOM_KINDS = ("classroom", "lab", "other")

_KIND_CHECK = "kind in ('classroom', 'lab', 'other')"


class RoomGroup(Base):
    """A set of rooms the solver may swap for one another."""

    __tablename__ = "room_groups"
    __table_args__ = (CheckConstraint(_KIND_CHECK, name="room_groups_kind_allowed"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)


class Room(Base):
    """One room a lesson can be held in."""

    __tablename__ = "rooms"
    __table_args__ = (
        CheckConstraint(_KIND_CHECK, name="rooms_kind_allowed"),
        CheckConstraint("capacity is null or capacity > 0", name="rooms_capacity_positive"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    # Null means a fixed room: a lesson placed here is never moved elsewhere.
    room_group_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("room_groups.id", ondelete="RESTRICT"), nullable=True
    )
    capacity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
