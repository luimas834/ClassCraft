"""Lesson, card and fixed-slot API (IT-18)."""

from typing import Annotated, Any

from fastapi import APIRouter, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import errors
from app.audit import log_activity
from app.deps import CommitteeUser, DbSession
from app.models import (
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
    Room,
    RoomGroup,
    Teacher,
)
from app.pagination import Paging, paginate
from app.schemas.lesson import (
    CardOut,
    FixedCardIn,
    LessonAudienceOut,
    LessonIn,
    LessonOut,
    LessonTeacherOut,
)

router = APIRouter(tags=["lessons"])


def _find_lesson(db: Session, lesson_id: int) -> Lesson:
    lesson = db.get(Lesson, lesson_id)
    if lesson is None:
        raise errors.not_found("This lesson was not found.")
    return lesson


def _find_card(db: Session, card_id: int) -> Card:
    card = db.get(Card, card_id)
    if card is None:
        raise errors.not_found("This card was not found.")
    return card


def _block_start_periods(db: Session, length: int) -> list[int]:
    """Return period numbers that can start a block of this length under H2."""
    periods = db.scalars(select(Period).order_by(Period.number)).all()
    if length == 1:
        return [period.number for period in periods]

    allowed = []
    for index, period in enumerate(periods):
        if not period.starts_block or index + length > len(periods):
            continue

        block = periods[index : index + length]
        is_consecutive = all(
            block[offset + 1].number == block[offset].number + 1
            and not block[offset].break_after
            for offset in range(length - 1)
        )
        if is_consecutive:
            allowed.append(period.number)
    return allowed


def _validate(db: Session, body: LessonIn) -> None:
    """Validate references and the audience/room rules before writing anything."""
    if db.get(Course, body.course_id) is None:
        raise errors.validation_error({"course_id": "Choose a course."})
    if not body.audiences:
        raise errors.validation_error({"audiences": "Choose at least one class."})
    if body.length_periods > 1 and not _block_start_periods(
        db, body.length_periods
    ):
        message = f"The period grid has no block of {body.length_periods} periods."
        raise errors.validation_error({"length_periods": message})

    if len(set(body.teacher_ids)) != len(body.teacher_ids):
        raise errors.validation_error({"teacher_ids": "A teacher is listed twice."})
    if body.teacher_ids:
        teacher_ids = set(
            db.scalars(
                select(Teacher.id).where(Teacher.id.in_(body.teacher_ids))
            ).all()
        )
    else:
        teacher_ids = set()
    if teacher_ids != set(body.teacher_ids):
        raise errors.validation_error(
            {"teacher_ids": "Choose a teacher from the list."}
        )

    class_ids = {audience.class_id for audience in body.audiences}
    existing_class_ids = set(
        db.scalars(select(Klass.id).where(Klass.id.in_(class_ids))).all()
    )
    if existing_class_ids != class_ids:
        raise errors.validation_error(
            {"audiences": "Choose a class from the list."}
        )

    groups: dict[int, Group] = {}
    for index, audience in enumerate(body.audiences):
        if audience.group_id is None:
            continue
        group = db.get(Group, audience.group_id)
        division = db.get(Division, group.division_id) if group else None
        if group is None or division is None or division.class_id != audience.class_id:
            field = f"audiences.{index}.group_id"
            raise errors.validation_error({field: "Choose a group in this class."})
        groups[group.id] = group

    for index, left in enumerate(body.audiences):
        for other_index, right in enumerate(body.audiences[index + 1 :], start=index + 1):
            if left.class_id != right.class_id:
                continue
            if (
                left.group_id is None
                or right.group_id is None
                or left.group_id == right.group_id
            ):
                raise errors.validation_error(
                    {f"audiences.{other_index}.class_id": "This class is listed twice."}
                )
            if groups[left.group_id].division_id != groups[right.group_id].division_id:
                raise errors.validation_error(
                    {f"audiences.{other_index}.class_id": "This class is listed twice."}
                )

    if body.room_mode == "group":
        if body.room_group_id is None:
            raise errors.validation_error({"room_group_id": "Choose a room group."})
        if db.get(RoomGroup, body.room_group_id) is None:
            raise errors.validation_error({"room_group_id": "Choose a room group."})
        if body.fixed_room_id is not None:
            raise errors.validation_error(
                {"fixed_room_id": "Do not choose an exact room in group mode."}
            )
    elif body.room_mode == "fixed":
        if body.fixed_room_id is None or db.get(Room, body.fixed_room_id) is None:
            raise errors.validation_error({"fixed_room_id": "Choose a room."})
        if body.room_group_id is not None:
            raise errors.validation_error(
                {"room_group_id": "Do not choose a room group in exact room mode."}
            )
    elif body.room_group_id is not None or body.fixed_room_id is not None:
        raise errors.validation_error(
            {"room_mode": "No-room lessons cannot have a room or room group."}
        )


