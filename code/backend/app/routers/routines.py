"""Routine version read and metadata API (IT-19)."""

from typing import Annotated, Any

from fastapi import APIRouter, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import errors
from app.audit import log_activity
from app.deps import CommitteeUser, DbSession
from app.models import Placement, RoutineVersion, User
from app.schemas.routine import RoutineCreate, RoutinePatch
from app.services.problem_builder import problems_of, unplaced_count
from app.services.publish import publish
from app.services.routine_view import build

router = APIRouter(tags=["routines"])


def _find_version(db: Session, version_id: int) -> RoutineVersion:
    version = db.get(RoutineVersion, version_id)
    if version is None:
        raise errors.not_found("This routine was not found.")
    return version


def _version_output(version: RoutineVersion) -> dict[str, Any]:
    return {
        "id": version.id,
        "number": version.number,
        "name": version.name,
        "status": version.status,
        "source": version.source,
        "parent_id": version.parent_id,
        "score": version.score,
        "created_by": version.created_by,
        "created_at": version.created_at,
        "published_by": version.published_by,
        "published_at": version.published_at,
    }


def _list_output(db: Session, version: RoutineVersion) -> dict[str, Any]:
    output = _version_output(version)
    # Two numbers the Routines list shows next to every version: how many
    # rules it breaks, and how many cards still have no slot.
    output["problems"] = len(problems_of(db, version))
    output["unplaced"] = unplaced_count(db, version.id)
    # SCR-23 prints "Generated · A. Herok", so the names travel with the row
    # rather than costing the browser one request per version.
    output["created_by_name"] = _name_of(db, version.created_by)
    output["published_by_name"] = _name_of(db, version.published_by)
    return output


def _name_of(db: Session, user_id: int | None) -> str | None:
    """The full name behind a user id, or None when the system acted."""
    if user_id is None:
        return None
    user = db.get(User, user_id)
    return user.full_name if user else None


@router.get("/routines")
def list_routines(
    db: DbSession,
    committee: CommitteeUser,
    routine_status: Annotated[str | None, Query(alias="status")] = None,
) -> list[dict]:
    """List routine versions, newest first."""
    statement = select(RoutineVersion)

    if routine_status is not None:
        if routine_status not in ("draft", "published", "archived"):
            raise errors.validation_error({"status": "Choose draft, published or archived."})
        statement = statement.where(RoutineVersion.status == routine_status)

    versions = db.scalars(
        statement.order_by(RoutineVersion.created_at.desc(), RoutineVersion.id.desc())
    ).all()

    return [_list_output(db, version) for version in versions]


@router.get("/routines/{version_id}")
def read_routine(
    version_id: int,
    db: DbSession,
    committee: CommitteeUser,
) -> dict:
    """Return the complete RoutineView."""
    version = _find_version(db, version_id)
    return build(db, version)


@router.post("/routines", status_code=status.HTTP_201_CREATED)
def create_routine(
    body: RoutineCreate,
    db: DbSession,
    committee: CommitteeUser,
) -> dict:
    """Create an empty draft or copy another version and its placements."""
    parent = None
    if body.copy_of is not None:
        parent = _find_version(db, body.copy_of)

    version = RoutineVersion(
        name=body.name,
        status="draft",
        source="copy" if parent else "manual",
        parent_id=parent.id if parent else None,
        created_by=committee.id,
    )
    db.add(version)
    db.flush()

    if parent is not None:
        original_placements = db.scalars(
            select(Placement).where(Placement.version_id == parent.id)
        ).all()

        db.add_all(
            [
                Placement(
                    version_id=version.id,
                    card_id=placement.card_id,
                    day_id=placement.day_id,
                    period_id=placement.period_id,
                    room_id=placement.room_id,
                    is_locked=placement.is_locked,
                )
                for placement in original_placements
            ]
        )

    log_activity(
        db,
        committee,
        "routine.created",
        f"Created routine {version.name}.",
        "routine",
        version.id,
    )
    db.commit()
    db.refresh(version)
    return _version_output(version)


@router.patch("/routines/{version_id}")
def update_routine(
    version_id: int,
    body: RoutinePatch,
    db: DbSession,
    committee: CommitteeUser,
) -> dict:
    """Update the name or note of a draft."""
    version = _find_version(db, version_id)

    if version.status != "draft":
        raise errors.conflict(
            "Only a draft routine can be changed.",
            code="not_draft",
        )

    values = body.model_dump(exclude_unset=True)
    if "name" in values and values["name"] is None:
        raise errors.validation_error({"name": "Enter a routine name."})

    for field, value in values.items():
        setattr(version, field, value)

    log_activity(
        db,
        committee,
        "routine.updated",
        f"Updated routine {version.id}.",
        "routine",
        version.id,
    )
    db.commit()
    db.refresh(version)
    return _version_output(version)


@router.post("/routines/{version_id}/publish")
def publish_routine(
    version_id: int,
    db: DbSession,
    committee: CommitteeUser,
) -> dict:
    """Make this draft the routine everybody sees."""
    version = _find_version(db, version_id)
    publish(db, version, committee)
    db.commit()
    db.refresh(version)
    return _list_output(db, version)


@router.delete("/routines/{version_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_routine(
    version_id: int,
    db: DbSession,
    committee: CommitteeUser,
) -> None:
    """Delete a routine unless it is the published version."""
    version = _find_version(db, version_id)

    if version.status == "published":
        raise errors.conflict("The published routine cannot be deleted.")

    version_id = version.id
    db.delete(version)
    log_activity(
        db,
        committee,
        "routine.deleted",
        f"Deleted routine {version_id}.",
        "routine",
        None,
    )
    db.commit()
