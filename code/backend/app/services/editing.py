"""Changing a draft routine one card at a time.

The editor in the browser never decides for itself whether a move is allowed.
It asks here, and the answer comes from the same validator the solver and
Check data use, so the three can never drift apart.

Two things guard every write. A routine must be a draft, because a published
routine is what students are reading. And every write carries the revision
the browser last saw: if somebody else changed the draft in between, the write
is refused instead of quietly overwriting their work.
"""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import errors
from app.models import Card, Day, LessonAudience, LessonTeacher, Period, Placement, RoutineVersion
from app.services.problem_builder import build_problem, placements_of, problems_against_today
from solver import validator
from solver.problem import Problem

# The problem of one draft, kept so that dragging a card around does not read
# the whole department out of the database on every hover. The revision is
# part of the key, so any edit throws the old copy away.
_CACHE: dict[tuple[int, int], Problem] = {}
_CACHE_LIMIT = 4


@dataclass(frozen=True)
class Written:
    """What a write changed, in the shape the endpoints answer with."""

    revision: int
    placement: dict | None = None
    problems: list[dict] | None = None
    changed: int = 0


def draft_for_editing(db: Session, version_id: int) -> RoutineVersion:
    """The version, if it exists and may still be changed."""
    version = db.get(RoutineVersion, version_id)
    if version is None:
        raise errors.not_found("This routine was not found.")
    if version.status != "draft":
        raise errors.conflict(
            "Only a draft can be changed. Copy this routine to edit it.",
            code="not_draft",
        )
    return version


def check_revision(version: RoutineVersion, revision: int) -> None:
    """Refuse a write that was made against an older state of the draft."""
    if version.revision != revision:
        raise errors.conflict(
            "Somebody else changed this routine. It has been reloaded.",
            code="stale_revision",
        )


def problem_of(db: Session, version: RoutineVersion) -> Problem:
    """The solver's view of the data behind one draft, cached per revision."""
    key = (version.id, version.revision)
    found = _CACHE.get(key)
    if found is not None:
        return found

    built = build_problem(db)
    # Only a couple of drafts are ever edited at once, and an entry is dead as
    # soon as the draft moves on, so a small cache needs no cleverness.
    if len(_CACHE) >= _CACHE_LIMIT:
        _CACHE.clear()
    _CACHE[key] = built
    return built


def forget(version_id: int) -> None:
    """Drop every cached copy of one draft, whatever revision it was at."""
    for key in [key for key in _CACHE if key[0] == version_id]:
        del _CACHE[key]


def options_for(db: Session, version: RoutineVersion, card_id: int) -> dict:
    """Every slot of the grid labelled free, clash or blocked for one card."""
    problem = problem_of(db, version)
    if db.get(Card, card_id) is None:
        raise errors.not_found("This card was not found.")

    numbers = _period_ids(db)
    try:
        slots = validator.move_options(
            problem,
            placements_of(db, version.id),
            str(card_id),
            problem.settings,
        )
    except KeyError as missing:
        raise errors.not_found("This card is not part of the routine.") from missing

    return {
        "slots": [
            {
                "day_id": int(slot.day),
                "period_id": numbers[slot.period],
                "state": slot.state,
                "reasons": [
                    {
                        "rule": reason["rule"],
                        "text": reason["text"],
                        "other_card_id": (
                            int(reason["other_card_id"])
                            if reason["other_card_id"] is not None
                            else None
                        ),
                    }
                    for reason in slot.reasons
                ],
                "free_room_ids": [int(room) for room in slot.free_room_ids],
            }
            for slot in slots
        ]
    }


def move(
    db: Session,
    version: RoutineVersion,
    card_id: int,
    day_id: int,
    period_id: int,
    room_id: int | None,
    force: bool,
) -> Written:
    """Put one card in one slot, refusing a clash unless it is forced."""
    card = db.get(Card, card_id)
    if card is None:
        raise errors.not_found("This card was not found.")
    if db.get(Day, day_id) is None or db.get(Period, period_id) is None:
        raise errors.not_found("That slot is not in the period grid.")

    problem = problem_of(db, version)
    numbers = _period_numbers(db)
    slot = _slot_for(db, version, card_id, day_id, period_id)

    if slot.state == "blocked":
        raise errors.AppError(
            422,
            "blocked",
            "This lesson cannot sit in that slot.",
            extra={"reasons": list(slot.reasons)},
        )
    if slot.state == "clash" and not force:
        raise errors.AppError(
            409,
            "clash",
            "Moving the lesson here would clash.",
            extra={"reasons": list(slot.reasons)},
        )

    chosen = _room_for(db, version, card_id, slot, room_id)
    placement = _placement_row(db, version.id, card_id)
    if placement is None:
        placement = Placement(version_id=version.id, card_id=card_id)
        db.add(placement)
    placement.day_id = day_id
    placement.period_id = period_id
    placement.room_id = chosen

    _touch(db, version)
    del problem, numbers
    return Written(
        revision=version.revision,
        placement=_placement_output(placement),
        problems=problems_against_today(db, version.id),
    )


