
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

    # The demo data is small, so the search gets past placing the cards and
    # spends the rest of its time improving them.
    assert reread(demo, job.id).progress.get("phase") == "improving"


def test_a_job_that_asks_for_no_preferences_stops_after_placing(
    demo: Session, db_factory, committee
) -> None:
    job = make_job(demo, committee.id, params={"use_preferences": False})

    run_job(db_factory, job.id)

    finished = reread(demo, job.id)
    assert finished.progress.get("phase") == "searching"
    assert db_factory().get(RoutineVersion, finished.result_version_id).score is None


def test_a_generated_routine_carries_its_score_and_the_breakdown(
    demo: Session, db_factory, committee
) -> None:
    job = make_job(demo, committee.id)

    run_job(db_factory, job.id)

    version = db_factory().get(RoutineVersion, reread(demo, job.id).result_version_id)
    assert version.score is not None
    assert sorted(version.score_detail) == ["S1", "S2", "S3", "S4"]
    # The total is the weighted sum of the four parts.
    assert version.score == sum(
        part["penalty"] * part["weight"] for part in version.score_detail.values()
    )


def test_locked_cards_of_a_draft_stay_where_they_are(demo: Session, db_factory, committee) -> None:
    """Generating from a draft must leave its locked cards alone."""
    first = make_job(demo, committee.id)
    run_job(db_factory, first.id)
    draft_id = reread(demo, first.id).result_version_id

    db = db_factory()
    try:
        pinned = db.scalars(
            select(Placement).where(Placement.version_id == draft_id).order_by(Placement.card_id)
        ).all()[:3]
        for placement in pinned:
            placement.is_locked = True
        kept = {row.card_id: (row.day_id, row.period_id, row.room_id) for row in pinned}
        db.commit()
    finally:
        db.close()

    second = make_job(demo, committee.id, base_version_id=draft_id)
    run_job(db_factory, second.id)

    db = db_factory()
    try:
        again = db.scalars(
            select(Placement).where(
                Placement.version_id == reread(demo, second.id).result_version_id
            )
        ).all()
        where = {row.card_id: (row.day_id, row.period_id, row.room_id) for row in again}
    finally:
        db.close()

    assert len(kept) == 3
    for card_id, slot in kept.items():
        assert where[card_id] == slot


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
    """Repair jobs are not supported by this runner yet."""
    job = make_job(demo, committee.id, kind="repair")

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
    assert done.status == "finished", done.error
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


def test_an_explain_job_saves_its_explanation_without_creating_a_routine(
    demo: Session, db_factory, committee
) -> None:
    job = make_job(demo, committee.id, kind="explain")

    run_job(db_factory, job.id)

    done = reread(demo, job.id)

    assert done.status == "finished"
    assert done.outcome == "feasible"
    assert done.explanation is not None
    assert done.explanation["status"] == "feasible"
    assert done.result_version_id is None
