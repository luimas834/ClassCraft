"""Committee-managed unavailable/preferred grids for teachers, rooms and classes."""

from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app import errors
from app.audit import log_activity
from app.deps import CommitteeUser, DbSession
from app.models import Day, Klass, Period, Room, Teacher, TimeOff
from app.schemas.time_off import TimeOffReplaceIn

router = APIRouter(prefix="/time-off", tags=["time off"])
OWNER_MODELS = {"teacher": Teacher, "room": Room, "class": Klass}
OWNER_COLUMNS = {
    "teacher": TimeOff.teacher_id,
    "room": TimeOff.room_id,
    "class": TimeOff.class_id,
}


def _owner(db: DbSession, owner: str, owner_id: int):
    """Find the owner row or return the same validation shape for bad owners."""
    model = OWNER_MODELS.get(owner)
    if model is None:
        raise errors.validation_error({"owner": "Choose teacher, room or class."})

    row = db.get(model, owner_id)
    if row is None:
        raise errors.not_found(f"This {owner} was not found.")
    return row


def _cells(db: DbSession, owner: str, owner_id: int) -> list[dict]:
    """Read the saved cells in the grid's day and period order."""
    column = OWNER_COLUMNS[owner]
    statement = (
        select(TimeOff)
        .join(Day, Day.id == TimeOff.day_id)
        .join(Period, Period.id == TimeOff.period_id)
        .where(column == owner_id)
        .order_by(Day.sort_order, Period.number)
    )
    rows = db.scalars(statement).all()
    return [
        {
            "day_id": row.day_id,
            "period_id": row.period_id,
            "status": row.status,
            "reason": row.reason,
        }
        for row in rows
    ]


def _submitted_at(owner: str, row):
    return row.availability_submitted_at if owner == "teacher" else None


def _payload(db: DbSession, owner: str, owner_id: int, row=None) -> dict:
    row = row or _owner(db, owner, owner_id)
    return {
        "owner": owner,
        "id": owner_id,
        "cells": _cells(db, owner, owner_id),
        "submitted_at": _submitted_at(owner, row),
    }


@router.get("")
def get_time_off(
    db: DbSession,
    committee: CommitteeUser,
    owner: Annotated[str, Query()],
    id: Annotated[int, Query(ge=1)],
):
    """Read one teacher, room or class grid."""
    row = _owner(db, owner, id)
    return _payload(db, owner, id, row)


@router.put("")
def replace_time_off(
    body: TimeOffReplaceIn,
    db: DbSession,
    committee: CommitteeUser,
    owner: Annotated[str, Query()],
    id: Annotated[int, Query(ge=1)],
):
    """Replace every saved cell for one owner in a single transaction."""
    row = _owner(db, owner, id)

    if owner != "teacher" and any(cell.status == "preferred" for cell in body.cells):
        raise errors.validation_error(
            {"cells": "Preferred is available for teachers only."}
        )

    seen: set[tuple[int, int]] = set()
    for index, cell in enumerate(body.cells):
        key = (cell.day_id, cell.period_id)
        if key in seen:
            raise errors.validation_error(
                {f"cells.{index}": "A period is listed twice."}
            )
        seen.add(key)

        day = db.get(Day, cell.day_id)
        period = db.get(Period, cell.period_id)
        if day is None or not day.is_active:
            raise errors.validation_error(
                {f"cells.{index}.day_id": "Choose an active day."}
            )
        if period is None:
            raise errors.validation_error(
                {f"cells.{index}.period_id": "Choose a period."}
            )

    column = OWNER_COLUMNS[owner]
    db.query(TimeOff).filter(column == id).delete(synchronize_session=False)
    owner_field = f"{owner}_id"
    db.add_all(
        [
            TimeOff(**{owner_field: id, **cell.model_dump()})
            for cell in body.cells
        ]
    )
    label = getattr(row, "code", getattr(row, "name", id))
    log_activity(
        db,
        committee,
        "time_off.updated",
        f"Updated time off for {label}.",
        owner,
        id,
        {"cells": len(body.cells)},
    )
    db.commit()
    return _payload(db, owner, id, row)


@router.get("/summary")
def time_off_summary(
    db: DbSession,
    committee: CommitteeUser,
    owner: Annotated[str, Query()],
):
    """Summarise unavailable and preferred cell counts for one owner type."""
    if owner not in OWNER_MODELS:
        raise errors.validation_error({"owner": "Choose teacher, room or class."})

    model = OWNER_MODELS[owner]
    rows = db.scalars(select(model).order_by(model.id)).all()
    result = []
    for row in rows:
        owner_id = row.id
        column = OWNER_COLUMNS[owner]
        statement = (
            select(TimeOff.status, func.count())
            .where(column == owner_id)
            .group_by(TimeOff.status)
        )
        counts = db.execute(statement).all()
        by_status = {status: count for status, count in counts}

        if owner == "teacher":
            label = f"{row.code} — {row.name}"
        elif owner == "room":
            label = row.name
        else:
            label = f"{row.code} — {row.name}"

        result.append(
            {
                "id": owner_id,
                "label": label,
                "unavailable": int(by_status.get("unavailable", 0)),
                "preferred": int(by_status.get("preferred", 0)),
                "submitted_at": _submitted_at(owner, row),
            }
        )
    return result
