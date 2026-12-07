"""The one settings row: the names on the routine and the availability window."""

from typing import Any

from fastapi import APIRouter
from sqlalchemy.orm import Session

from app import errors
from app.audit import log_activity
from app.deps import CommitteeUser, DbSession
from app.models import SETTINGS_ID, AppSettings
from app.schemas.rule import SettingsPatch

router = APIRouter(tags=["settings"])


def _output(row: AppSettings) -> dict[str, Any]:
    return {
        "institution_name": row.institution_name,
        "department_name": row.department_name,
        "semester_name": row.semester_name,
        "week_a_label": row.week_a_label,
        "week_b_label": row.week_b_label,
        "availability_window_open": row.availability_window_open,
        "availability_deadline": row.availability_deadline,
        "updated_at": row.updated_at,
    }


def settings_row(db: Session) -> AppSettings:
    """The only settings row. The first start always writes it."""
    row = db.get(AppSettings, SETTINGS_ID)
    if row is None:
        raise errors.not_found("The settings row was not found.")
    return row


@router.get("/settings")
def read_settings(db: DbSession, committee: CommitteeUser) -> dict:
    """What is printed on the routine, and how the window stands."""
    return _output(settings_row(db))


@router.patch("/settings")
def update_settings(
    body: SettingsPatch,
    db: DbSession,
    committee: CommitteeUser,
) -> dict:
    """Change any of the settings."""
    row = settings_row(db)

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(row, field, value)

    row.updated_by = committee.id
    log_activity(db, committee, "settings.updated", "Changed the settings.", "settings", None)
    db.commit()
    db.refresh(row)
    return _output(row)
