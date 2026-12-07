"""Bringing a spreadsheet of data into the department (Part 6.7).

Three endpoints: download the template, check a file, and import it. Checking
and importing are the same request with `dry_run` turned around.
"""

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import FileResponse

from app import errors
from app.audit import log_activity
from app.deps import CommitteeUser, DbSession
from app.services.importer_excel import build_report, read_csv_file, read_workbook

router = APIRouter(tags=["import"])

TEMPLATE = Path(__file__).parents[1] / "seed_data" / "import_template.xlsx"
TEMPLATE_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _record(db, committee, file_name: str, report: dict) -> None:
    """Write one activity row saying what was brought in, and from which file."""
    saved = report["saved"] or {}
    counted = ", ".join(f"{count} {name.lower()}" for name, count in saved.items() if count)
    log_activity(
        db,
        committee,
        "import.committed",
        f"Imported {file_name}: {counted or 'nothing'}.",
        "import",
        None,
        detail=report["totals"],
    )


@router.get("/import/template.xlsx")
def download_template(committee: CommitteeUser) -> FileResponse:
    """The empty workbook with one sheet per kind of data."""
    if not TEMPLATE.exists():
        raise errors.not_found("The template has not been built yet.")
    return FileResponse(TEMPLATE, media_type=TEMPLATE_TYPE, filename="import_template.xlsx")


@router.post("/import/excel")
def import_excel(
    db: DbSession,
    committee: CommitteeUser,
    file: Annotated[UploadFile, File()],
    dry_run: Annotated[bool, Form()] = True,
) -> dict:
    """Check an .xlsx workbook, and save its valid rows unless this is a check."""
    sheets = read_workbook(file.file.read())
    report = build_report(db, sheets, dry_run)

    if not dry_run:
        _record(db, committee, file.filename or "a workbook", report)
    db.commit()
    return report


@router.post("/import/csv")
def import_csv(
    db: DbSession,
    committee: CommitteeUser,
    file: Annotated[UploadFile, File()],
    entity: Annotated[str, Form()],
    dry_run: Annotated[bool, Form()] = True,
) -> dict:
    """The same, for one CSV file holding one kind of data."""
    sheets = read_csv_file(file.file.read(), entity)
    report = build_report(db, sheets, dry_run)

    if not dry_run:
        _record(db, committee, file.filename or "a CSV file", report)
    db.commit()
    return report
