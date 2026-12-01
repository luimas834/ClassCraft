"""Writes one activity row per change that matters.
Callers pass a finished sentence; this module never builds wording of its own.
"""

from sqlalchemy.orm import Session

from app.models import AuditLog, User


def log_activity(
    db: Session,
    user: User | None,
    action: str,
    summary: str,
    entity_type: str | None = None,
    entity_id: int | None = None,
    detail: dict | None = None,
) -> AuditLog:
    """Add an activity row to the session and return it.

    The row is added, not committed: it belongs to the same transaction as the
    change it describes, so a failed change leaves no activity behind.
    `user` is None when the system acted, for example the first-start setup.
    """
    row = AuditLog(
        user_id=user.id if user is not None else None,
        action=action,
        summary=summary,
        entity_type=entity_type,
        entity_id=entity_id,
        detail=detail,
    )
    db.add(row)
    return row
