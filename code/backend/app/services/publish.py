"""Publishing a draft: check it, freeze a copy of it, and archive the old one.

The frozen copy is the point of this module. Students read the published
routine from that copy, so renaming a room or editing a lesson next week can
never change what was published. History stays true.
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import errors
from app.audit import log_activity
from app.models import RoutineVersion, User
from app.services.problem_builder import problems_of, unplaced_count
from app.services.routine_view import build


def published_version(db: Session) -> RoutineVersion | None:
    """The one version everybody can see, or None before the first publish."""
    return db.scalars(select(RoutineVersion).where(RoutineVersion.status == "published")).first()


def publish(db: Session, version: RoutineVersion, user: User) -> RoutineVersion:
    """Make this draft the published routine. The caller commits."""
    if version.status != "draft":
        raise errors.conflict("Only a draft routine can be published.", code="not_draft")

    problems = problems_of(db, version)
    unplaced = unplaced_count(db, version.id)
    if problems or unplaced:
        raise errors.AppError(
            409,
            "has_problems",
            "This routine still has problems.",
            extra={"problems": problems, "unplaced": unplaced},
        )

    now = datetime.now(UTC)

    # The snapshot has to be taken while the version is still a draft: build()
    # reads a published version from its snapshot, which does not exist yet.
    snapshot = _freeze(db, version, user, now)

    previous = published_version(db)
    if previous is not None and previous.id != version.id:
        previous.status = "archived"

    version.status = "published"
    version.snapshot = snapshot
    version.published_by = user.id
    version.published_at = now

    log_activity(
        db,
        user,
        "routine.published",
        f"Published {version.name}.",
        "routine",
        version.id,
    )
    return version


def _freeze(
    db: Session,
    version: RoutineVersion,
    user: User,
    now: datetime,
) -> dict[str, Any]:
    """A complete RoutineView, with every date written as text.

    The snapshot is stored as JSON, which has no date type, so the time is
    turned into text here rather than relying on whatever the database driver
    would do with it. The publisher's name is written in as well: the public
    page reads only this copy and never looks the user up again.
    """
    view = build(db, version)
    view["version"] = {
        **view["version"],
        "status": "published",
        "published_at": now.isoformat(),
        "published_by": user.id,
        "published_by_name": user.full_name,
    }
    return view