def _output(
    db: Session, lesson: Lesson, removed_placements: int = 0
) -> dict[str, Any]:
    """Build the nested lesson shape documented in Part 6.6."""
    course = db.get(Course, lesson.course_id)
    teacher_links = db.scalars(
        select(LessonTeacher)
        .where(LessonTeacher.lesson_id == lesson.id)
        .order_by(LessonTeacher.teacher_id)
    ).all()
    teachers = [db.get(Teacher, link.teacher_id) for link in teacher_links]

    audience_rows = db.scalars(
        select(LessonAudience)
        .where(LessonAudience.lesson_id == lesson.id)
        .order_by(LessonAudience.id)
    ).all()
    audiences = []
    for audience in audience_rows:
        klass = db.get(Klass, audience.class_id)
        group = db.get(Group, audience.group_id) if audience.group_id else None
        audiences.append(
            LessonAudienceOut(
                class_id=klass.id,
                class_code=klass.code,
                class_name=klass.name,
                group_id=group.id if group else None,
                group_name=group.name if group else None,
            )
        )

    cards = db.scalars(
        select(Card).where(Card.lesson_id == lesson.id).order_by(Card.ordinal)
    ).all()
    room_group = db.get(RoomGroup, lesson.room_group_id) if lesson.room_group_id else None
    fixed_room = db.get(Room, lesson.fixed_room_id) if lesson.fixed_room_id else None

    output = LessonOut(
        id=lesson.id,
        course={
            "id": course.id,
            "code": course.code,
            "title": course.title,
            "kind": course.kind,
            "colour": course.colour,
        },
        teacher_ids=[teacher.id for teacher in teachers],
        teachers=[
            LessonTeacherOut(id=teacher.id, code=teacher.code, name=teacher.name)
            for teacher in teachers
        ],
        audiences=audiences,
        length_periods=lesson.length_periods,
        per_week=lesson.per_week,
        week_pattern=lesson.week_pattern,
        room_mode=lesson.room_mode,
        room_group_id=lesson.room_group_id,
        room_group_name=room_group.name if room_group else None,
        fixed_room_id=lesson.fixed_room_id,
        fixed_room_name=fixed_room.name if fixed_room else None,
        allow_same_day=lesson.allow_same_day,
        note=lesson.note,
        needs_confirmation=lesson.needs_confirmation,
        cards=[
            CardOut(
                id=card.id,
                ordinal=card.ordinal,
                fixed_day_id=card.fixed_day_id,
                fixed_period_id=card.fixed_period_id,
                fixed_reason=card.fixed_reason,
            )
            for card in cards
        ],
        removed_placements=removed_placements,
    )
    return output.model_dump()


def _write_relations(db: Session, lesson: Lesson, body: LessonIn) -> None:
    """Replace teacher and audience links after all request checks have passed."""
    lesson.teachers.clear()
    lesson.audiences.clear()
    db.flush()

    lesson.teachers.extend(
        [
            LessonTeacher(teacher_id=teacher_id)
            for teacher_id in body.teacher_ids
        ]
    )
    lesson.audiences.extend(
        [
            LessonAudience(
                class_id=audience.class_id,
                group_id=audience.group_id,
            )
            for audience in body.audiences
        ]
    )


def _write_cards(db: Session, lesson: Lesson, target_count: int) -> None:
    """Keep existing ordinals, add new ones, or remove the highest ordinals."""
    cards = list(lesson.cards)
    if target_count < len(cards):
        del lesson.cards[target_count:]
    elif target_count > len(cards):
        for ordinal in range(len(cards) + 1, target_count + 1):
            lesson.cards.append(Card(ordinal=ordinal))


@router.get("/lessons", response_model=dict)
def list_lessons(
    db: DbSession,
    committee: CommitteeUser,
    paging: Paging,
    class_id: Annotated[int | None, Query()] = None,
    teacher_id: Annotated[int | None, Query()] = None,
    course_id: Annotated[int | None, Query()] = None,
    room_group_id: Annotated[int | None, Query()] = None,
    week_pattern: Annotated[str | None, Query()] = None,
    needs_confirmation: Annotated[bool | None, Query()] = None,
) -> dict:
    """Page lessons with the filters offered by the Lessons screen."""
    statement = select(Lesson).join(Course, Course.id == Lesson.course_id)
    if class_id is not None:
        statement = statement.join(LessonAudience).where(
            LessonAudience.class_id == class_id
        )
    if teacher_id is not None:
        statement = statement.join(LessonTeacher).where(
            LessonTeacher.teacher_id == teacher_id
        )
    if course_id is not None:
        statement = statement.where(Lesson.course_id == course_id)
    if room_group_id is not None:
        statement = statement.where(Lesson.room_group_id == room_group_id)
    if week_pattern is not None:
        statement = statement.where(Lesson.week_pattern == week_pattern)
    if needs_confirmation is not None:
        if needs_confirmation:
            statement = statement.where(Lesson.needs_confirmation.is_not(None))
        else:
            statement = statement.where(Lesson.needs_confirmation.is_(None))

    statement = statement.distinct().order_by(Lesson.id)
    page = paginate(
        db,
        statement,
        paging,
        sortable={
            "id": Lesson.id,
            "per_week": Lesson.per_week,
            "length_periods": Lesson.length_periods,
        },
        searchable=[Course.code, Course.title],
    )
    page["items"] = [_output(db, lesson) for lesson in page["items"]]
    return page


