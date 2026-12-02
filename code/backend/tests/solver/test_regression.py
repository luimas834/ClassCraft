"""The slow tests: the solver on the complete IUT data of the CSE department.

These take tens of seconds, so every test here carries the `slow` marker and
runs in its own job on GitHub. The quick tests run with `-m "not slow"`.
"""

from collections import defaultdict
from pathlib import Path

import pytest

from solver.loader_json import load_problem
from solver.problem import Problem
from solver.solve import SolveResult, solve
from solver.validator import validate

IUT_DATA = Path(__file__).parents[2] / "app" / "seed_data" / "iut_cse.json"

# Part 5.10 allows sixty seconds for the hard rules on the full data.
TIME_LIMIT = 60.0

pytestmark = pytest.mark.slow


@pytest.fixture(scope="module")
def iut() -> tuple[Problem, SolveResult]:
    """Solve the full data once; every test below reads the same answer."""
    problem, _ = load_problem(IUT_DATA)
    return problem, solve(problem, time_limit=TIME_LIMIT, workers=2)


def test_the_full_iut_data_is_solved_inside_the_time_limit(iut):
    _problem, result = iut

    assert result.outcome in ("optimal", "feasible")
    assert result.wall_time < TIME_LIMIT


def test_every_one_of_the_307_cards_is_placed(iut):
    problem, result = iut
    placed = sorted(item.card_id for item in result.placements)

    assert len(problem.cards) == 307
    assert placed == sorted(card.id for card in problem.cards)


def test_the_validator_finds_nothing_broken(iut):
    problem, result = iut

    assert validate(problem, list(result.placements), problem.settings) == []


def test_the_eighteen_fixed_cards_did_not_move(iut):
    problem, result = iut
    placed = {item.card_id: item for item in result.placements}
    fixed = [card for card in problem.cards if card.fixed_day is not None]

    assert len(fixed) == 18
    for card in fixed:
        placement = placed[card.id]
        assert (placement.day, placement.start_period) == (card.fixed_day, card.fixed_period)


def test_teachers_from_other_departments_teach_only_on_their_own_days(iut):
    problem, result = iut
    away = _days_away(problem)
    cards = {card.id: card for card in problem.cards}

    for item in result.placements:
        for teacher in cards[item.card_id].teachers:
            assert item.day not in away[teacher]


def _days_away(problem: Problem) -> dict[str, set[str]]:
    """The whole days each teacher is unavailable on."""
    away: dict[str, set[str]] = defaultdict(set)
    for entry in problem.time_off:
        if entry.entity_type == "teacher" and entry.period is None and not entry.preferred:
            away[entry.entity_id].add(entry.day)
    return away
