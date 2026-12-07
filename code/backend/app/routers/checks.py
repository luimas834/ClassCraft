"""Check data: the quick tests that run before a generation (Part 6.8).

The answer is kept as an activity row, so the dashboard can say when the data
was last checked and what came out, without a table of its own.
"""

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit import log_activity
from app.deps import CommitteeUser, DbSession
from app.models import AuditLog, User
from app.services.problem_builder import build_problem
from solver.precheck import CheckItem, count_levels, run_checks

router = APIRouter(tags=["checks"])

# The action name of the activity row that holds the last check.
CHECK_ACTION = "checks.run"


def _item_output(item: CheckItem) -> dict[str, Any]:
    return {"code": item.code, "level": item.level, "sentence": item.sentence, "fix": item.fix}


def run_and_store(db: Session, user: User | None) -> dict[str, Any]:
    """Run every test on today's data and remember the answer."""
    items = run_checks(build_problem(db))
    counts = count_levels(items)
    ran_at = datetime.now(UTC)

    summary = f"Checked the data: {counts['errors']} errors, {counts['warnings']} warnings."
    log_activity(db, user, CHECK_ACTION, summary, "check", None, detail=counts)
    db.commit()

    return {**counts, "items": [_item_output(item) for item in items], "ran_at": ran_at}


def last_check(db: Session) -> dict[str, Any] | None:
    """What the last check found, or None when nobody has run one yet."""
    row = db.scalars(
        select(AuditLog).where(AuditLog.action == CHECK_ACTION).order_by(AuditLog.id.desc())
    ).first()
    if row is None:
        return None

    counts = row.detail or {}
    return {
        "errors": counts.get("errors", 0),
        "warnings": counts.get("warnings", 0),
        "ran_at": row.created_at,
    }


def blocking_errors(db: Session) -> list[dict[str, Any]]:
    """The findings that must be fixed before the solver is worth asking."""
    return [_item_output(item) for item in run_checks(build_problem(db)) if item.level == "error"]


@router.post("/checks/run")
def run_the_checks(db: DbSession, committee: CommitteeUser) -> dict:
    """Test the data and list what is wrong, each with a place to fix it."""
    return run_and_store(db, committee)
