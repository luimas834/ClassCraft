"""The two endpoints anyone may call without signing in (Part 6.11).

Students have no accounts, so this is how they read the routine. Both answers
come from the published version's frozen snapshot; neither touches the live
tables, and neither says anything that is not already on the public page.
"""

from fastapi import APIRouter

from app import errors
from app.deps import DbSession
from app.models import SETTINGS_ID, AppSettings
from app.services.publish import published_version

router = APIRouter(tags=["public"])


@router.get("/public/info")
def read_public_info(db: DbSession) -> dict:
    """The names in the page header, and whether there is anything to show."""
    settings = db.get(AppSettings, SETTINGS_ID)
    version = published_version(db)

    return {
        "institution_name": settings.institution_name if settings else "",
        "department_name": settings.department_name if settings else "",
        "semester_name": settings.semester_name if settings else "",
        "week_a_label": settings.week_a_label if settings else "Week A",
        "week_b_label": settings.week_b_label if settings else "Week B",
        "has_published": version is not None,
        "published_at": version.published_at if version else None,
    }


@router.get("/public/routine")
def read_public_routine(db: DbSession) -> dict:
    """The published routine, exactly as it was when it was published."""
    version = published_version(db)
    if version is None or not version.snapshot:
        raise errors.AppError(
            404,
            "no_published_routine",
            "The routine has not been published yet.",
        )
    return version.snapshot