def unplace(db: Session, version: RoutineVersion, card_id: int) -> Written:
    """Take one card off the grid, unless it is locked where it is."""
    placement = _placement_row(db, version.id, card_id)
    if placement is None:
        raise errors.not_found("This card is not placed in this routine.")
    if placement.is_locked:
        raise errors.conflict(
            "This lesson is locked. Unlock it before moving it.",
            code="locked",
        )

    db.delete(placement)
    _touch(db, version)
    return Written(
        revision=version.revision,
        problems=problems_against_today(db, version.id),
    )


def set_lock(db: Session, version: RoutineVersion, card_id: int, locked: bool) -> Written:
    """Pin one card where it is, or let it move again."""
    placement = _placement_row(db, version.id, card_id)
    if placement is None:
        raise errors.not_found("This card is not placed in this routine.")

    placement.is_locked = locked
    # A lock changes nothing about the routine itself, only about what the
    # next generation may touch, so the source and the score stay as they are.
    _bump(db, version)
    return Written(revision=version.revision, placement=_placement_output(placement))


def set_lock_on_many(
    db: Session,
    version: RoutineVersion,
    locked: bool,
    class_id: int | None = None,
    teacher_id: int | None = None,
) -> Written:
    """Lock or unlock every card, or every card of one class or teacher."""
    rows = db.scalars(select(Placement).where(Placement.version_id == version.id)).all()
    wanted = _cards_of(db, class_id, teacher_id)

    changed = 0
    for placement in rows:
        if wanted is not None and placement.card_id not in wanted:
            continue
        if placement.is_locked == locked:
            continue
        placement.is_locked = locked
        changed += 1

    _bump(db, version)
    return Written(revision=version.revision, changed=changed)


# --- the small questions the writes above ask ------------------------------


def _slot_for(
    db: Session,
    version: RoutineVersion,
    card_id: int,
    day_id: int,
    period_id: int,
) -> validator.SlotOption:
    """The editor's verdict on one slot, read out of the full list."""
    problem = problem_of(db, version)
    numbers = _period_numbers(db)
    slots = validator.move_options(
        problem,
        placements_of(db, version.id),
        str(card_id),
        problem.settings,
    )
    number = numbers.get(period_id)
    for slot in slots:
        if slot.day == str(day_id) and slot.period == number:
            return slot
    # A day that is switched off has no slots at all in the answer above.
    return validator.SlotOption(str(day_id), number or 0, "blocked")


def _room_for(
    db: Session,
    version: RoutineVersion,
    card_id: int,
    slot: validator.SlotOption,
    asked_for: int | None,
) -> int | None:
    """Which room the card lands in when the browser did not name one.

    Keeping the room it already has is the least surprising choice; otherwise
    the first free room of its group is taken, in the order the data lists it.
    """
    if asked_for is not None:
        return asked_for

    free = [int(room) for room in slot.free_room_ids]
    if not free:
        return None

    current = _placement_row(db, version.id, card_id)
    if current is not None and current.room_id in free:
        return current.room_id
    return free[0]


def _placement_row(db: Session, version_id: int, card_id: int) -> Placement | None:
    """The row that places one card in one version, if there is one."""
    return db.scalars(
        select(Placement).where(
            Placement.version_id == version_id,
            Placement.card_id == card_id,
        )
    ).first()


def _placement_output(placement: Placement) -> dict:
    """One placement in the shape the grid reads."""
    return {
        "card_id": placement.card_id,
        "day_id": placement.day_id,
        "period_id": placement.period_id,
        "room_id": placement.room_id,
        "is_locked": placement.is_locked,
    }


def _touch(db: Session, version: RoutineVersion) -> None:
    """Record that a person changed this routine by hand.

    A routine the solver made stops being a generated one as soon as somebody
    moves a card in it, and its score no longer describes what is on the grid.
    The score is worked out again when the routine is read.
    """
    if version.source == "generated":
        version.source = "manual"
    version.score = None
    version.score_detail = None
    _bump(db, version)


def _bump(db: Session, version: RoutineVersion) -> None:
    """Move the draft on by one revision and forget what was cached about it."""
    version.revision += 1
    db.flush()
    forget(version.id)


def _period_numbers(db: Session) -> dict[int, int]:
    """The period number of each period row."""
    return {row.id: row.number for row in db.scalars(select(Period)).all()}


def _period_ids(db: Session) -> dict[int, int]:
    """The period row of each period number, for answering in ids."""
    return {row.number: row.id for row in db.scalars(select(Period)).all()}


def _cards_of(db: Session, class_id: int | None, teacher_id: int | None) -> set[int] | None:
    """The cards of one class or one teacher, or None for every card."""
    if class_id is None and teacher_id is None:
        return None

    # Both tables hang off the lesson, and a card knows which lesson it came
    # from, so neither needs the lesson table itself.
    query = select(Card.id)
    if class_id is not None:
        query = query.join(LessonAudience, LessonAudience.lesson_id == Card.lesson_id).where(
            LessonAudience.class_id == class_id
        )
    if teacher_id is not None:
        query = query.join(LessonTeacher, LessonTeacher.lesson_id == Card.lesson_id).where(
            LessonTeacher.teacher_id == teacher_id
        )
    return set(db.scalars(query).all())