@router.get("/lessons/{lesson_id}")
def read_lesson(
    lesson_id: int, db: DbSession, committee: CommitteeUser
) -> dict:
    return _output(db, _find_lesson(db, lesson_id))


@router.post("/lessons", status_code=status.HTTP_201_CREATED)
def create_lesson(
    body: LessonIn, db: DbSession, committee: CommitteeUser
) -> dict:
    _validate(db, body)
    values = body.model_dump(exclude={"teacher_ids", "audiences"})
    lesson = Lesson(**values)
    db.add(lesson)
    db.flush()

    _write_relations(db, lesson, body)
    _write_cards(db, lesson, body.per_week)
    course = db.get(Course, lesson.course_id)
    log_activity(
        db,
        committee,
        "lesson.created",
        f"Added a lesson for {course.code}.",
        "lesson",
        lesson.id,
    )
    db.commit()
    return _output(db, lesson)


@router.put("/lessons/{lesson_id}")
def update_lesson(
    lesson_id: int,
    body: LessonIn,
    db: DbSession,
    committee: CommitteeUser,
) -> dict:
    lesson = _find_lesson(db, lesson_id)
    _validate(db, body)
    old_count = lesson.per_week

    values = body.model_dump(exclude={"teacher_ids", "audiences"})
    for field, value in values.items():
        setattr(lesson, field, value)

    _write_relations(db, lesson, body)
    _write_cards(db, lesson, body.per_week)
    log_activity(
        db,
        committee,
        "lesson.updated",
        f"Changed lesson {lesson.id}.",
        "lesson",
        lesson.id,
        {
            "old_per_week": old_count,
            "per_week": body.per_week,
            # Placements are introduced in IT-19; none exist in this iteration.
            "removed_placements": 0,
        },
    )
    db.commit()
    return _output(db, lesson, removed_placements=0)


@router.delete("/lessons/{lesson_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lesson(
    lesson_id: int, db: DbSession, committee: CommitteeUser
) -> None:
    lesson = _find_lesson(db, lesson_id)
    db.delete(lesson)
    log_activity(
        db,
        committee,
        "lesson.deleted",
        f"Removed lesson {lesson_id}.",
        "lesson",
        None,
    )
    db.commit()


@router.post("/lessons/{lesson_id}/confirm")
def confirm_lesson(
    lesson_id: int, db: DbSession, committee: CommitteeUser
) -> dict:
    lesson = _find_lesson(db, lesson_id)
    lesson.needs_confirmation = None
    log_activity(
        db,
        committee,
        "lesson.confirmed",
        f"Confirmed lesson {lesson.id}.",
        "lesson",
        lesson.id,
    )
    db.commit()
    return _output(db, lesson)


@router.put("/cards/{card_id}/fixed")
def fix_card(
    card_id: int,
    body: FixedCardIn,
    db: DbSession,
    committee: CommitteeUser,
) -> dict:
    card = _find_card(db, card_id)
    lesson = _find_lesson(db, card.lesson_id)
    day = db.get(Day, body.day_id)
    period = db.get(Period, body.period_id)

    if day is None or not day.is_active:
        raise errors.validation_error({"day_id": "Choose an active day."})
    if period is None:
        raise errors.validation_error({"period_id": "Choose a period."})
    allowed_starts = _block_start_periods(db, lesson.length_periods)
    if period.number not in allowed_starts:
        allowed = ", ".join(str(number) for number in allowed_starts)
        message = (
            f"A {lesson.length_periods}-period lesson can start only at "
            f"period {allowed}."
        )
        raise errors.validation_error({"period_id": message})

    card.fixed_day_id = body.day_id
    card.fixed_period_id = body.period_id
    card.fixed_reason = body.reason
    log_activity(
        db,
        committee,
        "card.fixed",
        f"Fixed card {card.id} to {day.name}, period {period.number}.",
        "card",
        card.id,
    )
    db.commit()
    return {
        "id": card.id,
        "ordinal": card.ordinal,
        "fixed_day_id": card.fixed_day_id,
        "fixed_period_id": card.fixed_period_id,
        "fixed_reason": card.fixed_reason,
    }


@router.delete("/cards/{card_id}/fixed")
def unfix_card(
    card_id: int, db: DbSession, committee: CommitteeUser
) -> dict:
    card = _find_card(db, card_id)
    card.fixed_day_id = None
    card.fixed_period_id = None
    card.fixed_reason = None
    log_activity(
        db,
        committee,
        "card.unfixed",
        f"Removed fixed slot from card {card.id}.",
        "card",
        card.id,
    )
    db.commit()
    return {
        "id": card.id,
        "ordinal": card.ordinal,
        "fixed_day_id": None,
        "fixed_period_id": None,
        "fixed_reason": None,
    }
