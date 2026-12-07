"""The dashboard: where the work stands, and what to do next (SCR-10).

Every number on the screen is worked out here rather than in the browser, so
the six steps of the checklist always agree with what is actually stored.
"""

from typing import Any

from fastapi import APIRouter
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.deps import CommitteeUser, DbSession
from app.models import (
    AuditLog,
    Card,
    Course,
    GenerationJob,
    Klass,
    Lesson,
    Room,
    RoutineVersion,
    Teacher,
    User,
)
from app.routers.checks import last_check
from app.routers.jobs import ACTIVE_STATUSES, _job_output
from app.routers.settings import settings_row
from app.services.problem_builder import problems_against_today, problems_of, unplaced_count
from app.services.publish import published_version

router = APIRouter(tags=["dashboard"])

DONE = "done"
TODO = "todo"
ATTENTION = "attention"

HOW_MANY_ACTIVITY_ROWS = 5


def _counts(db: Session) -> dict[str, int]:
    """How much of each thing the department has entered."""

    def how_many(model) -> int:
        return db.scalar(select(func.count()).select_from(model)) or 0

    def missing(model, column) -> int:
        return db.scalar(select(func.count()).select_from(model).where(column.is_(None))) or 0

    return {
        "teachers": how_many(Teacher),
        "rooms": how_many(Room),
        "classes": how_many(Klass),
        "courses": how_many(Course),
        "lessons": how_many(Lesson),
        "cards": how_many(Card),
        # The room-size rule cannot be checked where a size is unknown, so the
        # Rules screen says how much is missing before anyone switches it on.
        "classes_without_size": missing(Klass, Klass.size),
        "rooms_without_capacity": missing(Room, Room.capacity),
    }


def _availability(db: Session) -> dict[str, Any]:
    """How many teachers have said when they can teach.

    Only real, active teachers are counted. A placeholder stands for "somebody
    from another department, to be named later" and has nobody to ask, so
    counting it would make the checklist look unfinished for ever.
    """
    settings = settings_row(db)
    real = (
        Teacher.is_active.is_(True),
        Teacher.is_placeholder.is_(False),
    )
    total = db.scalar(select(func.count()).select_from(Teacher).where(*real)) or 0
    # Submitting is an act, not a side effect of having time off: the
    # committee may fill a teacher's grid in on their behalf without that
    # counting as the teacher having answered.
    submitted = (
        db.scalar(
            select(func.count())
            .select_from(Teacher)
            .where(*real, Teacher.availability_submitted_at.is_not(None))
        )
        or 0
    )
    return {
        "submitted": submitted,
        "total": total,
        "window_open": settings.availability_window_open,
        "deadline": settings.availability_deadline,
    }


def _latest_draft(db: Session) -> dict[str, Any] | None:
    """The newest draft, with the two numbers that decide whether it can go out."""
    draft = db.scalars(
        select(RoutineVersion)
        .where(RoutineVersion.status == "draft")
        .order_by(RoutineVersion.created_at.desc(), RoutineVersion.id.desc())
    ).first()
    if draft is None:
        return None

    return {
        "id": draft.id,
        "name": draft.name,
        "problems": len(problems_of(db, draft)),
        "unplaced": unplaced_count(db, draft.id),
        "score": draft.score,
    }


def _published(db: Session) -> dict[str, Any] | None:
    """The routine everybody sees, and whether it still fits today's data."""
    version = published_version(db)
    if version is None:
        return None

    publisher = db.get(User, version.published_by) if version.published_by else None
    return {
        "id": version.id,
        "name": version.name,
        "published_at": version.published_at,
        "published_by": publisher.full_name if publisher else None,
        # A teacher who went on leave after publishing makes this larger than
        # zero, which is what turns the card amber and offers Repair.
        "problems_now": len(problems_against_today(db, version.id)),
    }


