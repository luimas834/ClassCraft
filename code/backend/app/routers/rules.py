"""The rules the committee can read and change (Part 6.8, SCR-19).

The titles and descriptions live in this file as plain sentences, not in the
database: they are wording, not data, and a migration is the wrong place to
change a sentence. The table stores only what the committee decided — whether
a rule is on, how much a preference counts, and its parameters.
"""

from typing import Any

from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import errors
from app.audit import log_activity
from app.deps import CommitteeUser, DbSession
from app.models import Card, ConstraintSetting, Day, Klass, Lesson, Period, Room, TimeOff
from app.schemas.rule import RulePatch

router = APIRouter(tags=["rules"])

# The eight rules nobody can switch off, with the sentence SCR-19 shows when
# the "Basic rules" list is opened.
CORE_RULES: tuple[tuple[str, str, str], ...] = (
    ("H1", "Every lesson is placed", "Each card gets exactly one day, period and room."),
    (
        "H2",
        "Long lessons stay inside one block",
        "A lesson of two or more periods starts a block and never runs across a break.",
    ),
    ("H3", "A teacher takes one lesson at a time", "No teacher is in two places in one period."),
    ("H4", "A room holds one lesson at a time", "No room has two lessons in one period."),
    (
        "H5",
        "A group attends one lesson at a time",
        "Two lessons of one class may share a period only when they are for different "
        "groups of the same division.",
    ),
    (
        "H6",
        "A lesson uses a room it is allowed in",
        "A lesson with an exact room keeps it; others use a room of their room group.",
    ),
    ("H7", "A fixed lesson keeps its slot", "A card fixed to a day and period never moves."),
    (
        "H11",
        "Locked cards stay where they are",
        "When a generation starts from a draft, its locked cards do not move.",
    ),
)

# The four rules SCR-19 lists under "Rules you can switch".
SWITCH_RULES: dict[str, tuple[str, str]] = {
    "H8": (
        "Teachers teach only when they are available",
        "A lesson is placed only in a period its teachers are free in.",
    ),
    "H9": (
        "The same course is not held twice on one day for a class",
        "Two lessons of one course for the same students land on different days.",
    ),
    "H10": (
        "Rooms and classes are not used during their time off",
        "A reserved room or a blocked class period stays empty.",
    ),
    "H12": (
        "The room is big enough for the class",
        "A lesson is placed only in a room that seats its students. "
        "Lessons with a missing size are not restricted.",
    ),
}

# The four preferences, with the slider label SCR-19 prints.
PREFERENCE_RULES: dict[str, tuple[str, str]] = {
    "S1": (
        "Students have few idle gaps",
        "A free period between two lessons on one day costs one point.",
    ),
    "S2": (
        "Teachers teach at preferred times",
        "A period taught outside a teacher's preferred slots costs one point.",
    ),
    "S3": (
        "Classes are spread over the week",
        "The difference between a class's busiest and quietest day costs that many points.",
    ),
    "S4": (
        "Teachers do not teach too long in a row",
        "Teaching more than the allowed number of periods in a row costs one point.",
    ),
}

# The card column holds a short word; SCR-19 prints a sentence.
FIXED_REASONS = {
    "external": "Decided outside the department.",
    "committee": "Fixed by the routine committee.",
}

# What a fresh database holds, so Reset can put everything back.
DEFAULTS: dict[str, dict[str, Any]] = {
    "H8": {"enabled": True, "weight": None, "params": {}},
    "H9": {"enabled": True, "weight": None, "params": {}},
    "H10": {"enabled": True, "weight": None, "params": {}},
    "H12": {"enabled": False, "weight": None, "params": {}},
    "S1": {"enabled": True, "weight": 3, "params": {}},
    "S2": {"enabled": True, "weight": 2, "params": {}},
    "S3": {"enabled": True, "weight": 1, "params": {}},
    "S4": {"enabled": True, "weight": 2, "params": {"max_consecutive": 3}},
}


def _rows_by_code(db: Session) -> dict[str, Any]:
    return {row.code: row for row in db.scalars(select(ConstraintSetting)).all()}


