"""Import tests (IT-29).

The two workbooks come from tests/fixtures/make_import_fixtures.py. Rebuild
them with that script if a column of Part 6.7 changes.
"""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Course, Klass, Lesson, Room, Teacher

FIXTURES = Path(__file__).parents[1] / "fixtures"
EXCEL = "/api/v1/import/excel"
CSV = "/api/v1/import/csv"
TEMPLATE = "/api/v1/import/template.xlsx"
XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def upload(client: TestClient, path: Path, dry_run: bool) -> dict:
    with path.open("rb") as handle:
        response = client.post(
            EXCEL,
            files={"file": (path.name, handle, XLSX_TYPE)},
            data={"dry_run": str(dry_run).lower()},
        )
    assert response.status_code == 200, response.text
    return response.json()


def rows_of(report: dict, sheet: str) -> list[dict]:
    return next(one["rows"] for one in report["sheets"] if one["name"] == sheet)


def problem_on(report: dict, sheet: str, row_number: int) -> str:
    row = next(one for one in rows_of(report, sheet) if one["row"] == row_number)
    assert row["status"] == "error", row
    return " ".join(problem["message"] for problem in row["errors"])


@pytest.fixture()
def rooms_ready(make_room_group, make_room) -> None:
    """The room groups the good workbook's lessons point at."""
    make_room_group(name="Classrooms", kind="classroom")
    make_room_group(name="Labs", kind="lab")


def test_the_template_can_be_downloaded(client: TestClient, committee, sign_in) -> None:
    sign_in()

    response = client.get(TEMPLATE)

    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == XLSX_TYPE
    assert len(response.content) > 1000


def test_a_good_file_is_all_new_the_first_time(
    client: TestClient, db: Session, committee, rooms_ready, sign_in
) -> None:
    sign_in()

    report = upload(client, FIXTURES / "import_ok.xlsx", dry_run=False)

    assert report["totals"]["error"] == 0, report["sheets"]
    assert report["totals"]["update"] == 0
    assert report["totals"]["new"] == 11
    assert report["can_commit"] is True
    assert db.scalars(select(Teacher)).all()


def test_the_same_file_again_updates_instead_of_duplicating(
    client: TestClient, db: Session, committee, rooms_ready, sign_in
) -> None:
    sign_in()
    upload(client, FIXTURES / "import_ok.xlsx", dry_run=False)

    report = upload(client, FIXTURES / "import_ok.xlsx", dry_run=False)

    assert report["totals"]["new"] == 0, report["sheets"]
    assert report["totals"]["update"] == 11
    assert len(db.scalars(select(Teacher)).all()) == 2
    assert len(db.scalars(select(Lesson)).all()) == 2


def test_a_dry_run_saves_nothing(
    client: TestClient, db: Session, committee, rooms_ready, sign_in
) -> None:
    sign_in()

    report = upload(client, FIXTURES / "import_ok.xlsx", dry_run=True)

    assert report["totals"]["new"] == 11
    assert report["saved"] is None
    assert db.scalars(select(Teacher)).all() == []
    assert db.scalars(select(Course)).all() == []


def test_a_real_import_says_how_many_rows_of_each_sheet_it_saved(
    client: TestClient, committee, rooms_ready, sign_in
) -> None:
    sign_in()

    report = upload(client, FIXTURES / "import_ok.xlsx", dry_run=False)

    assert report["saved"]["Teachers"] == 2
    assert report["saved"]["Lessons"] == 2


def test_each_kind_of_mistake_is_reported_on_its_own_row(
    client: TestClient, committee, sign_in
) -> None:
    sign_in()

    report = upload(client, FIXTURES / "import_errors.xlsx", dry_run=True)

    assert 'Unknown teacher code "XYZ"' in problem_on(report, "Lessons", 2)
    assert 'Unknown class "CSE9"' in problem_on(report, "Lessons", 3)
    assert 'Group "1C" is not in class CSE1-S1' in problem_on(report, "Lessons", 4)
    assert "length must be 1, 2 or 3" in problem_on(report, "Lessons", 5)
    assert "Duplicate of row 6" in problem_on(report, "Lessons", 7)
    assert "Required value missing: course_code" in problem_on(report, "Lessons", 8)
    assert "Required value missing: name" in problem_on(report, "Teachers", 3)


