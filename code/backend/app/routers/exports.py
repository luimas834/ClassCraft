"""PDF and Excel exports of a published routine or a committee-owned version."""

from typing import Annotated

from fastapi import APIRouter, Cookie, Query
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import errors
from app.deps import DbSession
from app.models import RoutineVersion, User
from app.security import read_token
from app.services.export_data import build_export
from app.services.export_excel import workbook_bytes
from app.services.export_pdf import pdf_bytes
from app.services.routine_view import build

router = APIRouter(tags=["exports"])


def _version_for_export(
    db: Session,
    version_name: str,
    session_cookie: str | None,
) -> RoutineVersion:
    if version_name == "published":
        version = db.scalars(
            select(RoutineVersion).where(RoutineVersion.status == "published")
        ).first()
        if version is None:
            raise errors.AppError(404, "no_published_routine", "There is no published routine.")
        return version

    try:
        version_id = int(version_name)
    except ValueError as error:
        raise errors.validation_error(
            {"version": "Choose published or a routine version id."}
        ) from error

    if not session_cookie:
        raise errors.not_authenticated()
    user_id = read_token(session_cookie)
    user = db.get(User, user_id) if user_id is not None else None
    if user is None or not user.is_active:
        raise errors.not_authenticated()
    if user.must_change_password:
        raise errors.forbidden(
            "Please change your password before you continue.",
            code="password_change_required",
        )
    if user.role != "committee":
        raise errors.forbidden(
            "Only the routine committee may export drafts and archived routines."
        )

    version = db.get(RoutineVersion, version_id)
    if version is None:
        raise errors.not_found("This routine was not found.")
    return version


def _export_data(
    db: Session,
    version: str,
    view: str,
    ids: str,
    week: str,
    session_cookie: str | None,
) -> dict:
    if view not in {"class", "teacher", "room"}:
        raise errors.validation_error({"view": "Choose class, teacher or room."})
    if week not in {"both", "A", "B"}:
        raise errors.validation_error({"week": "Choose both, A or B."})
    if ids != "all":
        try:
            if not ids or any(int(value) < 1 for value in ids.split(",")):
                raise ValueError
        except ValueError as error:
            raise errors.validation_error(
                {"ids": "Use all or a comma-separated list of ids."}
            ) from error

    version_row = _version_for_export(db, version, session_cookie)
    routine_view = build(db, version_row)
    table = build_export(routine_view, view, ids, week)
    suffix = "all" if ids == "all" else "-".join(item["code"] for item in table["items"])
    return {
        "view": routine_view,
        "kind": view,
        "ids": ids,
        "week": week,
        "filename_suffix": suffix or "empty",
    }


@router.get("/export/pdf")
def export_pdf(
    db: DbSession,
    version: Annotated[str, Query()] = "published",
    view: Annotated[str, Query()] = "class",
    ids: Annotated[str, Query()] = "all",
    week: Annotated[str, Query()] = "both",
    session_cookie: Annotated[str | None, Cookie(alias="cc_session")] = None,
) -> Response:
    """Download a print-ready PDF."""
    data = _export_data(db, version, view, ids, week, session_cookie)
    content = pdf_bytes(data["view"], data["kind"], data["ids"], data["week"])
    filename = f"routine-{view}-{data['filename_suffix']}.pdf"
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/export/xlsx")
def export_xlsx(
    db: DbSession,
    version: Annotated[str, Query()] = "published",
    view: Annotated[str, Query()] = "class",
    ids: Annotated[str, Query()] = "all",
    week: Annotated[str, Query()] = "both",
    session_cookie: Annotated[str | None, Cookie(alias="cc_session")] = None,
) -> Response:
    """Download an Excel workbook."""
    data = _export_data(db, version, view, ids, week, session_cookie)
    content = workbook_bytes(data["view"], data["kind"], data["ids"], data["week"])
    filename = f"routine-{view}-{data['filename_suffix']}.xlsx"
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
