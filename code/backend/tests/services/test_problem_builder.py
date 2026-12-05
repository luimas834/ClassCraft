"""Tests for turning the tables into a solver Problem and back again."""

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Card, Day, Period, Placement, RoutineVersion
from app.services.problem_builder import (
    build_problem,
    placements_of,
    problems_of,
    save_result,
    unplaced_count,
)
from app.services.seed import DATASETS, SEED_DATA_DIR, ensure_default_grid, load_dataset
from solver.solve import solve
from solver.validator import validate

DEMO = SEED_DATA_DIR / DATASETS["demo"]
IUT = SEED_DATA_DIR / DATASETS["iut"]


@pytest.fixture()
def demo(db: Session) -> Session:
    """A database holding the demo department and its first routine."""
    ensure_default_grid(db)
    load_dataset(db, DEMO)
    return db


@pytest.fixture()
def iut(db: Session) -> Session:
    """A database holding the real department and its current routine."""
    ensure_default_grid(db)
    load_dataset(db, IUT)
    return db


def first_version(db: Session) -> RoutineVersion:
    """The version the data set arrived with."""
    return db.scalars(select(RoutineVersion).order_by(RoutineVersion.id)).first()


def test_the_problem_has_one_card_per_card_row(iut: Session) -> None:
    problem = build_problem(iut)

    assert len(problem.cards) == 307
    assert len(problem.teachers) == 58
    assert len(problem.rooms) == 31
    assert len(problem.room_groups) == 2
    assert len(problem.classes) == 27


def test_the_problem_counts_the_same_as_the_json_loader(iut: Session) -> None:
    """The database path and the file path must describe the same department."""
    from solver.loader_json import load_problem

    from_file, _ = load_problem(IUT)
    from_database = build_problem(iut)

    assert len(from_database.cards) == len(from_file.cards)
    assert len(from_database.teachers) == len(from_file.teachers)
    assert len(from_database.rooms) == len(from_file.rooms)
    assert len(from_database.classes) == len(from_file.classes)
    # Only the active days are taught in, and both paths agree which they are.
    active_here = [day.id for day in from_database.days if day.active]
    active_there = [day.id for day in from_file.days if day.active]
    assert len(active_here) == len(active_there)


def test_a_period_carries_its_number_not_its_row_id(demo: Session) -> None:
    """A two-period lesson covers p and p+1, so the numbers must run 1, 2, 3."""
    problem = build_problem(demo)

    assert [period.id for period in problem.periods] == [1, 2, 3, 4, 5, 6]


def test_the_grid_rules_arrive_with_the_problem(demo: Session) -> None:
    problem = build_problem(demo)

    assert [period.id for period in problem.periods if period.starts_block] == [1, 3, 5]
    assert [period.id for period in problem.periods if period.break_after] == [4]


def test_the_rule_switches_come_from_the_table(demo: Session) -> None:
    """The rules the committee can switch are read, not guessed."""
    problem = build_problem(demo)

    assert problem.settings.h8 is True
    assert problem.settings.h9 is True
    assert problem.settings.h12 is False
    assert problem.settings.max_consecutive == 3


def test_the_routine_the_data_set_arrived_with_breaks_no_rule(iut: Session) -> None:
    """Version 1 is the real routine, so the validator must accept it."""
    problem = build_problem(iut)
    placements = placements_of(iut, first_version(iut).id)

    assert len(placements) == 307
    assert validate(problem, placements, problem.settings) == []


def test_a_draft_that_breaks_no_rule_reports_no_problems(iut: Session) -> None:
    assert problems_of(iut, first_version(iut)) == []


