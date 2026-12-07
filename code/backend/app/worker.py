"""The second program: it takes solver jobs off the table and runs them.

The API only writes a row and answers. This loop is what actually searches, in
its own container, so a generation that takes two minutes blocks nobody. Start
it with `python -m app.worker`; `make restart-worker` restarts it after a
change to the solver.
"""

import logging
import signal
import sys
import time
from datetime import UTC, datetime, timedelta
from types import FrameType

from sqlalchemy import select

from app.config import settings
from app.database import SessionLocal
from app.models import GenerationJob
from app.services.job_runner import run_job

logger = logging.getLogger(__name__)

# Part 3.3: a running job whose worker has been quiet for this long is taken
# to be dead. The worker writes its heartbeat every five seconds, so thirty
# leaves plenty of room for a slow moment before anything is declared lost.
STALE_AFTER_SECONDS = 30

# What a member reads about a job that was running when the worker stopped.
RESTART_MESSAGE = "The worker restarted. Please run it again."


class _StopRequest:
    """Remembers that the container was asked to shut down.

    Docker sends SIGTERM and then waits. Rather than dropping a job half way,
    the flag is set and the loop leaves after the turn it is in.
    """

    def __init__(self) -> None:
        self.asked = False

    def listen(self) -> None:
        signal.signal(signal.SIGTERM, self._remember)
        signal.signal(signal.SIGINT, self._remember)

    def _remember(self, number: int, frame: FrameType | None) -> None:
        logger.info("Signal %s received. Finishing this turn, then stopping.", number)
        self.asked = True


def fail_stale_jobs() -> int:
    """Mark jobs whose worker died as failed. Returns how many were found.

    Without this, a job that was running when the container stopped would say
    "running" for ever and block every later job, because only one may be
    active at a time.
    """
    cutoff = datetime.now(UTC) - timedelta(seconds=STALE_AFTER_SECONDS)
    db = SessionLocal()
    try:
        stale = db.scalars(
            select(GenerationJob).where(
                GenerationJob.status == "running",
                # A job that never wrote a heartbeat died before its first one.
                (GenerationJob.heartbeat_at.is_(None)) | (GenerationJob.heartbeat_at < cutoff),
            )
        ).all()

        for job in stale:
            job.status = "failed"
            job.error = RESTART_MESSAGE
            job.finished_at = datetime.now(UTC)
            logger.warning("Job %s was still running at start-up. Marked as failed.", job.id)

        db.commit()
        return len(stale)
    finally:
        db.close()


def claim_next_job() -> int | None:
    """The id of one waiting job, or None when there is nothing to do.

    `skip_locked` means a row another worker is already holding is passed
    over instead of waited for, so two workers never take the same job.
    """
    db = SessionLocal()
    try:
        job = db.scalars(
            select(GenerationJob)
            .where(GenerationJob.status == "queued")
            .order_by(GenerationJob.id)
            .limit(1)
            .with_for_update(skip_locked=True)
        ).first()
        return job.id if job else None
    finally:
        db.close()


def run_one_turn() -> bool:
    """Look for work and do it. True when a job was run, False when idle."""
    job_id = claim_next_job()
    if job_id is None:
        return False

    logger.info("Running job %s.", job_id)
    run_job(SessionLocal, job_id)
    logger.info("Job %s is done.", job_id)
    return True


def main() -> None:
    """Clean up after the last run, then wait for work until asked to stop."""
    logging.basicConfig(
        level=settings.log_level.upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    stop = _StopRequest()
    stop.listen()

    fail_stale_jobs()
    logger.info("Worker started, waiting for jobs.")

    while not stop.asked:
        try:
            did_something = run_one_turn()
        except Exception:  # noqa: BLE001 - one bad job must not end the worker
            logger.exception("A turn of the worker loop failed.")
            did_something = False

        # Only an idle turn waits. After a job there may be another one queued
        # behind it, and the committee should not wait two seconds for it.
        if not did_something:
            time.sleep(settings.worker_poll_seconds)

    logger.info("Worker stopped.")


if __name__ == "__main__":
    main()
    sys.exit(0)
