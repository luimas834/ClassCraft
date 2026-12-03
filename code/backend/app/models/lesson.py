"""Lessons, their teachers and audiences, and the weekly meeting cards."""

from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Lesson(Base):
    """One teaching assignment, which produces one card per weekly meeting."""

    __tablename__ = "lessons"
    __table_args__ = (
        CheckConstraint("length_periods between 1 and 3", name="lessons_length_periods_range"),
        CheckConstraint("per_week between 1 and 10", name="lessons_per_week_range"),
        CheckConstraint(
            "week_pattern in ('all', 'A', 'B')", name="lessons_week_pattern_allowed"
        ),
        CheckConstraint(
            "room_mode in ('group', 'fixed', 'none')", name="lessons_room_mode_allowed"
        ),
        CheckConstraint(
            "room_mode <> 'group' or room_group_id is not null",
            name="lessons_group_mode_required",
        ),
        CheckConstraint(
            "room_mode = 'group' or room_group_id is null",
            name="lessons_group_mode_only",
        ),
        CheckConstraint(
            "room_mode <> 'fixed' or fixed_room_id is not null",
            name="lessons_fixed_mode_required",
        ),
        CheckConstraint(
            "room_mode = 'fixed' or fixed_room_id is null",
            name="lessons_fixed_mode_only",
        ),
        CheckConstraint("note is null or char_length(note) <= 300", name="lessons_note_length"),
        Index("ix_lessons_course_id", "course_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="RESTRICT"), nullable=False
    )
    length_periods: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    per_week: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    week_pattern: Mapped[str] = mapped_column(
        String(5), nullable=False, default="all", server_default="all"
    )
    room_mode: Mapped[str] = mapped_column(String(10), nullable=False)
    room_group_id: Mapped[int | None] = mapped_column(
        ForeignKey("room_groups.id", ondelete="RESTRICT")
    )
    fixed_room_id: Mapped[int | None] = mapped_column(
        ForeignKey("rooms.id", ondelete="RESTRICT")
    )
    allow_same_day: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    note: Mapped[str | None] = mapped_column(String(300))
    needs_confirmation: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    teachers: Mapped[list["LessonTeacher"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin"
    )
    audiences: Mapped[list["LessonAudience"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin"
    )
    cards: Mapped[list["Card"]] = relationship(
        cascade="all, delete-orphan", order_by="Card.ordinal", lazy="selectin"
    )


class LessonTeacher(Base):
    """A teacher assigned to a lesson; a lesson may have several."""

    __tablename__ = "lesson_teachers"

    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("lessons.id", ondelete="CASCADE"), primary_key=True
    )
    teacher_id: Mapped[int] = mapped_column(
        ForeignKey("teachers.id", ondelete="RESTRICT"), primary_key=True
    )


class LessonAudience(Base):
    """A class or one of its groups that attends a lesson."""

    __tablename__ = "lesson_audiences"
    __table_args__ = (
        Index("ix_lesson_audiences_class_id", "class_id"),
        UniqueConstraint(
            "lesson_id",
            "class_id",
            "group_id",
            name="lesson_audiences_lesson_class_group_key",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False
    )
    class_id: Mapped[int] = mapped_column(
        ForeignKey("classes.id", ondelete="RESTRICT"), nullable=False
    )
    group_id: Mapped[int | None] = mapped_column(
        ForeignKey("groups.id", ondelete="RESTRICT")
    )


class Card(Base):
    """One weekly occurrence of a lesson; may have a fixed day and period."""

    __tablename__ = "cards"
    __table_args__ = (
        CheckConstraint("ordinal between 1 and 10", name="cards_ordinal_range"),
        CheckConstraint(
            "(fixed_day_id is null) = (fixed_period_id is null)",
            name="cards_fixed_slot_pair",
        ),
        CheckConstraint(
            "fixed_reason is null or fixed_reason in ('external', 'committee')",
            name="cards_fixed_reason_allowed",
        ),
        UniqueConstraint("lesson_id", "ordinal", name="cards_lesson_ordinal_key"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False
    )
    ordinal: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    fixed_day_id: Mapped[int | None] = mapped_column(
        ForeignKey("days.id", ondelete="RESTRICT")
    )
    fixed_period_id: Mapped[int | None] = mapped_column(
        ForeignKey("periods.id", ondelete="RESTRICT")
    )
    fixed_reason: Mapped[str | None] = mapped_column(String(12))