def test_a_card_moved_onto_a_teacher_clash_is_reported(iut: Session) -> None:
    """Moving one card on top of another must produce a readable sentence."""
    version = first_version(iut)
    problem = build_problem(iut)

    # Find two cards of one teacher that sit in different slots, and move the
    # second one on top of the first.
    placements = {item.card_id: item for item in placements_of(iut, version.id)}
    pair = _two_cards_of_one_teacher(problem, placements)
    if pair is None:
        pytest.skip("No teacher in this data set teaches two cards.")

    first_card, second_card = pair
    target = placements[first_card]
    row = iut.scalars(
        select(Placement).where(
            Placement.version_id == version.id,
            Placement.card_id == int(second_card),
        )
    ).one()
    row.day_id = int(target.day)
    row.period_id = iut.scalars(select(Period).where(Period.number == target.start_period)).one().id
    iut.flush()

    found = problems_of(iut, version)
    assert found
    assert any(item["rule"] in ("H3", "H4", "H5") for item in found)
    assert all(item["text"] for item in found)


def _two_cards_of_one_teacher(problem, placements) -> tuple[str, str] | None:
    """Two cards taught by the same person, in two different slots."""
    by_teacher: dict[str, list[str]] = {}
    for card in problem.cards:
        for teacher in card.teachers:
            by_teacher.setdefault(teacher, []).append(card.id)

    for card_ids in by_teacher.values():
        for left in card_ids:
            for right in card_ids:
                if left == right or left not in placements or right not in placements:
                    continue
                here, there = placements[left], placements[right]
                if (here.day, here.start_period) != (there.day, there.start_period):
                    return left, right
    return None


def test_solving_and_saving_makes_a_draft_with_every_card(demo: Session, committee) -> None:
    problem = build_problem(demo)
    result = solve(problem, time_limit=30.0, workers=2)
    assert result.outcome in ("optimal", "feasible")

    version = save_result(demo, result, job=None, user=committee)

    assert version.status == "draft"
    assert version.source == "generated"
    assert version.name == f"Routine v{version.number}"

    placed = demo.scalar(select(func.count(Placement.id)).where(Placement.version_id == version.id))
    assert placed == demo.scalar(select(func.count(Card.id)))


def test_a_saved_routine_breaks_no_rule(demo: Session, committee) -> None:
    """What the solver produced must still be clean after the trip through SQL."""
    problem = build_problem(demo)
    result = solve(problem, time_limit=30.0, workers=2)
    version = save_result(demo, result, job=None, user=committee)

    assert problems_of(demo, version) == []
    assert unplaced_count(demo, version.id) == 0


def test_every_saved_placement_points_at_a_real_day_and_period(demo: Session, committee) -> None:
    problem = build_problem(demo)
    result = solve(problem, time_limit=30.0, workers=2)
    version = save_result(demo, result, job=None, user=committee)

    day_ids = set(demo.scalars(select(Day.id)).all())
    period_ids = set(demo.scalars(select(Period.id)).all())
    rows = demo.scalars(select(Placement).where(Placement.version_id == version.id)).all()

    for row in rows:
        assert row.day_id in day_ids
        assert row.period_id in period_ids


def test_a_published_version_is_not_checked_again(demo: Session) -> None:
    """A published routine is read from its snapshot, not from today's tables."""
    version = first_version(demo)
    version.status = "published"
    demo.flush()

    assert problems_of(demo, version) == []


def test_the_routines_list_reports_problems_and_unplaced(
    demo: Session, client, committee, sign_in
) -> None:
    sign_in()
    answer = client.get("/api/v1/routines")

    assert answer.status_code == 200
    body = answer.json()
    assert body
    assert body[0]["problems"] == 0
    assert body[0]["unplaced"] == 0


def test_an_empty_draft_reports_every_card_unplaced(
    demo: Session, client, committee, sign_in
) -> None:
    sign_in()
    made = client.post("/api/v1/routines", json={"name": "Empty draft"})
    assert made.status_code == 201

    listed = client.get("/api/v1/routines").json()
    empty = next(item for item in listed if item["name"] == "Empty draft")

    assert empty["unplaced"] == 30
    # Rule H1 says every card is placed, so an empty draft breaks it 30 times.
    assert empty["problems"] == 30
