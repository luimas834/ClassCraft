"""Background solver jobs: ask for one, watch it, stop it (Part 6.9).

This router never runs the solver. It writes a row and answers at once; the
worker container picks the row up. That is why a generation can take minutes
without any request waiting for it.
"""

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import errors
from app.audit import log_activity
from app.deps import CommitteeUser, DbSession
from app.models import ConstraintSetting, GenerationJob, RoutineVersion
from app.pagination import Paging, paginate
from app.routers.checks import blocking_errors
from app.schemas.job import JobCreate, JobStop

router = APIRouter(tags=["jobs"])

# A job is still the browser's business while it is in one of these states.
ACTIVE_STATUSES = ("queued", "running")


def _elapsed_seconds(job: GenerationJob) -> int | None:
    """How long the search has been going, or how long it went in the end."""
    if job.started_at is None:
        return None
    ended = job.finished_at or datetime.now(UTC)
    return max(0, int((ended - job.started_at).total_seconds()))


def _job_output(job: GenerationJob, with_detail: bool = True) -> dict[str, Any]:
    """One job in the shape of Part 6.1.

    The list leaves out `explanation` and `repair_summary`, which are large and
    only ever read one job at a time.
    """
    output: dict[str, Any] = {
        "id": job.id,
        "kind": job.kind,
        "status": job.status,
        "outcome": job.outcome,
        "time_limit_seconds": job.time_limit_seconds,
        "elapsed_seconds": _elapsed_seconds(job),
        "progress": job.progress or {},
        "base_version_id": job.base_version_id,
        "result_version_id": job.result_version_id,
        "error": job.error,
        "requested_by": job.requested_by,
        "created_at": job.created_at,
        "started_at": job.started_at,
        "finished_at": job.finished_at,
    }
    if with_detail:
        output["explanation"] = job.explanation
        output["repair_summary"] = job.repair_summary
    return output


def _find_job(db: Session, job_id: int) -> GenerationJob:
    job = db.get(GenerationJob, job_id)
    if job is None:
        raise errors.not_found("This job was not found.")
    return job


def _rule_snapshot(db: Session) -> dict[str, Any]:
    """A copy of every rule setting as it is right now.

    The job keeps it so that a result read next week still says which rules
    made it, even after somebody moved a slider in between.
    """
    rows = db.scalars(select(ConstraintSetting).order_by(ConstraintSetting.code)).all()
    return {
        row.code: {"enabled": row.enabled, "weight": row.weight, "params": row.params or {}}
        for row in rows
    }


@router.post("/jobs", status_code=status.HTTP_201_CREATED)
def create_job(
    body: JobCreate,
    db: DbSession,
    committee: CommitteeUser,
) -> dict:
    """Queue one solver job, unless another one is already waiting or running."""
    if body.kind != "generate":
        # The worker can only generate today, so queuing anything else would
        # leave a row nobody ever picks up.
        raise errors.validation_error(
            {"kind": "Only generation can be started at the moment."},
        )

    # Part 5.9: a search that cannot possibly succeed is not started. The
    # sentences travel with the refusal, so the screen can list them at once.
    problems = blocking_errors(db)
    if problems:
        raise errors.AppError(
            422,
            "check_failed",
            "Fix the errors found by Check data first.",
            fields=None,
            extra={"items": problems},
        )

    base_version = None
    if body.base_version_id is not None:
        base_version = db.get(RoutineVersion, body.base_version_id)
        if base_version is None:
            raise errors.not_found("This routine was not found.")

    job = GenerationJob(
        kind=body.kind,
        status="queued",
        time_limit_seconds=body.time_limit_seconds,
        base_version_id=base_version.id if base_version else None,
        params={
            "use_preferences": body.use_preferences,
            "constraint_settings": _rule_snapshot(db),
        },
        progress={},
        requested_by=committee.id,
    )
    db.add(job)

    log_activity(
        db,
        committee,
        "job.created",
        f"Started a {body.kind} job with a {body.time_limit_seconds} second limit.",
        "job",
        None,
    )

    try:
        db.commit()
    except IntegrityError:
        # The partial unique index of Part 4.2 allows one active job at a
        # time. Two members pressing Generate together land here.
        db.rollback()
        raise errors.conflict(
            "Another generation is already running.",
            code="job_running",
        ) from None

    db.refresh(job)
    return _job_output(job)


@router.get("/jobs/active")
def read_active_job(db: DbSession, committee: CommitteeUser) -> dict | None:
    """The job that is queued or running, or null when nothing is going on."""
    job = db.scalars(
        select(GenerationJob)
        .where(GenerationJob.status.in_(ACTIVE_STATUSES))
        .order_by(GenerationJob.id.desc())
    ).first()
    return _job_output(job) if job else None


@router.get("/jobs")
def list_jobs(db: DbSession, committee: CommitteeUser, paging: Paging) -> dict:
    """One page of past and present jobs, newest first."""
    page = paginate(
        db,
        select(GenerationJob).order_by(GenerationJob.id.desc()),
        paging,
        sortable={"created_at": GenerationJob.created_at, "id": GenerationJob.id},
    )
    page["items"] = [_job_output(job, with_detail=False) for job in page["items"]]
    return page


@router.get("/jobs/{job_id}")
def read_job(job_id: int, db: DbSession, committee: CommitteeUser) -> dict:
    """One job with everything it produced."""
    return _job_output(_find_job(db, job_id))


@router.post("/jobs/{job_id}/stop")
def stop_job(
    job_id: int,
    body: JobStop,
    db: DbSession,
    committee: CommitteeUser,
) -> dict:
    """Ask a running search to end, keeping or throwing away what it found."""
    job = _find_job(db, job_id)

    if job.status not in ACTIVE_STATUSES:
        raise errors.conflict("This job has already ended.")

    # The row is the only message the worker reads: its watcher thread sees
    # the new stop_mode within two seconds and calls stop_search.
    job.stop_mode = body.mode

    # A job that never started has no search to stop, so it ends here.
    if job.status == "queued":
        job.status = "cancelled"
        job.finished_at = datetime.now(UTC)

    db.commit()
    db.refresh(job)
    return _job_output(job)