def _steps(
    db: Session,
    counts: dict[str, int],
    availability: dict[str, Any],
    checked: dict[str, Any] | None,
    draft: dict[str, Any] | None,
    published: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    """The six steps of the checklist, each with its state and its button."""
    has_data = counts["cards"] > 0

    if checked is None:
        check_state, check_hint = TODO, "Not checked since last edit"
    elif checked["errors"]:
        check_state = ATTENTION
        check_hint = f"{checked['errors']} errors · {checked['warnings']} warnings"
    else:
        check_state = DONE
        check_hint = f"No errors · {checked['warnings']} warnings"

    return [
        {
            "key": "data",
            "title": "Enter or import data",
            "state": DONE if has_data else TODO,
            "hint": (
                f"{counts['teachers']} teachers · {counts['rooms']} rooms · "
                f"{counts['classes']} classes · {counts['courses']} courses · "
                f"{counts['cards']} cards"
            ),
            "route": "/app/data/lessons",
        },
        {
            "key": "time_off",
            "title": "Collect time off (optional)",
            "state": DONE if availability["submitted"] else TODO,
            "hint": (
                f"{availability['submitted']} of {availability['total']} teachers have time off"
            ),
            "route": "/app/data/time-off",
        },
        {
            "key": "rules",
            "title": "Set the rules",
            "state": DONE,
            "hint": "Rules and preferences can be switched any time",
            "route": "/app/rules",
        },
        {
            "key": "check",
            "title": "Check data",
            "state": check_state,
            "hint": check_hint,
            "route": "/app/generate",
        },
        {
            "key": "generate",
            "title": "Generate",
            "state": DONE if draft else TODO,
            "hint": f"{draft['name']} is ready" if draft else "No routine yet",
            "route": "/app/generate",
        },
        {
            "key": "publish",
            "title": "Review and publish",
            "state": _publish_state(published),
            "hint": _publish_hint(published),
            "route": f"/app/routines/{draft['id']}" if draft else "/app/routines",
        },
    ]


def _publish_state(published: dict[str, Any] | None) -> str:
    if published is None:
        return TODO
    return ATTENTION if published["problems_now"] else DONE


def _publish_hint(published: dict[str, Any] | None) -> str:
    if published is None:
        return "Nothing is published yet"
    if published["problems_now"]:
        return f"{published['problems_now']} problems after data changes"
    return f"{published['name']} is published"


def _recent_activity(db: Session) -> list[dict[str, Any]]:
    """The last few things that happened, newest first."""
    rows = db.scalars(
        select(AuditLog).order_by(AuditLog.id.desc()).limit(HOW_MANY_ACTIVITY_ROWS)
    ).all()
    people = {row.user_id for row in rows if row.user_id}
    names = (
        {
            user.id: user.full_name
            for user in db.scalars(select(User).where(User.id.in_(people))).all()
        }
        if people
        else {}
    )

    return [
        {
            "id": row.id,
            "user": names.get(row.user_id),
            "action": row.action,
            "summary": row.summary,
            "created_at": row.created_at,
        }
        for row in rows
    ]


@router.get("/dashboard")
def read_dashboard(db: DbSession, committee: CommitteeUser) -> dict:
    """Everything SCR-10 draws, in one answer."""
    counts = _counts(db)
    availability = _availability(db)
    checked = last_check(db)
    draft = _latest_draft(db)
    published = _published(db)

    active = db.scalars(
        select(GenerationJob)
        .where(GenerationJob.status.in_(ACTIVE_STATUSES))
        .order_by(GenerationJob.id.desc())
    ).first()

    # needs_confirmation holds the reason the import was unsure, not a yes or
    # no, so a lesson needs confirmation exactly when it carries a reason.
    unsure = (
        db.scalar(
            select(func.count()).select_from(Lesson).where(Lesson.needs_confirmation.is_not(None))
        )
        or 0
    )

    return {
        "counts": counts,
        "needs_confirmation": unsure,
        "availability": availability,
        "last_check": checked,
        "active_job": _job_output(active) if active else None,
        "latest_draft": draft,
        "published": published,
        "steps": _steps(db, counts, availability, checked, draft, published),
        "recent_activity": _recent_activity(db),
    }
