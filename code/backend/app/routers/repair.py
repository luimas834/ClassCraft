"""Read whether the published routine still fits today's department data."""

from fastapi import APIRouter
from sqlalchemy import select

from app import errors
from app.deps import CommitteeUser, DbSession
from app.models import Period, RoutineVersion
from app.services.problem_builder import build_problem
from app.services.routine_view import build
from solver import validator
from solver.problem import Placement as SolverPlacement

router = APIRouter(tags=["repair"])


@router.get("/repair/status")
def repair_status(db: DbSession, committee: CommitteeUser) -> dict:
    """Validate the published snapshot against the current data and rules."""
    published = db.scalar(
        select(RoutineVersion).where(RoutineVersion.status == "published")
    )
    if published is None:
        raise errors.conflict(
            "There is no published routine to repair.",
            code="no_published_routine",
        )

    view = build(db, published)
    problem = build_problem(db)
    period_numbers = {
        period.id: period.number for period in db.scalars(select(Period)).all()
    }
    placements = []
    for card in view.get("cards", []):
        placement = card.get("placement")
        if not placement:
            continue
        period_number = period_numbers.get(placement.get("period_id"))
        if period_number is None:
            continue
        placements.append(
            SolverPlacement(
                card_id=str(card["card_id"]),
                day=str(placement["day_id"]),
                start_period=period_number,
                room=(
                    str(placement["room_id"])
                    if placement.get("room_id") is not None
                    else None
                ),
            )
        )

    violations = validator.validate(problem, placements)
    problems = [
        {
            "rule": violation.rule,
            "card_ids": [int(card_id) for card_id in violation.card_ids],
            "day": violation.day,
            "period": violation.period,
            "text": violation.text,
        }
        for violation in violations
    ]
    affected = sorted(
        {
            card_id
            for violation in violations
            for card_id in violation.card_ids
        }
    )
    return {
        "published": {"id": published.id, "name": published.name},
        "problems": problems,
        "affected_card_ids": [int(card_id) for card_id in affected],
    }
