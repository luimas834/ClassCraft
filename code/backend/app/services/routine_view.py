"""Build the shared RoutineView representation."""

from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    AppSettings,
    Card,
    Course,
    Day,
    Division,
    Group,
    Klass,
    Lesson,
    LessonAudience,
    LessonTeacher,
    Period,
    Placement,
    Room,
    Teacher,
)
from app.models.routine import RoutineVersion
from app.services.problem_builder import problems_of, score_of


def build(db: Session, version: RoutineVersion) -> dict:
    """Build a RoutineView from live tables or a published snapshot."""

    if version.status in ("published", "archived"):
        return version.snapshot

    settings = db.get(AppSettings, 1)

    days = db.scalars(select(Day).order_by(Day.sort_order)).all()
    periods = db.scalars(select(Period).order_by(Period.number)).all()
    classes = db.scalars(select(Klass).order_by(Klass.sort_order)).all()
    teachers = db.scalars(select(Teacher).order_by(Teacher.code)).all()
    rooms = db.scalars(select(Room).order_by(Room.name)).all()

    divisions = db.scalars(select(Division).order_by(Division.class_id, Division.sort_order)).all()
    groups = db.scalars(select(Group).order_by(Group.id)).all()

    groups_by_division = defaultdict(list)
    group_by_id = {}

    for group in groups:
        groups_by_division[group.division_id].append({"id": group.id, "name": group.name})
        group_by_id[group.id] = group

    divisions_by_class = defaultdict(list)
    for division in divisions:
        divisions_by_class[division.class_id].append(
            {
                "id": division.id,
                "groups": groups_by_division[division.id],
            }
        )

    class_views = [
        {
            "id": klass.id,
            "code": klass.code,
            "name": klass.name,
            "kind": klass.kind,
            "divisions": divisions_by_class[klass.id],
        }
        for klass in classes
    ]

    card_rows = db.execute(
        select(Card, Lesson, Course)
        .join(Lesson, Card.lesson_id == Lesson.id)
        .join(Course, Lesson.course_id == Course.id)
        .order_by(Lesson.id, Card.ordinal)
    ).all()

    lesson_ids = {lesson.id for _, lesson, _ in card_rows}

    lesson_teachers = (
        db.scalars(
            select(LessonTeacher)
            .where(LessonTeacher.lesson_id.in_(lesson_ids))
            .order_by(LessonTeacher.lesson_id, LessonTeacher.teacher_id)
        ).all()
        if lesson_ids
        else []
    )

    lesson_audiences = (
        db.scalars(
            select(LessonAudience)
            .where(LessonAudience.lesson_id.in_(lesson_ids))
            .order_by(LessonAudience.lesson_id, LessonAudience.id)
        ).all()
        if lesson_ids
        else []
    )

    teachers_by_lesson = defaultdict(list)
    for assignment in lesson_teachers:
        teachers_by_lesson[assignment.lesson_id].append(assignment.teacher_id)

    audiences_by_lesson = defaultdict(list)
    for audience in lesson_audiences:
        group = group_by_id.get(audience.group_id)
        audiences_by_lesson[audience.lesson_id].append(
            {
                "class_id": audience.class_id,
                "group_id": audience.group_id,
                "division_id": group.division_id if group else None,
            }
        )

    placements = db.scalars(select(Placement).where(Placement.version_id == version.id)).all()
    placements_by_card = {placement.card_id: placement for placement in placements}

    card_views = []

    for card, lesson, course in card_rows:
        placement = placements_by_card.get(card.id)

        card_views.append(
            {
                "card_id": card.id,
                "lesson_id": lesson.id,
                "course": {
                    "id": course.id,
                    "code": course.code,
                    "title": course.title,
                    "kind": course.kind,
                    "colour": course.colour,
                },
                "length": lesson.length_periods,
                "weeks": lesson.week_pattern,
                "teacher_ids": teachers_by_lesson[lesson.id],
                "audiences": audiences_by_lesson[lesson.id],
                "room_mode": lesson.room_mode,
                "room_group_id": lesson.room_group_id,
                "fixed": card.fixed_day_id is not None,
                "needs_confirmation": bool(lesson.needs_confirmation),
                "placement": (
                    {
                        "day_id": placement.day_id,
                        "period_id": placement.period_id,
                        "room_id": placement.room_id,
                        "locked": placement.is_locked,
                    }
                    if placement
                    else None
                ),
            }
        )

    live_score, live_detail = score_of(db, version)

    return {
        "version": {
            "id": version.id,
            "number": version.number,
            "name": version.name,
            "status": version.status,
            "revision": version.revision,
            "score": live_score,
            "score_detail": live_detail,
            "published_at": version.published_at,
            "published_by": version.published_by,
        },
        "labels": {
            "institution": settings.institution_name if settings else "",
            "department": settings.department_name if settings else "",
            "semester": settings.semester_name if settings else "",
            "week_a": settings.week_a_label if settings else "Week A",
            "week_b": settings.week_b_label if settings else "Week B",
        },
        "days": [{"id": day.id, "name": day.name, "short_name": day.short_name} for day in days],
        "periods": [
            {
                "id": period.id,
                "number": period.number,
                "start": period.start_time.strftime("%H:%M"),
                "end": period.end_time.strftime("%H:%M"),
                "starts_block": period.starts_block,
                "break_after": period.break_after,
            }
            for period in periods
        ],
        "classes": class_views,
        "teachers": [
            {"id": teacher.id, "code": teacher.code, "name": teacher.name} for teacher in teachers
        ],
        "rooms": [
            {
                "id": room.id,
                "name": room.name,
                "kind": room.kind,
                "room_group_id": room.room_group_id,
            }
            for room in rooms
        ],
        "cards": card_views,
        # A draft is checked by the independent validator every time it is
        # read, so the screen never shows a clash the backend has not seen.
        "problems": problems_of(db, version),
    }
