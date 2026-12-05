"""Tests for running one generation job from start to finish."""

from collections.abc import Callable
from time import monotonic

import pytest
from sqlalchemy import select
from sqlalchemy.engine import Connection
from sqlalchemy.orm import Session, sessionmaker

from app.models import Day, GenerationJob, Period, Placement, RoutineVersion, Teacher, TimeOff
from app.services import job_runner
from app.services.job_runner import run_job
from app.services.seed import DATASETS, SEED_DATA_DIR, ensure_default_grid, load_dataset
from solver.solve import SolveResult

DEMO = SEED_DATA_DIR / DATASETS["demo"]
IUT = SEED_DATA_DIR / DATASETS["iut"]

# The smallest limit the table allows. Part 3.3 fixes the range at 10 to 600
# seconds, so a job can never be given less than this.
SHORTEST_LIMIT = 10


@pytest.fixture()
def db_factory(connection: Connection) -> Callable[[], Session]:
    """Hands out fresh sessions on the test connection, as the worker does.

    The runner opens and closes a session per write, so the test cannot pass
    it the one session the other fixtures share.
    """
    return sessionmaker(bind=connection, autoflush=False, expire_on_commit=False)


@pytest.fixture()
def demo(db: Session) -> Session:
    """A database holding the demo department."""
    ensure_default_grid(db)
    load_dataset(db, DEMO)
    db.commit()
    return db


