"""Check data API tests (IT-28)."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditLog, Day, Period, Teacher, TimeOff
from app.services.seed import DATASETS, SEED_DATA_DIR, ensure_default_grid, load_dataset

CHECKS = "/api/v1/checks/run"
JOBS = "/api/v1/jobs"
IUT = SEED_DATA_DIR / DATASETS["iut"]


@pytest.fixture()
def iut(db: Session) -> Session:
    """A database holding the real department."""
    ensure_default_grid(db)
    load_dataset(db, IUT)
    db.commit()
    return db


def make_a_teacher_unavailable_all_week(db: Session, code: str) -> None:
    teacher = db.scalars(select(Teacher).where(Teacher.code == code)).one()
    days = db.scalars(select(Day).where(Day.is_active.is_(True))).all()
    periods = db.scalars(select(Period)).all()

    # Start from a clean week, so the new rows cannot clash with saved ones.
    for row in db.scalars(select(TimeOff).where(TimeOff.teacher_id == teacher.id)).all():
        db.delete(row)
    db.flush()

    for day in days:
        for period in periods:
            db.add(
                TimeOff(
                    teacher_id=teacher.id,
                    day_id=day.id,
                    period_id=period.id,
                    status="unavailable",
                )
            )
    db.commit()


def test_an_empty_database_reports_the_empty_grid(client: TestClient, committee, sign_in) -> None:
    sign_in()

    body = client.post(CHECKS).json()

    assert body["errors"] == 1
    assert body["items"][0]["code"] == "PC-01"
    assert body["items"][0]["fix"]["route"] == "/app/data/grid"


def test_the_department_data_has_no_errors_and_the_unsure_warning(
    client: TestClient, iut: Session, committee, sign_in
) -> None:
    sign_in()

    body = client.post(CHECKS).json()

    assert body["errors"] == 0, body["items"]
    unsure = next(item for item in body["items"] if item["code"] == "PC-11")
    assert unsure["sentence"] == "12 lessons need confirmation."
    assert unsure["level"] == "warning"


def test_a_run_is_remembered_so_the_dashboard_can_show_it(
    client: TestClient, db: Session, iut: Session, committee, sign_in
) -> None:
    sign_in()
    client.post(CHECKS)

    row = db.scalars(
        select(AuditLog).where(AuditLog.action == "checks.run").order_by(AuditLog.id.desc())
    ).first()

    assert row is not None
    assert row.detail["errors"] == 0
    assert row.detail["warnings"] >= 1


def test_a_teacher_with_no_free_time_becomes_an_error(
    client: TestClient, db: Session, iut: Session, committee, sign_in
) -> None:
    make_a_teacher_unavailable_all_week(db, "MTM")
    sign_in()

    body = client.post(CHECKS).json()

    assert body["errors"] >= 1
    sentences = [item["sentence"] for item in body["items"] if item["code"] == "PC-05"]
    assert any("must teach" in sentence and "available for 0" in sentence for sentence in sentences)


def test_generation_is_refused_while_an_error_exists(
    client: TestClient, db: Session, iut: Session, committee, sign_in
) -> None:
    make_a_teacher_unavailable_all_week(db, "MTM")
    sign_in()

    response = client.post(JOBS, json={"kind": "generate", "time_limit_seconds": 30})

    assert response.status_code == 422, response.text
    error = response.json()["error"]
    assert error["code"] == "check_failed"
    assert any(item["code"] == "PC-05" for item in error["items"])


def test_generation_is_accepted_once_the_data_is_put_right(
    client: TestClient, db: Session, iut: Session, committee, sign_in
) -> None:
    make_a_teacher_unavailable_all_week(db, "MTM")
    sign_in()
    assert client.post(JOBS, json={"kind": "generate", "time_limit_seconds": 30}).status_code == 422

    # Clear the week again, which is what the Fix button leads the member to do.
    teacher = db.scalars(select(Teacher).where(Teacher.code == "MTM")).one()
    for row in db.scalars(select(TimeOff).where(TimeOff.teacher_id == teacher.id)).all():
        db.delete(row)
    db.commit()

    response = client.post(JOBS, json={"kind": "generate", "time_limit_seconds": 30})

    assert response.status_code == 201, response.text


def test_a_teacher_may_not_run_the_checks(
    client: TestClient, make_account, make_teacher, sign_in
) -> None:
    teacher = make_teacher()
    make_account(email="teacher@example.edu", role="teacher", teacher_id=teacher.id)
    sign_in(email="teacher@example.edu")

    assert client.post(CHECKS).status_code == 403
