"""Jobs API tests (IT-26)."""

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import GenerationJob

JOBS = "/api/v1/jobs"


@pytest.fixture()
def checkable_data(make_day, make_period) -> None:
    """The least data Check data accepts: a week with one slot in it.

    Without a grid every POST /jobs is refused with PC-01, which is right but
    is not what these tests are about.
    """
    make_day()
    make_period(number=1, starts_block=True)


def queue_a_job(db: Session, requested_by: int, **changes) -> GenerationJob:
    """Put a job row in the table without going through the endpoint."""
    values = {
        "kind": "generate",
        "status": "queued",
        "time_limit_seconds": 30,
        "params": {},
        "progress": {},
        "requested_by": requested_by,
    }
    values.update(changes)
    job = GenerationJob(**values)
    db.add(job)
    db.commit()
    return job


def test_a_new_job_is_queued_and_keeps_the_rules_it_was_started_with(
    client: TestClient, db: Session, committee, checkable_data, sign_in
) -> None:
    sign_in()

    response = client.post(JOBS, json={"kind": "generate", "time_limit_seconds": 30})

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "queued"
    assert body["time_limit_seconds"] == 30
    assert body["elapsed_seconds"] is None

    job = db.get(GenerationJob, body["id"])
    assert "constraint_settings" in job.params
    assert job.params["use_preferences"] is True


def test_a_second_job_while_one_waits_is_refused(
    client: TestClient, db: Session, committee, checkable_data, sign_in
) -> None:
    queue_a_job(db, committee.id)
    sign_in()

    response = client.post(JOBS, json={"kind": "generate", "time_limit_seconds": 30})

    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "job_running"


def test_a_time_limit_outside_the_allowed_range_is_refused(
    client: TestClient, committee, sign_in
) -> None:
    sign_in()

    too_short = client.post(JOBS, json={"kind": "generate", "time_limit_seconds": 5})
    too_long = client.post(JOBS, json={"kind": "generate", "time_limit_seconds": 900})

    assert too_short.status_code == 422, too_short.text
    assert too_long.status_code == 422, too_long.text
    assert "time_limit_seconds" in too_short.json()["error"]["fields"]


def test_an_explain_job_can_be_queued(
    client: TestClient, db: Session, committee, checkable_data, sign_in
) -> None:
    sign_in()

    response = client.post(
        JOBS,
        json={"kind": "explain", "time_limit_seconds": 30},
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["kind"] == "explain"
    assert body["status"] == "queued"

    job = db.get(GenerationJob, body["id"])
    assert job.params["constraint_settings"] is not None


def test_a_repair_job_is_still_refused(
    client: TestClient, committee, sign_in
) -> None:
    sign_in()

    response = client.post(
        JOBS,
        json={"kind": "repair", "time_limit_seconds": 30},
    )

    assert response.status_code == 422, response.text
    assert "kind" in response.json()["error"]["fields"]

def test_a_teacher_may_not_start_a_job(
    client: TestClient, make_account, make_teacher, sign_in
) -> None:
    teacher = make_teacher()
    make_account(email="teacher@example.edu", role="teacher", teacher_id=teacher.id)
    sign_in(email="teacher@example.edu")

    response = client.post(JOBS, json={"kind": "generate", "time_limit_seconds": 30})

    assert response.status_code == 403, response.text
    assert response.json()["error"]["code"] == "forbidden"


def test_the_active_job_is_the_one_still_going(
    client: TestClient, db: Session, committee, sign_in
) -> None:
    sign_in()
    assert client.get(f"{JOBS}/active").json() is None

    job = queue_a_job(db, committee.id)
    body = client.get(f"{JOBS}/active").json()

    assert body["id"] == job.id
    assert body["status"] == "queued"


def test_a_finished_job_is_not_the_active_one(
    client: TestClient, db: Session, committee, sign_in
) -> None:
    queue_a_job(db, committee.id, status="finished", outcome="optimal")
    sign_in()

    assert client.get(f"{JOBS}/active").json() is None


def test_elapsed_seconds_is_counted_from_the_start(
    client: TestClient, db: Session, committee, sign_in
) -> None:
    started = datetime(2026, 12, 1, 10, 0, 0, tzinfo=UTC)
    job = queue_a_job(
        db,
        committee.id,
        status="finished",
        outcome="feasible",
        started_at=started,
        finished_at=datetime(2026, 12, 1, 10, 0, 42, tzinfo=UTC),
    )
    sign_in()

    body = client.get(f"{JOBS}/{job.id}").json()

    assert body["elapsed_seconds"] == 42


def test_stopping_a_queued_job_cancels_it_at_once(
    client: TestClient, db: Session, committee, sign_in
) -> None:
    job = queue_a_job(db, committee.id)
    sign_in()

    response = client.post(f"{JOBS}/{job.id}/stop", json={"mode": "discard"})

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "cancelled"


def test_stopping_a_running_job_only_leaves_a_message_for_the_worker(
    client: TestClient, db: Session, committee, sign_in
) -> None:
    job = queue_a_job(db, committee.id, status="running", started_at=datetime.now(UTC))
    sign_in()

    response = client.post(f"{JOBS}/{job.id}/stop", json={"mode": "keep"})

    assert response.status_code == 200, response.text
    # Still running: only the worker may decide how the search ends.
    assert response.json()["status"] == "running"
    db.expire_all()
    assert db.get(GenerationJob, job.id).stop_mode == "keep"


def test_stopping_a_job_that_already_ended_is_refused(
    client: TestClient, db: Session, committee, sign_in
) -> None:
    job = queue_a_job(db, committee.id, status="finished", outcome="optimal")
    sign_in()

    response = client.post(f"{JOBS}/{job.id}/stop", json={"mode": "keep"})

    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "conflict"


def test_the_job_list_leaves_out_the_long_fields(
    client: TestClient, db: Session, committee, sign_in
) -> None:
    queue_a_job(db, committee.id, status="finished", outcome="optimal")
    sign_in()

    body = client.get(JOBS).json()

    assert body["total"] == 1
    assert "explanation" not in body["items"][0]
    assert "repair_summary" not in body["items"][0]


def test_an_unknown_job_is_not_found(client: TestClient, committee, sign_in) -> None:
    sign_in()

    assert client.get(f"{JOBS}/9999").status_code == 404