def test_the_valid_rows_of_a_broken_file_are_still_imported(
    client: TestClient, db: Session, committee, sign_in
) -> None:
    sign_in()

    report = upload(client, FIXTURES / "import_errors.xlsx", dry_run=False)

    assert report["totals"]["error"] == 7
    # The good teacher row, the class, the group, the course and one lesson.
    assert report["totals"]["new"] == 5
    assert len(db.scalars(select(Teacher)).all()) == 1
    assert len(db.scalars(select(Lesson)).all()) == 1


def test_a_file_that_is_not_a_workbook_is_refused(client: TestClient, committee, sign_in) -> None:
    sign_in()

    response = client.post(
        EXCEL,
        files={"file": ("notes.xlsx", b"this is not a spreadsheet", XLSX_TYPE)},
        data={"dry_run": "true"},
    )

    assert response.status_code == 422, response.text
    error = response.json()["error"]
    assert error["code"] == "unreadable_file"
    assert error["message"] == "This file could not be read. Is it a real .xlsx file?"


def test_a_sheet_the_template_does_not_have_is_refused(
    client: TestClient, committee, sign_in, tmp_path: Path
) -> None:
    from openpyxl import Workbook

    book = Workbook()
    book.active.title = "Buildings"
    path = tmp_path / "wrong.xlsx"
    book.save(path)
    sign_in()

    with path.open("rb") as handle:
        response = client.post(
            EXCEL, files={"file": (path.name, handle, XLSX_TYPE)}, data={"dry_run": "true"}
        )

    assert response.status_code == 422, response.text
    assert response.json()["error"]["message"] == "The sheet 'Buildings' is not in the template."


def test_a_csv_of_teachers_is_imported(client: TestClient, db: Session, committee, sign_in) -> None:
    sign_in()
    content = b"code,name,tag,external,email\nDD,Diligent Teacher,Lecturer,no,dd@example.edu\n"

    response = client.post(
        CSV,
        files={"file": ("teachers.csv", content, "text/csv")},
        data={"entity": "teachers", "dry_run": "false"},
    )

    assert response.status_code == 200, response.text
    assert response.json()["totals"]["new"] == 1
    assert db.scalars(select(Teacher).where(Teacher.code == "DD")).first() is not None


def test_a_csv_of_an_unknown_kind_is_refused(client: TestClient, committee, sign_in) -> None:
    sign_in()

    response = client.post(
        CSV,
        files={"file": ("x.csv", b"a,b\n1,2\n", "text/csv")},
        data={"entity": "buildings", "dry_run": "true"},
    )

    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == "unknown_sheet"


def test_an_import_writes_an_activity_row(
    client: TestClient, db: Session, committee, rooms_ready, sign_in
) -> None:
    from app.models import AuditLog

    sign_in()
    upload(client, FIXTURES / "import_ok.xlsx", dry_run=False)

    row = db.scalars(
        select(AuditLog).where(AuditLog.action == "import.committed").order_by(AuditLog.id.desc())
    ).first()

    assert row is not None
    assert "import_ok.xlsx" in row.summary


def test_the_rooms_and_classes_of_a_good_file_land_in_the_tables(
    client: TestClient, db: Session, committee, rooms_ready, sign_in
) -> None:
    sign_in()
    upload(client, FIXTURES / "import_ok.xlsx", dry_run=False)

    assert {room.name for room in db.scalars(select(Room)).all()} == {"R-101", "L-1"}
    assert [klass.code for klass in db.scalars(select(Klass)).all()] == ["CSE1-S1"]


def test_a_teacher_may_not_import(client: TestClient, make_account, make_teacher, sign_in) -> None:
    teacher = make_teacher()
    make_account(email="teacher@example.edu", role="teacher", teacher_id=teacher.id)
    sign_in(email="teacher@example.edu")

    with (FIXTURES / "import_ok.xlsx").open("rb") as handle:
        response = client.post(
            EXCEL, files={"file": ("ok.xlsx", handle, XLSX_TYPE)}, data={"dry_run": "true"}
        )

    assert response.status_code == 403