def make_job(db: Session, requested_by: int, **changes) -> GenerationJob:
    """A queued generate job, with the smallest time limit unless told."""
    values = {
        "kind": "generate",
        "status": "queued",
        "time_limit_seconds": SHORTEST_LIMIT,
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
    """Read the job row again, forgetting anything held in memory."""
    db.expire_all()
    return db.get(GenerationJob, job_id)


def test_a_job_on_the_demo_data_finishes_with_a_routine(
    demo: Session, db_factory, committee
) -> None:
    job = make_job(demo, committee.id)

    run_job(db_factory, job.id)

    done = reread(demo, job.id)
    assert done.status == "finished"
    assert done.outcome in ("optimal", "feasible")
    assert done.result_version_id is not None
    assert done.started_at is not None
    assert done.finished_at is not None


def test_the_routine_a_job_saves_holds_every_card(demo: Session, db_factory, committee) -> None:
    job = make_job(demo, committee.id)

    run_job(db_factory, job.id)

    done = reread(demo, job.id)
    version = demo.get(RoutineVersion, done.result_version_id)
    placed = demo.scalars(select(Placement).where(Placement.version_id == version.id)).all()

    assert version.status == "draft"
    assert version.source == "generated"
    assert version.job_id == job.id
    assert len(placed) == 30


def test_the_last_progress_says_which_phase_it_reached(
    demo: Session, db_factory, committee
) -> None:
    job = make_job(demo, committee.id)

    run_job(db_factory, job.id)

    assert reread(demo, job.id).progress.get("phase") == "searching"


def test_impossible_data_finishes_as_infeasible_with_no_routine(
    demo: Session, db_factory, committee
) -> None:
    """A teacher with no free period at all makes the week impossible."""
    # NI starts with no time off at all, so every cell below is a new row.
    teacher = demo.scalars(select(Teacher).where(Teacher.code == "NI")).one()
    days = demo.scalars(select(Day).where(Day.is_active.is_(True))).all()
    periods = demo.scalars(select(Period)).all()

    for day in days:
        for period in periods:
            demo.add(
                TimeOff(
                    teacher_id=teacher.id,
                    day_id=day.id,
                    period_id=period.id,
                    status="unavailable",
                )
            )
    demo.commit()

    job = make_job(demo, committee.id)
    run_job(db_factory, job.id)

    done = reread(demo, job.id)
    assert done.status == "finished"
    assert done.outcome == "infeasible"
    assert done.result_version_id is None


def test_cancel_before_the_search_gives_a_cancelled_job(
    demo: Session, db_factory, committee
) -> None:
    job = make_job(demo, committee.id, stop_mode="discard")

    run_job(db_factory, job.id)

    done = reread(demo, job.id)
    assert done.status == "cancelled"
    assert done.result_version_id is None
    assert done.outcome is None


def test_cancel_while_searching_throws_the_routine_away(
    demo: Session, db_factory, committee, monkeypatch
) -> None:
    """Even a finished search is discarded when the answer was Cancel."""
    job = make_job(demo, committee.id)

    def stopped_with_discard(*_args, **keywords) -> SolveResult:
        # Pretend the watcher thread caught a Cancel just as a routine landed.
        return SolveResult("feasible", (), 0.5, "discard")

    monkeypatch.setattr(job_runner, "solve", stopped_with_discard)
    run_job(db_factory, job.id)

    done = reread(demo, job.id)
    assert done.status == "cancelled"
    assert done.result_version_id is None


def test_stop_and_keep_with_nothing_found_is_also_cancelled(
    demo: Session, db_factory, committee, monkeypatch
) -> None:
    job = make_job(demo, committee.id)

    def stopped_with_nothing(*_args, **keywords) -> SolveResult:
        return SolveResult("no_solution", (), 0.5, "keep")

    monkeypatch.setattr(job_runner, "solve", stopped_with_nothing)
    run_job(db_factory, job.id)

    assert reread(demo, job.id).status == "cancelled"


def test_a_crash_inside_the_solver_fails_the_job(
    demo: Session, db_factory, committee, monkeypatch
) -> None:
    job = make_job(demo, committee.id)

    def explode(*_args, **keywords) -> SolveResult:
        raise RuntimeError("the model is wrong")

    monkeypatch.setattr(job_runner, "solve", explode)
    run_job(db_factory, job.id)

    done = reread(demo, job.id)
    assert done.status == "failed"
    assert done.error
    # The member reads a sentence, not a Python traceback.
    assert "RuntimeError" not in done.error
    assert done.result_version_id is None


def test_time_ran_out_with_nothing_found_reports_no_solution(
    demo: Session, db_factory, committee, monkeypatch
) -> None:
    job = make_job(demo, committee.id)

    def ran_out(*_args, **keywords) -> SolveResult:
        return SolveResult("no_solution", (), float(SHORTEST_LIMIT))

    monkeypatch.setattr(job_runner, "solve", ran_out)
    run_job(db_factory, job.id)

    done = reread(demo, job.id)
    assert done.status == "finished"
    assert done.outcome == "no_solution"
    assert done.result_version_id is None


def test_a_job_that_is_not_queued_is_left_alone(demo: Session, db_factory, committee) -> None:
    job = make_job(demo, committee.id, status="finished", outcome="optimal")

    run_job(db_factory, job.id)

    assert reread(demo, job.id).status == "finished"


def test_a_job_this_runner_cannot_do_is_left_queued(demo: Session, db_factory, committee) -> None:
    """Explaining and repairing are built later; their jobs must not be run."""
    job = make_job(demo, committee.id, kind="explain")

    run_job(db_factory, job.id)

    assert reread(demo, job.id).status == "queued"


def test_the_time_limit_stops_the_search_at_full_size(db: Session, db_factory, committee) -> None:
    """At full size the job obeys its limit and settles truthfully.

    The whole department needs roughly as long as the shortest limit the table
    allows, so whether a routine is found in ten seconds depends on the
    machine. This test therefore does not bet on which of the two happens; it
    checks what must hold either way: the job ends, it ends inside a bounded
    time, and it has a saved routine exactly when it says it found one.
    """
    ensure_default_grid(db)
    load_dataset(db, IUT)
    db.commit()

    job = make_job(db, committee.id, time_limit_seconds=SHORTEST_LIMIT)
    started = monotonic()
    run_job(db_factory, job.id)
    seconds = monotonic() - started

    done = reread(db, job.id)
    assert done.status == "finished"
    assert done.outcome in ("optimal", "feasible", "infeasible", "no_solution")

    found_a_routine = done.outcome in ("optimal", "feasible")
    assert (done.result_version_id is not None) is found_a_routine

    # Reading the tables and saving take their own time, so the limit is not
    # the whole story; what matters is that the search does stop.
    assert seconds < SHORTEST_LIMIT * 4


@pytest.mark.slow
def test_the_whole_department_generates_end_to_end(db: Session, db_factory, committee) -> None:
    """Full size with enough time: 307 cards placed and saved as a draft."""
    ensure_default_grid(db)
    load_dataset(db, IUT)
    db.commit()

    job = make_job(db, committee.id, time_limit_seconds=120)
    run_job(db_factory, job.id)

    done = reread(db, job.id)
    assert done.status == "finished"
    assert done.outcome in ("optimal", "feasible")

    placed = db.scalars(
        select(Placement).where(Placement.version_id == done.result_version_id)
    ).all()
    assert len(placed) == 307
