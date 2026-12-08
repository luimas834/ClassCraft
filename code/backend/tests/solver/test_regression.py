"""The tests we keep forever: the known instances, solved again every time.

A regression suite is the net under the solver. The tiny instance has one
valid routine and the test compares every card with it. The impossible one
must stay impossible. The full data of the CSE department must keep being
solved inside its budget, with nothing broken and nothing left out.

Most of these take tens of seconds, so they carry the `slow` marker and run in
their own job on GitHub. The quick tests run with `-m "not slow"`.
"""

from collections import defaultdict
from pathlib import Path

import pytest

from solver.loader_json import load_problem
from solver.problem import Placement, Problem
from solver.solve import SolveResult, solve
from solver.validator import score, validate

FIXTURES = Path(__file__).parents[1] / "fixtures"
IUT_DATA = Path(__file__).parents[2] / "app" / "seed_data" / "iut_cse.json"

# Part 5.10 allows sixty seconds for the hard rules on the full data.
TIME_LIMIT = 60.0

# What a thirty-second run reached on the machine `doc/benchmarks.md` names.
#
# This is a guard against the solver getting worse, not a measurement. The
# improving phase is an anytime search: it runs until the clock stops it, so a
# machine with fewer or slower cores gets less done in thirty seconds and
# scores higher through no fault of the code. A CI runner is exactly such a
# machine, which is why the allowance below is wide rather than tight — a
# tight one would make the suite fail on every machine except the laptop the
# number was taken on.
#
# The number that matters is measured deliberately with `make benchmark` on a
# machine the report names. This only catches the preferences breaking.
RECORDED_SCORE = 34
SCORE_ALLOWANCE = 3.0
PREFERENCE_SECONDS = 30.0

pytestmark = pytest.mark.slow


@pytest.fixture(scope="module")
def iut() -> tuple[Problem, SolveResult]:
    """Solve the full data once; every test below reads the same answer."""
    problem, _ = load_problem(IUT_DATA)
    return problem, solve(
        problem,
        time_limit=TIME_LIMIT,
        workers=2,
        use_preferences=False,
    )


@pytest.fixture(scope="module")
def iut_current() -> tuple[Problem, list[Placement]]:
    """The full data together with the routine the department uses today."""
    problem, current = load_problem(IUT_DATA)
    return problem, current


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


def test_the_routine_the_department_uses_today_breaks_no_rule(iut_current):
    """The data we were given must itself be valid, or the rules are wrong."""
    problem, current = iut_current

    assert len(current) == 307
    assert validate(problem, current, problem.settings) == []


@pytest.mark.parametrize(
    ("name", "budget"),
    [("tiny.json", 1.0), ("medium.json", 10.0)],
)
def test_a_known_instance_stays_solvable_inside_its_budget(name, budget):
    problem, _ = load_problem(FIXTURES / name)

    result = solve(problem, time_limit=budget, workers=2, use_preferences=False)

    assert result.outcome in ("optimal", "feasible")
    assert result.wall_time < budget
    assert len(result.placements) == len(problem.cards)
    assert validate(problem, list(result.placements), problem.settings) == []


def test_the_impossible_instance_stays_impossible():
    """One teacher owes more periods than the single day they are free holds.

    Only the outcome is checked here. The sentences that explain why come
    with the conflict explanation, which is a later iteration.
    """
    problem, _ = load_problem(FIXTURES / "impossible.json")

    result = solve(problem, time_limit=10.0, workers=2, use_preferences=False)

    assert result.outcome == "infeasible"
    assert result.placements == ()


def test_the_preferences_reach_the_score_we_recorded():
    """A thirty-second run must be valid, and much nicer than the hand-made one."""
    problem, current = load_problem(IUT_DATA)

    result = solve(problem, time_limit=PREFERENCE_SECONDS, workers=2)
    by_hand = score(problem, current, problem.settings).total

    # These two are about the code and hold on any machine.
    assert result.score is not None
    assert validate(problem, list(result.placements), problem.settings) == []
    # Generating must beat the routine the department made by hand, or there
    # would be no reason to run it at all. On the recorded machine it is 34
    # against 241, so there is a great deal of room in this.
    assert result.score < by_hand

    # This one is about the machine as much as the code, so it is loose. See
    # the note on SCORE_ALLOWANCE.
    assert result.score <= RECORDED_SCORE * SCORE_ALLOWANCE, (
        f"scored {result.score} in {PREFERENCE_SECONDS:.0f} s; "
        f"{RECORDED_SCORE} was recorded and the hand-made routine scores {by_hand}. "
        "A slower machine can explain some of this — re-measure with `make benchmark`."
    )


def test_the_same_seed_and_one_worker_give_the_same_answer_twice():
    """Determinism, so a failing test can be reproduced instead of guessed at.

    One worker and a fixed seed, because several workers race each other and
    whichever answers first decides the result.

    The preferences are switched off, and that is the point of the test rather
    than a shortcut. The improving phase is an anytime search: it keeps
    looking until the clock runs out, so where it stops depends on how busy
    the machine was, and two runs of it can disagree however equal their seeds
    are. The feasibility phase stops when it has *proved* its answer, so it is
    reproducible, and that is what a failing test needs in order to be looked
    into at all.
    """
    problem, _ = load_problem(FIXTURES / "medium.json")

    first = solve(problem, time_limit=20.0, workers=1, seed=1, use_preferences=False)
    second = solve(problem, time_limit=20.0, workers=1, seed=1, use_preferences=False)

    assert first.outcome == second.outcome == "optimal"
    assert _as_rows(first) == _as_rows(second)
    # The same routine must of course cost the same, whoever asks.
    settings = problem.settings
    assert (
        score(problem, list(first.placements), settings).total
        == score(problem, list(second.placements), settings).total
    )


def _as_rows(result: SolveResult) -> list[tuple]:
    """One comparable row per placed card."""
    return sorted(
        (item.card_id, item.day, item.start_period, item.room) for item in result.placements
    )


def _days_away(problem: Problem) -> dict[str, set[str]]:
    """The whole days each teacher is unavailable on."""
    away: dict[str, set[str]] = defaultdict(set)
    for entry in problem.time_off:
        if entry.entity_type == "teacher" and entry.period is None and not entry.preferred:
            away[entry.entity_id].add(entry.day)
    return away
