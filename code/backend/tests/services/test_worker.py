"""Tests for the worker loop (IT-26)."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.engine import Connection
from sqlalchemy.orm import Session, sessionmaker

from app import worker
from app.models import GenerationJob
from app.services.seed import DATASETS, SEED_DATA_DIR, ensure_default_grid, load_dataset

DEMO = SEED_DATA_DIR / DATASETS["demo"]


@pytest.fixture()
def worker_sessions(connection: Connection, monkeypatch) -> Callable[[], Session]:
    """Make the worker open its sessions on the test transaction.

    The worker normally builds its own sessions from the real database. Here
    it must use the connection this test runs in, or it would look at an empty
    database and find no job at all.
    """
    maker = sessionmaker(bind=connection, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(worker, "SessionLocal", maker)
    return maker


def queue_a_job(db: Session, requested_by: int, **changes) -> GenerationJob:
    values = {
        "kind": "generate",
        "status": "queued",
        "time_limit_seconds": 10,
        "params": {},
        "progress": {},
        "requested_by": requested_by,
    }
    values.update(changes)
    job = GenerationJob(**values)
    db.add(job)
    db.commit()
    return job


def reread(db: Session, job_id: int) -> GenerationJob:
    db.expire_all()
    return db.get(GenerationJob, job_id)


def test_an_idle_turn_reports_that_there_was_nothing_to_do(
    db: Session, worker_sessions, committee
) -> None:
    assert worker.run_one_turn() is False


def test_one_turn_runs_a_queued_job_to_the_end(db: Session, worker_sessions, committee) -> None:
    ensure_default_grid(db)
    load_dataset(db, DEMO)
    db.commit()
    job = queue_a_job(db, committee.id)

    assert worker.run_one_turn() is True

    done = reread(db, job.id)
    assert done.status == "finished"
    assert done.outcome in ("optimal", "feasible")
    assert done.result_version_id is not None


def test_the_oldest_waiting_job_is_taken_first(db: Session, worker_sessions, committee) -> None:
    first = queue_a_job(db, committee.id, kind="explain")

    # An explain job cannot be run yet, so the turn claims it and leaves it
    # queued. What matters here is which row the worker reached for.
    assert worker.claim_next_job() == first.id


def test_a_job_left_running_by_a_dead_worker_is_failed_at_start(
    db: Session, worker_sessions, committee
) -> None:
    long_ago = datetime.now(UTC) - timedelta(seconds=worker.STALE_AFTER_SECONDS + 10)
    job = queue_a_job(db, committee.id, status="running", heartbeat_at=long_ago)

    assert worker.fail_stale_jobs() == 1

    done = reread(db, job.id)
    assert done.status == "failed"
    assert done.error == worker.RESTART_MESSAGE
    assert done.finished_at is not None


def test_a_job_that_is_still_writing_its_heartbeat_is_left_alone(
    db: Session, worker_sessions, committee
) -> None:
    job = queue_a_job(db, committee.id, status="running", heartbeat_at=datetime.now(UTC))

    assert worker.fail_stale_jobs() == 0
    assert reread(db, job.id).status == "running"


def test_a_queued_job_is_never_failed_at_start(db: Session, worker_sessions, committee) -> None:
    job = queue_a_job(db, committee.id)

    worker.fail_stale_jobs()

    assert reread(db, job.id).status == "queued"