def _specific_rules(db: Session) -> list[dict[str, Any]]:
    """The rules that come from the data itself, not from a switch.

    A card fixed to a slot and a reserved room are both rules, but they were
    written as data. SCR-19 lists them so the committee can see every rule in
    one place and open the screen that made it.
    """
    found: list[dict[str, Any]] = []

    day_names = {day.id: day.name for day in db.scalars(select(Day)).all()}
    period_numbers = {period.id: period.number for period in db.scalars(select(Period)).all()}

    fixed_cards = db.execute(
        select(Card, Lesson)
        .join(Lesson, Card.lesson_id == Lesson.id)
        .where(Card.fixed_day_id.is_not(None))
    ).all()

    for card, lesson in fixed_cards:
        day = day_names.get(card.fixed_day_id, "")
        period = period_numbers.get(card.fixed_period_id, "")
        found.append(
            {
                "type": "fixed_card",
                "label": f"A lesson is fixed on {day}, period {period}",
                "detail": FIXED_REASONS.get(card.fixed_reason, "Fixed to this slot."),
                "route": f"/app/data/lessons?lesson={lesson.id}",
            }
        )

    for room in db.scalars(select(Room)).all():
        taken = db.scalars(select(TimeOff).where(TimeOff.room_id == room.id)).all()
        if taken:
            found.append(
                {
                    "type": "room_time_off",
                    "label": f"{room.name} is reserved for {len(taken)} periods",
                    "detail": next((row.reason for row in taken if row.reason), "Reserved."),
                    "route": f"/app/data/time-off?room={room.id}",
                }
            )

    for klass in db.scalars(select(Klass)).all():
        blocked = db.scalars(select(TimeOff).where(TimeOff.class_id == klass.id)).all()
        if blocked:
            found.append(
                {
                    "type": "class_time_off",
                    "label": f"{klass.code} has {len(blocked)} blocked periods",
                    "detail": next((row.reason for row in blocked if row.reason), "Blocked."),
                    "route": f"/app/data/time-off?class={klass.id}",
                }
            )

    return found


@router.get("/rules")
def list_rules(db: DbSession, committee: CommitteeUser) -> dict:
    """Every rule: the fixed ones, the switches, the preferences and the data."""
    rows = _rows_by_code(db)

    return {
        "core": [
            {"code": code, "title": title, "description": description}
            for code, title, description in CORE_RULES
        ],
        "switches": [
            {
                "code": code,
                "title": title,
                "description": description,
                "enabled": rows[code].enabled if code in rows else DEFAULTS[code]["enabled"],
            }
            for code, (title, description) in SWITCH_RULES.items()
        ],
        "preferences": [
            {
                "code": code,
                "title": title,
                "description": description,
                "enabled": rows[code].enabled if code in rows else DEFAULTS[code]["enabled"],
                "weight": rows[code].weight if code in rows else DEFAULTS[code]["weight"],
                "params": (rows[code].params or {}) if code in rows else DEFAULTS[code]["params"],
            }
            for code, (title, description) in PREFERENCE_RULES.items()
        ],
        "specific": _specific_rules(db),
    }


@router.patch("/rules/{code}")
def update_rule(
    code: str,
    body: RulePatch,
    db: DbSession,
    committee: CommitteeUser,
) -> dict:
    """Switch a rule, change a weight, or set a parameter."""
    code = code.upper()

    if any(core == code for core, _title, _description in CORE_RULES):
        raise errors.validation_error({"code": "This rule is always on and cannot be changed."})

    row = db.get(ConstraintSetting, code)
    if row is None:
        raise errors.not_found("This rule was not found.")

    values = body.model_dump(exclude_unset=True)

    if "weight" in values and row.kind != "soft":
        raise errors.validation_error({"weight": "Only a preference has a weight."})

    for field, value in values.items():
        if field == "params":
            # Keep the parts of params the caller did not mention.
            setattr(row, field, {**(row.params or {}), **value})
        else:
            setattr(row, field, value)

    row.updated_by = committee.id
    log_activity(db, committee, "rule.updated", f"Changed rule {code}.", "rule", None)
    db.commit()
    db.refresh(row)

    return {
        "code": row.code,
        "enabled": row.enabled,
        "weight": row.weight,
        "params": row.params or {},
    }


@router.post("/rules/reset")
def reset_rules(db: DbSession, committee: CommitteeUser) -> dict:
    """Put every switch, weight and parameter back to how it started."""
    rows = _rows_by_code(db)

    for code, default in DEFAULTS.items():
        row = rows.get(code)
        if row is None:
            continue
        row.enabled = default["enabled"]
        row.weight = default["weight"]
        row.params = dict(default["params"])
        row.updated_by = committee.id

    log_activity(db, committee, "rule.reset", "Put all rules back to their defaults.", "rule", None)
    db.commit()

    return list_rules(db, committee)
