"""Unavailable and preferred cells for teachers, rooms and classes."""

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class TimeOff(Base):
    """One unavailable or preferred day/period cell for exactly one owner."""

    __tablename__ = "time_off"
    __table_args__ = (
        CheckConstraint(
            "num_nonnulls(teacher_id, room_id, class_id) = 1",
            name="time_off_one_owner",
        ),
        CheckConstraint(
            "status in ('unavailable', 'preferred')", name="time_off_status_allowed"
        ),
        CheckConstraint(
            "status <> 'preferred' or teacher_id is not null",
            name="time_off_preferred_teacher_only",
        ),
        CheckConstraint(
            "reason is null or char_length(reason) <= 100",
            name="time_off_reason_length",
        ),
        Index(
            "uq_time_off_teacher_slot",
            "teacher_id",
            "day_id",
            "period_id",
            unique=True,
            postgresql_where=text("teacher_id is not null"),
        ),
        Index(
            "uq_time_off_room_slot",
            "room_id",
            "day_id",
            "period_id",
            unique=True,
            postgresql_where=text("room_id is not null"),
        ),
        Index(
            "uq_time_off_class_slot",
            "class_id",
            "day_id",
            "period_id",
            unique=True,
            postgresql_where=text("class_id is not null"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    teacher_id: Mapped[int | None] = mapped_column(
        ForeignKey("teachers.id", ondelete="CASCADE")
    )
    room_id: Mapped[int | None] = mapped_column(ForeignKey("rooms.id", ondelete="CASCADE"))
    class_id: Mapped[int | None] = mapped_column(
        ForeignKey("classes.id", ondelete="CASCADE")
    )
    day_id: Mapped[int] = mapped_column(
        ForeignKey("days.id", ondelete="RESTRICT"), nullable=False
    )
    period_id: Mapped[int] = mapped_column(
        ForeignKey("periods.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(12), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(100))
