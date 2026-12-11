"""Turns database rows into a solver Problem, and a solver answer back into rows.

The solver package knows nothing about SQLAlchemy and the tables know nothing
about the solver, so this module is the one place where the two shapes meet.

Every id in the Problem is a database id written as text. The one exception is
a period, which carries its *number*: the solver counts periods to work out
which ones a two-period lesson covers, so they have to run 1, 2, 3 and not
jump the way primary keys do.
"""

from collections import defaultdict

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.audit import log_activity
from app.models import (
    Card,
    ConstraintSetting,
    Course,
    Day,
    Klass,
    Lesson,
    LessonAudience,
    LessonTeacher,
    Period,
    Placement,
    Room,
    RoomGroup,
    RoutineVersion,
    Teacher,
    TimeOff,
    User,
)
from app.models.job import GenerationJob
from solver import problem as solver_problem
from solver.solve import SolveResult
from solver.validator import score, validate

# How the one settings row and the rule rows name the same thing.
_WEEKS_OF_PATTERN = {"all": ("A", "B"), "A": ("A",), "B": ("B",)}


def _rule_settings(db: Session) -> solver_problem.Settings:
    """Read the switchable rules and the preference weights from the table."""
    rows = {row.code: row for row in db.scalars(select(ConstraintSetting)).all()}

    def switched_on(code: str, fallback: bool) -> bool:
        row = rows.get(code)
        return fallback if row is None else row.enabled

    def weight(code: str, fallback: int) -> int:
        row = rows.get(code)
        return fallback if row is None or row.weight is None else row.weight

    s4 = rows.get("S4")
    return solver_problem.Settings(
        h8=switched_on("H8", True),
        h9=switched_on("H9", True),
        h10=switched_on("H10", True),
        h12=switched_on("H12", False),
        s1_weight=weight("S1", 3),
        s2_weight=weight("S2", 2),
        s3_weight=weight("S3", 1),
        s4_weight=weight("S4", 2),
        max_consecutive=(s4.params or {}).get("max_consecutive", 3) if s4 else 3,
    )


def settings_from_snapshot(snapshot: dict | None) -> solver_problem.Settings:
    """Rebuild the solver settings captured when a job was created."""
    values = snapshot or {}

    def switched_on(code: str, fallback: bool) -> bool:
        return bool(values.get(code, {}).get("enabled", fallback))

    def weight(code: str, fallback: int) -> int:
        value = values.get(code, {}).get("weight")
        return fallback if value is None else int(value)

    s4_params = values.get("S4", {}).get("params") or {}

    return solver_problem.Settings(
        h8=switched_on("H8", True),
        h9=switched_on("H9", True),
        h10=switched_on("H10", True),
        h12=switched_on("H12", False),
        s1_weight=weight("S1", 3),
        s2_weight=weight("S2", 2),
        s3_weight=weight("S3", 1),
        s4_weight=weight("S4", 2),
        max_consecutive=int(s4_params.get("max_consecutive", 3)),
    )


def _period_numbers(db: Session) -> dict[int, int]:
    """The number of each period, found by its database id."""
    return {period.id: period.number for period in db.scalars(select(Period)).all()}


def _classes(db: Session) -> tuple[solver_problem.StudentClass, ...]:
    """The classes with the divisions and groups rule H5 needs."""
    rows = db.scalars(select(Klass).order_by(Klass.sort_order, Klass.id)).all()
    return tuple(
        solver_problem.StudentClass(
            id=str(klass.id),
            name=klass.name,
            kind=klass.kind,
            divisions=tuple(
                solver_problem.Division(
                    id=str(division.id),
                    groups=tuple(
                        solver_problem.Group(id=str(group.id), name=group.name, size=group.size)
                        for group in division.groups
                    ),
                )
                for division in klass.divisions
            ),
            size=klass.size,
        )
        for klass in rows
    )


def _lesson_people(db: Session) -> tuple[dict[int, list[str]], dict[int, list[LessonAudience]]]:
    """Who teaches each lesson, and which classes and groups attend it."""
    teachers: dict[int, list[str]] = defaultdict(list)
    for row in db.scalars(
        select(LessonTeacher).order_by(LessonTeacher.lesson_id, LessonTeacher.teacher_id)
    ).all():
        teachers[row.lesson_id].append(str(row.teacher_id))

    audiences: dict[int, list[LessonAudience]] = defaultdict(list)
    for row in db.scalars(
        select(LessonAudience).order_by(LessonAudience.lesson_id, LessonAudience.id)
    ).all():
        audiences[row.lesson_id].append(row)

    return teachers, audiences


