"""Runs generation and explanation jobs from start to finish."""

import logging
from collections.abc import Callable
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import GenerationJob, RoutineVersion, User
from app.services.problem_builder import (
    build_problem,
    save_result,
    settings_from_snapshot,
)
from solver.explain import RULE_DESCRIPTIONS, explain_infeasibility
from solver.solve import SolveResult, solve

logger = logging.getLogger(__name__)

DbFactory = Callable[[], Session]

_WITH_A_ROUTINE = ("optimal", "feasible")
_FAILED_MESSAGE = "Something went wrong while generating. Please try again."


def _now() -> datetime:
    return datetime.now(UTC)


def _claim(db_factory: DbFactory, job_id: int) -> bool:
    """Claim a supported queued job."""
    db = db_factory()
    try:
        job = db.scalars(
            select(GenerationJob)
            .where(GenerationJob.id == job_id)
            .with_for_update(skip_locked=True)
        ).first()

        if job is None or job.status != "queued":
            return False

        if job.kind not in ("generate", "explain"):
            logger.info(
                "Job %s is of unsupported kind %s.",
                job_id,
                job.kind,
            )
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
    explanation: dict | None = None,
) -> None:
    """Persist the final job state and any explanation."""
    db = db_factory()
    try:
        job = db.get(GenerationJob, job_id)
        if job is None:
            return

        job.status = status
        job.outcome = outcome
        job.error = error
        job.result_version_id = version.id if version is not None else None

        if explanation is not None:
            job.explanation = explanation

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
    """Run the existing generation workflow."""
    db = db_factory()
    try:
        job = db.get(GenerationJob, job_id)
        time_limit = float(job.time_limit_seconds)
        use_preferences = bool((job.params or {}).get("use_preferences", True))
        problem = build_problem(db, base_version_id=job.base_version_id)
    finally:
        db.close()

    asked_already = _heartbeat_and_stop_mode(db_factory, job_id)
    if asked_already is not None:
        _settle(db_factory, job_id, "cancelled")
        return

    _write_progress(db_factory, job_id, {"phase": "searching", "solutions": 0})

    result = solve(
        problem,
        time_limit=time_limit,
        use_preferences=use_preferences,
        on_progress=lambda update: _write_progress(db_factory, job_id, update),
        should_stop=lambda: _heartbeat_and_stop_mode(db_factory, job_id),
    )

    _finish(db_factory, job_id, result)


def _explain(db_factory: DbFactory, job_id: int) -> None:
    """Diagnose infeasibility without creating a routine version."""
    db = db_factory()
    try:
        job = db.get(GenerationJob, job_id)
        time_limit = float(job.time_limit_seconds)
        params = job.params or {}

        settings = settings_from_snapshot(params.get("constraint_settings"))

        problem = build_problem(
            db,
            settings=settings,
            base_version_id=job.base_version_id,
        )
    finally:
        db.close()

    if _heartbeat_and_stop_mode(db_factory, job_id) == "discard":
        _settle(db_factory, job_id, "cancelled")
        return

    _write_progress(db_factory, job_id, {"phase": "explaining"})

    result = explain_infeasibility(
        problem,
        settings=problem.settings,
        time_limit=min(time_limit, 10.0),
        minimize=True,
    )

    if _heartbeat_and_stop_mode(db_factory, job_id) == "discard":
        _settle(db_factory, job_id, "cancelled")
        return

    affected_cards = [
        {
            "card_id": card.id,
            "lesson_id": card.lesson,
            "course_code": card.course_code,
        }
        for card in problem.cards
        if card.id in result.domain_empty_cards
    ]

    explanation = {
        "status": result.status,
        "conflict_rules": list(result.conflict_rules),
        "domain_empty_cards": list(result.domain_empty_cards),
        "affected_cards": affected_cards,
        "rule_details": [
            {
                "code": rule,
                "description": RULE_DESCRIPTIONS[rule],
            }
            for rule in result.conflict_rules
            if rule in RULE_DESCRIPTIONS
        ],
        "message": result.message,
        "is_minimal": result.is_minimal,
    }

    if result.status in ("infeasible", "domain_infeasible"):
        outcome = "infeasible"
    elif result.status == "feasible":
        outcome = "feasible"
    else:
        outcome = "no_solution"

    _settle(
        db_factory,
        job_id,
        "finished",
        outcome=outcome,
        explanation=explanation,
    )


def _finish(db_factory: DbFactory, job_id: int, result: SolveResult) -> None:
    """Finish a generation job and save a routine when one was found."""
    if result.stopped_by == "discard":
        _settle(db_factory, job_id, "cancelled")
        return

    found_a_routine = result.outcome in _WITH_A_ROUTINE and bool(result.placements)

    if result.stopped_by == "keep" and not found_a_routine:
        _settle(db_factory, job_id, "cancelled")
        return

    if not found_a_routine:
        _settle(db_factory, job_id, "finished", outcome=result.outcome)
        return

    version = _save_the_routine(db_factory, job_id, result)
    _settle(db_factory, job_id, "finished", outcome=result.outcome, version=version)


def _fail(db_factory: DbFactory, job_id: int, trouble: Exception) -> None:
    logger.exception("Solver job %s failed.", job_id, exc_info=trouble)
    _settle(db_factory, job_id, "failed", error=_FAILED_MESSAGE)


def run_job(db_factory: DbFactory, job_id: int) -> None:
    """Run one supported job. Errors are recorded on the job row."""
    if not _claim(db_factory, job_id):
        return

    try:
        db = db_factory()
        try:
            job = db.get(GenerationJob, job_id)
            kind = job.kind if job is not None else None
        finally:
            db.close()

        if kind == "generate":
            _generate(db_factory, job_id)
        elif kind == "explain":
            _explain(db_factory, job_id)
    except Exception as trouble:  # noqa: BLE001
        _fail(db_factory, job_id, trouble)
