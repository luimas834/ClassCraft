"""Runs one generation job from start to finish and writes down what happened.

A job is a row in `generation_jobs`. This module is the only thing that moves
that row through the life cycle of Part 3.3: queued, running, and then
finished, cancelled or failed. Every write is its own short transaction, so
the browser asking "how far are you?" always reads a settled row.
"""

import logging
from collections.abc import Callable
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import GenerationJob, RoutineVersion, User
from app.services.problem_builder import build_problem, save_result
from solver.solve import SolveResult, solve

logger = logging.getLogger(__name__)

# A session maker: called with no arguments, it hands back a fresh session.
DbFactory = Callable[[], Session]

# Outcomes that come with a routine worth keeping.
_WITH_A_ROUTINE = ("optimal", "feasible")

# What a member reads when something went wrong inside the solver. The real
# traceback goes to the log, because it means nothing to a committee member.
_FAILED_MESSAGE = "Something went wrong while generating. Please try again."


def _now() -> datetime:
    """The present moment, in UTC, the way every stored time is."""
    return datetime.now(UTC)


def _claim(db_factory: DbFactory, job_id: int) -> bool:
    """Mark the job as running. False when it is not ours to run.

    The row is locked while it is read, and a lock somebody else holds is
    skipped rather than waited for. Reading and marking therefore happen in
    one step, so two workers can never both believe the job is theirs.
    """
    db = db_factory()
    try:
        job = db.scalars(
            select(GenerationJob)
            .where(GenerationJob.id == job_id)
            .with_for_update(skip_locked=True)
        ).first()
        if job is None or job.status != "queued":
            return False

        if job.kind != "generate":
            # Explaining and repairing arrive in IT-51 and IT-61. Until then a
            # job of that kind is left queued rather than run wrongly.
            logger.info("Job %s is of kind %s, which this runner cannot do.", job_id, job.kind)
            return False

        job.status = "running"
        job.started_at = _now()
        job.heartbeat_at = _now()
        job.progress = {"phase": "building"}
        db.commit()
        return True
    finally:
        db.close()


def _write_progress(db_factory: DbFactory, job_id: int, progress: dict) -> None:
    """Store what the job is doing now, and say that it is still alive."""
    db = db_factory()
    try:
        job = db.get(GenerationJob, job_id)
        if job is None:
            return
        job.progress = progress
        job.heartbeat_at = _now()
        db.commit()
    finally:
        db.close()


def _heartbeat_and_stop_mode(db_factory: DbFactory, job_id: int) -> str | None:
    """Say the job is alive, and report whether somebody asked it to stop.

    The solver calls this every two seconds from its watcher thread, which is
    the heartbeat of Part 3.3 and the stop check in one reading of the row.
    """
    db = db_factory()
    try:
        job = db.get(GenerationJob, job_id)
        if job is None:
            return "discard"
        job.heartbeat_at = _now()
        mode = job.stop_mode
        db.commit()
        return mode
    finally:
        db.close()


def _settle(
    db_factory: DbFactory,
    job_id: int,
    status: str,
    outcome: str | None = None,
    version: RoutineVersion | None = None,
    error: str | None = None,
) -> None:
    """Write the last word on this job: how it ended and what it produced."""
    db = db_factory()
    try:
        job = db.get(GenerationJob, job_id)
        if job is None:
            return
        job.status = status
        job.outcome = outcome
        job.error = error
        job.result_version_id = version.id if version is not None else None
        job.finished_at = _now()
        job.heartbeat_at = _now()
        db.commit()
    finally:
        db.close()


def _save_the_routine(
    db_factory: DbFactory,
    job_id: int,
    result: SolveResult,
) -> RoutineVersion:
    """Write the routine the solver found as a new draft version."""
    db = db_factory()
    try:
        job = db.get(GenerationJob, job_id)
        asked_by = db.get(User, job.requested_by)
        version = save_result(db, result, job=job, user=asked_by)
        db.commit()
        return version
    finally:
        db.close()


def _generate(db_factory: DbFactory, job_id: int) -> None:
    """The three phases of a generate job, in the order of Part 3.3."""
    # Phase 1: read the tables and turn them into the solver's own shape.
    db = db_factory()
    try:
        job = db.get(GenerationJob, job_id)
        time_limit = float(job.time_limit_seconds)
        use_preferences = bool((job.params or {}).get("use_preferences", True))
        # Generating from a draft keeps whatever the committee locked in it.
        problem = build_problem(db, base_version_id=job.base_version_id)
    finally:
        db.close()

    # Somebody may have pressed Cancel while we were reading.
    asked_already = _heartbeat_and_stop_mode(db_factory, job_id)
    if asked_already is not None:
        _settle(db_factory, job_id, "cancelled")
        return

    # Phase 2 looks for a routine that breaks no hard rule, and phase 3
    # spends whatever time is left making it nicer. `solve` runs both and
    # reports which one it is in, so the screen can say so.
    _write_progress(db_factory, job_id, {"phase": "searching", "solutions": 0})
    result = solve(
        problem,
        time_limit=time_limit,
        use_preferences=use_preferences,
        on_progress=lambda update: _write_progress(db_factory, job_id, update),
        should_stop=lambda: _heartbeat_and_stop_mode(db_factory, job_id),
    )

    _finish(db_factory, job_id, result)


def _finish(db_factory: DbFactory, job_id: int, result: SolveResult) -> None:
    """Turn what the solver returned into the last state of the job row."""
    # Cancel throws the work away whatever was found.
    if result.stopped_by == "discard":
        _settle(db_factory, job_id, "cancelled")
        return

    found_a_routine = result.outcome in _WITH_A_ROUTINE and bool(result.placements)

    # "Stop and keep best" only finishes when there is in fact a best to keep.
    if result.stopped_by == "keep" and not found_a_routine:
        _settle(db_factory, job_id, "cancelled")
        return

    if not found_a_routine:
        _settle(db_factory, job_id, "finished", outcome=result.outcome)
        return

    version = _save_the_routine(db_factory, job_id, result)
    _settle(db_factory, job_id, "finished", outcome=result.outcome, version=version)


def _fail(db_factory: DbFactory, job_id: int, trouble: Exception) -> None:
    """Record a failure, and keep the detail in the log where it belongs."""
    logger.exception("Generation job %s failed.", job_id, exc_info=trouble)
    _settle(db_factory, job_id, "failed", error=_FAILED_MESSAGE)


def run_job(db_factory: DbFactory, job_id: int) -> None:
    """Run one job to its end. Never raises: the row carries the answer."""
    if not _claim(db_factory, job_id):
        return

    try:
        _generate(db_factory, job_id)
    except Exception as trouble:  # noqa: BLE001 - a job must never crash the worker
        _fail(db_factory, job_id, trouble)