def _locks(db: Session, numbers: dict[int, int], version_id: int | None) -> dict[str, tuple]:
    """Where each locked card of a draft is pinned, by card id.

    Generating from a draft keeps its locked cards exactly where they are, so
    the committee can settle part of a routine by hand and let the solver work
    around it.
    """
    if version_id is None:
        return {}

    rows = db.scalars(
        select(Placement)
        .where(Placement.version_id == version_id, Placement.is_locked.is_(True))
        .order_by(Placement.card_id)
    ).all()

    return {
        str(row.card_id): (
            str(row.day_id),
            numbers[row.period_id],
            str(row.room_id) if row.room_id is not None else None,
        )
        for row in rows
    }


def _cards(
    db: Session,
    numbers: dict[int, int],
    locks: dict[str, tuple] | None = None,
) -> tuple[solver_problem.Card, ...]:
    """One solver card per card row, carrying everything its lesson says."""
    pinned = locks or {}
    rows = db.execute(
        select(Card, Lesson, Course)
        .join(Lesson, Card.lesson_id == Lesson.id)
        .join(Course, Lesson.course_id == Course.id)
        .order_by(Card.id)
    ).all()
    teachers, audiences = _lesson_people(db)

    cards: list[solver_problem.Card] = []
    for card, lesson, course in rows:
        fixed = card.fixed_day_id is not None and card.fixed_period_id is not None
        lock_day, lock_period, lock_room = pinned.get(str(card.id), (None, None, None))
        cards.append(
            solver_problem.Card(
                id=str(card.id),
                course=str(lesson.course_id),
                course_code=course.code,
                lesson=str(lesson.id),
                length_periods=lesson.length_periods,
                weeks=_WEEKS_OF_PATTERN.get(lesson.week_pattern, ("A", "B")),
                teachers=tuple(teachers[lesson.id]),
                audiences=tuple(
                    solver_problem.Audience(
                        class_id=str(audience.class_id),
                        group_id=str(audience.group_id) if audience.group_id else None,
                    )
                    for audience in audiences[lesson.id]
                ),
                room_group=(str(lesson.room_group_id) if lesson.room_mode == "group" else None),
                exact_room=(str(lesson.fixed_room_id) if lesson.room_mode == "fixed" else None),
                allow_same_day=lesson.allow_same_day,
                fixed_day=str(card.fixed_day_id) if fixed else None,
                fixed_period=numbers[card.fixed_period_id] if fixed else None,
                lock_day=lock_day,
                lock_period=lock_period,
                lock_room=lock_room,
                # Check data reads this note to count the unsure lessons.
                notes=("needs_confirmation",) if lesson.needs_confirmation else (),
            )
        )
    return tuple(cards)


def _time_off(db: Session, numbers: dict[int, int]) -> tuple[solver_problem.TimeOff, ...]:
    """Every unavailable and preferred cell, whoever it belongs to."""
    rows = db.scalars(select(TimeOff).order_by(TimeOff.id)).all()

    entries: list[solver_problem.TimeOff] = []
    for row in rows:
        if row.teacher_id is not None:
            owner, owner_id = "teacher", row.teacher_id
        elif row.room_id is not None:
            owner, owner_id = "room", row.room_id
        else:
            owner, owner_id = "class", row.class_id

        entries.append(
            solver_problem.TimeOff(
                entity_type=owner,
                entity_id=str(owner_id),
                day=str(row.day_id),
                period=numbers[row.period_id],
                preferred=row.status == "preferred",
            )
        )
    return tuple(entries)


def build_problem(
    db: Session,
    settings: solver_problem.Settings | None = None,
    base_version_id: int | None = None,
) -> solver_problem.Problem:
    """Read the tables and build the one object the solver understands.

    With `base_version_id` the locked cards of that draft are carried along,
    so the next generation has to leave them where they are.
    """
    days = db.scalars(select(Day).order_by(Day.sort_order)).all()
    periods = db.scalars(select(Period).order_by(Period.number)).all()
    teachers = db.scalars(select(Teacher).order_by(Teacher.id)).all()
    rooms = db.scalars(select(Room).order_by(Room.id)).all()
    groups = db.scalars(select(RoomGroup).order_by(RoomGroup.id)).all()

    in_group: dict[int, list[str]] = defaultdict(list)
    for room in rooms:
        if room.room_group_id is not None:
            in_group[room.room_group_id].append(str(room.id))

    numbers = {period.id: period.number for period in periods}

    return solver_problem.Problem(
        days=tuple(
            solver_problem.Day(id=str(day.id), active=day.is_active, name=day.name) for day in days
        ),
        periods=tuple(
            solver_problem.Period(
                id=period.number,
                start=period.start_time.strftime("%H:%M"),
                end=period.end_time.strftime("%H:%M"),
                starts_block=period.starts_block,
                break_after=period.break_after,
            )
            for period in periods
        ),
        teachers=tuple(
            solver_problem.Teacher(
                id=str(teacher.id),
                name=teacher.name,
                printed_as=teacher.code,
                tag=teacher.tag,
                external=teacher.is_external,
                placeholder=teacher.is_placeholder,
            )
            for teacher in teachers
        ),
        rooms=tuple(
            solver_problem.Room(
                id=str(room.id),
                type=room.kind,
                pool=str(room.room_group_id) if room.room_group_id else None,
                capacity=room.capacity,
                active=room.is_active,
                name=room.name,
            )
            for room in rooms
        ),
        room_groups=tuple(
            solver_problem.RoomGroup(
                id=str(group.id),
                rooms=tuple(in_group[group.id]),
                name=group.name,
            )
            for group in groups
        ),
        classes=_classes(db),
        cards=_cards(db, numbers, _locks(db, numbers, base_version_id)),
        time_off=_time_off(db, numbers),
        settings=settings if settings is not None else _rule_settings(db),
    )


