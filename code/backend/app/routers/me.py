"""What a teacher account may do: read its own routine and say when it can teach.

Three endpoints, and all three take the teacher's identity from the signed-in
account rather than from the request. There is no teacher id to pass, so one
teacher cannot reach another teacher's routine or availability however the
request is written.

The committee decides when availability may be submitted by opening a window,
optionally with a deadline. Outside it these endpoints still read, but they no
longer write.
"""

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import errors
from app.audit import log_activity
from app.config import settings as config
from app.deps import DbSession, TeacherUser
from app.models import SETTINGS_ID, AppSettings, Day, Period, Teacher, TimeOff, User
from app.schemas.time_off import TimeOffReplaceIn
from app.services.publish import published_version

router = APIRouter(prefix="/me", tags=["teacher"])


def _my_teacher(db: Session, user: User) -> Teacher:
    """The teacher record this account belongs to.

    A teacher account cannot exist without one — the users table refuses it —
    so this only fails if the teacher row was removed underneath the account.
    """
    teacher = db.get(Teacher, user.teacher_id) if user.teacher_id else None
    if teacher is None:
        raise errors.not_found("This account is not linked to a teacher.")
    return teacher


def _today() -> date:
    """Today where the department is, not where the server happens to run.

    A deadline is a date the committee wrote down, so it has to end at
    midnight in their own time zone and not in the server's.
    """
    return datetime.now(ZoneInfo(config.app_timezone)).date()


def _window(db: Session) -> tuple[bool, date | None]:
    """Whether availability may be submitted now, and the deadline if there is one."""
    settings = db.get(AppSettings, SETTINGS_ID)
    if settings is None:
        return False, None

    deadline = settings.availability_deadline
    if not settings.availability_window_open:
        return False, deadline
    # A deadline closes the window at the end of that day.
    if deadline is not None and _today() > deadline:
        return False, deadline
    return True, deadline


def _cells(db: Session, teacher_id: int) -> list[dict]:
    """The saved cells of one teacher, in the order the grid draws them."""
    rows = db.scalars(
        select(TimeOff)
        .join(Day, Day.id == TimeOff.day_id)
        .join(Period, Period.id == TimeOff.period_id)
        .where(TimeOff.teacher_id == teacher_id)
        .order_by(Day.sort_order, Period.number)
    ).all()
    return [
        {
            "day_id": row.day_id,
            "period_id": row.period_id,
            "status": row.status,
            "reason": row.reason,
        }
        for row in rows
    ]


def _availability_payload(db: Session, teacher: Teacher) -> dict:
    """The answer both availability endpoints give."""
    window_open, deadline = _window(db)
    return {
        "cells": _cells(db, teacher.id),
        "window_open": window_open,
        "deadline": deadline,
        "submitted_at": teacher.availability_submitted_at,
    }


@router.get("/routine")
def read_my_routine(db: DbSession, teacher: TeacherUser) -> dict:
    """The published routine with only this teacher's own lessons in it."""
    mine = _my_teacher(db, teacher)
    version = published_version(db)
    if version is None or not version.snapshot:
        raise errors.AppError(
            404,
            "no_published_routine",
            "The routine has not been published yet.",
        )
    return _only_this_teacher(version.snapshot, mine.id)


def _only_this_teacher(snapshot: dict, teacher_id: int) -> dict:
    """Keep the cards this teacher teaches, and everything needed to draw them.

    The days, periods, rooms and classes are left whole: the grid draws the
    same week as everybody else's, with only this teacher's lessons on it.
    """
    cards = [
        card for card in snapshot.get("cards", []) if teacher_id in card.get("teacher_ids", [])
    ]
    return {**snapshot, "cards": cards, "only_teacher_id": teacher_id}


@router.get("/availability")
def read_my_availability(db: DbSession, teacher: TeacherUser) -> dict:
    """When this teacher said they can and would rather teach."""
    return _availability_payload(db, _my_teacher(db, teacher))


@router.put("/availability")
def submit_my_availability(
    body: TimeOffReplaceIn,
    db: DbSession,
    teacher: TeacherUser,
) -> dict:
    """Replace this teacher's own cells, while the window is open."""
    mine = _my_teacher(db, teacher)

    window_open, deadline = _window(db)
    if not window_open:
        raise errors.AppError(
            409,
            "window_closed",
            _closed_message(deadline),
        )

    _check_cells(db, body)

    # Only this teacher's rows are touched; nobody else's grid can be reached
    # from here, because the teacher id comes from the account.
    db.query(TimeOff).filter(TimeOff.teacher_id == mine.id).delete(synchronize_session=False)
    db.add_all([TimeOff(teacher_id=mine.id, **cell.model_dump()) for cell in body.cells])

    mine.availability_submitted_at = datetime.now(UTC)
    mine.availability_submitted_by = teacher.id
    log_activity(
        db,
        teacher,
        "availability.submitted",
        f"{mine.code} submitted availability ({len(body.cells)} cells).",
        "teacher",
        mine.id,
        {"cells": len(body.cells)},
    )
    db.commit()
    db.refresh(mine)
    return _availability_payload(db, mine)


def _closed_message(deadline: date | None) -> str:
    """Why the window is shut, in the words the teacher's screen shows."""
    if deadline is not None and _today() > deadline:
        return f"The deadline for availability was {deadline:%d %B %Y}."
    return "Availability is closed at the moment. The committee will open it again."


def _check_cells(db: Session, body: TimeOffReplaceIn) -> None:
    """Refuse a grid that names a period twice or a day that is switched off."""
    seen: set[tuple[int, int]] = set()
    for index, cell in enumerate(body.cells):
        key = (cell.day_id, cell.period_id)
        if key in seen:
            raise errors.validation_error({f"cells.{index}": "A period is listed twice."})
        seen.add(key)

        day = db.get(Day, cell.day_id)
        period = db.get(Period, cell.period_id)
        if day is None or not day.is_active:
            raise errors.validation_error({f"cells.{index}.day_id": "Choose an active day."})
        if period is None:
            raise errors.validation_error({f"cells.{index}.period_id": "Choose a period."})
