"""Shared lesson counts used by resource screens and in-use guards."""

from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from app.models import Lesson, LessonAudience, LessonTeacher, Room


def stats_for(db: Session, owner: str, owner_id: int) -> tuple[int, int]:
    """Return (lesson count, teaching periods per week) for one resource."""
    statement = select(
        func.count(Lesson.id),
        func.coalesce(func.sum(Lesson.length_periods * Lesson.per_week), 0),
    )

    if owner == "teacher":
        lesson_ids = select(LessonTeacher.lesson_id).where(
            LessonTeacher.teacher_id == owner_id
        )
        statement = statement.where(Lesson.id.in_(lesson_ids))
    elif owner == "class":
        # A joint lesson may have several audience rows for the same class.
        lesson_ids = select(LessonAudience.lesson_id).where(
            LessonAudience.class_id == owner_id
        )
        statement = statement.where(Lesson.id.in_(lesson_ids))
    elif owner == "course":
        statement = statement.where(Lesson.course_id == owner_id)
    elif owner == "room":
        room = db.get(Room, owner_id)
        if room is None:
            return 0, 0

        condition = Lesson.fixed_room_id == owner_id
        if room.room_group_id is not None:
            condition = condition | (
                (Lesson.room_mode == "group")
                & (Lesson.room_group_id == room.room_group_id)
            )
        statement = statement.where(condition)
    elif owner == "room_group":
        statement = statement.where(Lesson.room_group_id == owner_id)
    else:
        return 0, 0

    count, periods = db.execute(statement).one()
    return int(count or 0), int(periods or 0)


def group_lesson_count(db: Session, group_id: int) -> int:
    """Count lessons that explicitly name this class group."""
    statement = (
        select(func.count(distinct(Lesson.id)))
        .join(LessonAudience)
        .where(LessonAudience.group_id == group_id)
    )
    return int(db.scalar(statement) or 0)
