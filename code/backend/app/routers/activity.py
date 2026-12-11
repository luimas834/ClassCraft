"""Read-only, filterable activity log for the routine committee."""

from datetime import UTC, date, datetime, time, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Query
from sqlalchemy import or_, select

from app.config import settings
from app.deps import CommitteeUser, DbSession
from app.models import AuditLog, User
from app.pagination import Paging, paginate

router = APIRouter(tags=["activity"])

SORTABLE = {"created_at": AuditLog.created_at, "action": AuditLog.action}


@router.get("/activity")
def list_activity(
    db: DbSession,
    committee: CommitteeUser,
    paging: Paging,
    action: Annotated[str | None, Query()] = None,
    user_id: Annotated[int | None, Query(ge=1)] = None,
    from_date: Annotated[date | None, Query(alias="from")] = None,
    to_date: Annotated[date | None, Query(alias="to")] = None,
) -> dict:
    """Return one page of activity, newest first, with optional filters."""
    statement = select(AuditLog).order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
    if action:
        prefixes = [prefix.strip() for prefix in action.split(",") if prefix.strip()]
        if prefixes:
            statement = statement.where(
                or_(*(AuditLog.action.startswith(prefix) for prefix in prefixes))
            )
    if user_id is not None:
        statement = statement.where(AuditLog.user_id == user_id)
    app_zone = ZoneInfo(settings.app_timezone)
    if from_date:
        start = datetime.combine(from_date, time.min, tzinfo=app_zone).astimezone(UTC)
        statement = statement.where(AuditLog.created_at >= start)
    if to_date:
        end = datetime.combine(to_date + timedelta(days=1), time.min, tzinfo=app_zone).astimezone(
            UTC
        )
        statement = statement.where(AuditLog.created_at < end)

    page = paginate(db, statement, paging, SORTABLE)
    rows = page["items"]
    user_ids = {row.user_id for row in rows if row.user_id is not None}
    names = (
        {
            user.id: user.full_name
            for user in db.scalars(select(User).where(User.id.in_(user_ids))).all()
        }
        if user_ids
        else {}
    )
    return {
        **page,
        "items": [
            {
                "id": row.id,
                "user": names.get(row.user_id),
                "user_id": row.user_id,
                "action": row.action,
                "summary": row.summary,
                "created_at": row.created_at,
            }
            for row in rows
        ],
    }