def placements_of(db: Session, version_id: int) -> list[solver_problem.Placement]:
    """The placements of one version, in the shape the validator reads."""
    numbers = _period_numbers(db)
    rows = db.scalars(
        select(Placement).where(Placement.version_id == version_id).order_by(Placement.card_id)
    ).all()

    return [
        solver_problem.Placement(
            card_id=str(row.card_id),
            day=str(row.day_id),
            start_period=numbers[row.period_id],
            room=str(row.room_id) if row.room_id is not None else None,
        )
        for row in rows
    ]


def save_result(
    db: Session,
    result: SolveResult,
    job: GenerationJob | None = None,
    user: User | None = None,
) -> RoutineVersion:
    """Write a solver answer as a new draft version with one row per card."""
    period_ids = {number: period_id for period_id, number in _period_numbers(db).items()}

    # The number is taken first, so the name can say it without a second write.
    number = db.scalar(text("select nextval('routine_version_number_seq')"))
    version = RoutineVersion(
        number=number,
        name=f"Routine v{number}",
        status="draft",
        source="generated",
        job_id=job.id if job is not None else None,
        created_by=user.id if user is not None else None,
        # Empty when no preference was switched on: the routine is valid, and
        # nobody asked how pleasant it is.
        score=result.score,
        score_detail=result.score_detail or None,
    )
    db.add(version)
    db.flush()

    db.add_all(
        [
            Placement(
                version_id=version.id,
                card_id=int(placement.card_id),
                day_id=int(placement.day),
                period_id=period_ids[placement.start_period],
                room_id=int(placement.room) if placement.room is not None else None,
            )
            for placement in result.placements
        ]
    )

    log_activity(
        db,
        user,
        "routine.generated",
        f"Generated {version.name} with {len(result.placements)} placed cards "
        f"({result.outcome}).",
        "routine",
        version.id,
    )
    db.flush()
    return version


def problems_of(db: Session, version: RoutineVersion) -> list[dict]:
    """The broken rules of a draft, as sentences the screens can show.

    A published or archived version is read from its snapshot and is never
    checked again, because the data it was built from may have moved on.
    """
    if version.status != "draft":
        return []
    return problems_against_today(db, version.id)


def problems_against_today(db: Session, version_id: int) -> list[dict]:
    """Which rules this version's placements break against the data as it is.

    The dashboard asks this about the *published* routine, to notice that a
    teacher who went on leave last week has made the published week wrong.
    """
    problem = build_problem(db)
    broken = validate(problem, placements_of(db, version_id), problem.settings)

    return [
        {
            "rule": item.rule,
            "card_ids": [int(card_id) for card_id in item.card_ids],
            "day_id": int(item.day) if item.day is not None else None,
            "period": item.period,
            "text": item.text,
        }
        for item in broken
    ]


def unplaced_count(db: Session, version_id: int) -> int:
    """How many cards this version has not given a slot to."""
    total = db.scalar(select(func.count(Card.id))) or 0
    placed = (
        db.scalar(select(func.count(Placement.id)).where(Placement.version_id == version_id)) or 0
    )
    return max(0, total - placed)


def score_of(db: Session, version: RoutineVersion) -> tuple[int | None, dict | None]:
    """The preference score of one version, worked out again if it was cleared.

    A routine the solver made carries the score it was given. Editing a card
    by hand clears it, because the number no longer describes what is on the
    grid; the validator works it out again here, so the screens always show a
    score that matches the routine in front of them.
    """
    if version.score is not None:
        return version.score, version.score_detail
    if version.status != "draft":
        return None, None

    problem = build_problem(db)
    measured = score(problem, placements_of(db, version.id), problem.settings)
    if not measured.detail:
        return None, None
    return measured.total, measured.detail
