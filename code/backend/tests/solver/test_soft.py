"""The four preferences: what each one counts, and what the solver does with them.

Every test here works on a grid small enough to count by hand, so the expected
number is worked out from the rules and not from what the code happens to
return. The last few tests check the one property that matters most: the model
and the validator must always put the same price on the same routine.
"""

from pathlib import Path

import pytest

from solver.loader_json import load_problem
from solver.problem import (
    Audience,
    Card,
    Day,
    Period,
    Placement,
    Problem,
    Room,
    RoomGroup,
    Settings,
    StudentClass,
    Teacher,
    TimeOff,
)
from solver.soft import consecutive_windows
from solver.solve import solve
from solver.validator import score, validate

FIXTURES = Path(__file__).parents[1] / "fixtures"

# Only the preference under test is switched on, so the number a test asserts
# is that preference's own penalty and nothing else.
ONLY_S1 = Settings(s1_weight=3, s2_weight=0, s3_weight=0, s4_weight=0)
ONLY_S2 = Settings(s1_weight=0, s2_weight=2, s3_weight=0, s4_weight=0)
ONLY_S3 = Settings(s1_weight=0, s2_weight=0, s3_weight=1, s4_weight=0)
ONLY_S4 = Settings(s1_weight=0, s2_weight=0, s3_weight=0, s4_weight=2)


def _grid(periods: int = 6, days: tuple[str, ...] = ("Mon", "Tue")) -> dict:
    """A plain grid: every period starts a block and no period has a break."""
    return {
        "days": tuple(Day(id=day, name=day) for day in days),
        "periods": tuple(
            Period(id=number, start="08:00", end="08:50", starts_block=True)
            for number in range(1, periods + 1)
        ),
    }


def _one_class_problem(cards: tuple[Card, ...], **extra) -> Problem:
    """One regular class, one room, one teacher, and the cards given."""
    base = _grid(**extra.pop("grid", {}))
    return Problem(
        days=base["days"],
        periods=base["periods"],
        teachers=(Teacher(id="T1", name="Teacher One", printed_as="T1"),),
        rooms=(Room(id="R1", type="classroom", pool="P1", name="R1"),),
        room_groups=(RoomGroup(id="P1", rooms=("R1",), name="Rooms"),),
        classes=(StudentClass(id="K1", name="Class One", kind="regular"),),
        cards=cards,
        **extra,
    )


def _card(card_id: str, course: str = "C1", length: int = 1, teachers=("T1",)) -> Card:
    """One card of one period for the whole of class K1."""
    return Card(
        id=card_id,
        course=course,
        length_periods=length,
        weeks=("A", "B"),
        teachers=teachers,
        audiences=(Audience(class_id="K1"),),
        room_group="P1",
        allow_same_day=True,
    )


# --- S1: idle gaps in a student's day --------------------------------------


def test_a_hole_between_two_lessons_of_a_class_is_counted_once():
    problem = _one_class_problem((_card("c1"), _card("c2")))
    # Periods 1 and 3 busy, so period 2 is a hole: one gap, in each week.
    placements = [
        Placement(card_id="c1", day="Mon", start_period=1, room="R1"),
        Placement(card_id="c2", day="Mon", start_period=3, room="R1"),
    ]

    counted = score(problem, placements, ONLY_S1)

    # Both weeks are counted, because the cards run in week A and in week B.
    assert counted.penalty("S1") == 2
    assert counted.total == 6


def test_lessons_next_to_each_other_leave_no_gap():
    problem = _one_class_problem((_card("c1"), _card("c2")))
    placements = [
        Placement(card_id="c1", day="Mon", start_period=1, room="R1"),
        Placement(card_id="c2", day="Mon", start_period=2, room="R1"),
    ]

    assert score(problem, placements, ONLY_S1).penalty("S1") == 0


def test_a_free_period_before_the_first_lesson_is_not_a_gap():
    problem = _one_class_problem((_card("c1"), _card("c2")))
    # Nothing in periods 1 and 2; the day simply starts late.
    placements = [
        Placement(card_id="c1", day="Mon", start_period=3, room="R1"),
        Placement(card_id="c2", day="Mon", start_period=4, room="R1"),
    ]

    assert score(problem, placements, ONLY_S1).penalty("S1") == 0


def test_two_holes_on_one_day_cost_two():
    problem = _one_class_problem((_card("c1"), _card("c2"), _card("c3")))
    # Busy in 1, 3 and 5, so periods 2 and 4 are both holes.
    placements = [
        Placement(card_id="c1", day="Mon", start_period=1, room="R1"),
        Placement(card_id="c2", day="Mon", start_period=3, room="R1"),
        Placement(card_id="c3", day="Mon", start_period=5, room="R1"),
    ]

    assert score(problem, placements, ONLY_S1).penalty("S1") == 4


def test_the_solver_puts_three_lessons_of_a_class_next_to_each_other():
    # One day only and three one-period cards: a gap-free arrangement exists,
    # and S1 is the only reason to prefer it.
    problem = _one_class_problem(
        (_card("c1"), _card("c2"), _card("c3")),
        grid={"periods": 4, "days": ("Mon",)},
    )

    result = solve(problem, time_limit=10.0, workers=2, settings=ONLY_S1)

    assert result.outcome in ("optimal", "feasible")
    assert result.score == 0
    used = sorted(item.start_period for item in result.placements)
    assert used in ([1, 2, 3], [2, 3, 4])


# --- S2: the times a teacher asked for -------------------------------------


def test_teaching_outside_a_preferred_slot_costs_one_period_each():
    problem = _one_class_problem(
        (_card("c1"), _card("c2")),
        time_off=(
            TimeOff(entity_type="teacher", entity_id="T1", day="Mon", period=1, preferred=True),
            TimeOff(entity_type="teacher", entity_id="T1", day="Mon", period=2, preferred=True),
        ),
    )
    # One lesson inside the wish, one outside it.
    placements = [
        Placement(card_id="c1", day="Mon", start_period=1, room="R1"),
        Placement(card_id="c2", day="Mon", start_period=4, room="R1"),
    ]

    assert score(problem, placements, ONLY_S2).penalty("S2") == 1


def test_a_long_lesson_costs_one_for_every_period_outside_the_wish():
    problem = _one_class_problem(
        (_card("c1", length=2),),
        time_off=(
            TimeOff(entity_type="teacher", entity_id="T1", day="Mon", period=1, preferred=True),
        ),
    )
    # The card covers periods 3 and 4; neither was asked for.
    placements = [Placement(card_id="c1", day="Mon", start_period=3, room="R1")]

    assert score(problem, placements, ONLY_S2).penalty("S2") == 2


def test_a_teacher_who_asked_for_nothing_is_never_charged():
    problem = _one_class_problem((_card("c1"),))
    placements = [Placement(card_id="c1", day="Mon", start_period=5, room="R1")]

    assert score(problem, placements, ONLY_S2).penalty("S2") == 0


def test_the_solver_gives_a_morning_teacher_the_morning():
    problem = _one_class_problem(
        (_card("c1"), _card("c2")),
        grid={"periods": 6, "days": ("Mon",)},
        time_off=tuple(
            TimeOff(entity_type="teacher", entity_id="T1", day="Mon", period=period, preferred=True)
            for period in (1, 2)
        ),
    )

    result = solve(problem, time_limit=10.0, workers=2, settings=ONLY_S2)

    assert result.score == 0
    assert sorted(item.start_period for item in result.placements) == [1, 2]


# --- S3: the same class every day ------------------------------------------


def test_ten_periods_spread_two_a_day_cost_nothing():
    days = ("Mon", "Tue", "Wed", "Thu", "Fri")
    cards = tuple(_card(f"c{number}") for number in range(1, 11))
    problem = _one_class_problem(cards, grid={"periods": 6, "days": days})

    placements = []
    for index, day in enumerate(days):
        for offset in (0, 1):
            placements.append(
                Placement(
                    card_id=f"c{index * 2 + offset + 1}",
                    day=day,
                    start_period=offset + 1,
                    room="R1",
                )
            )

    assert score(problem, placements, ONLY_S3).penalty("S3") == 0


def test_six_periods_on_one_day_and_four_on_another_cost_six():
    days = ("Mon", "Tue", "Wed", "Thu", "Fri")
    cards = tuple(_card(f"c{number}") for number in range(1, 11))
    problem = _one_class_problem(cards, grid={"periods": 6, "days": days})

    placements = [
        Placement(card_id=f"c{number}", day="Mon", start_period=number, room="R1")
        for number in range(1, 7)
    ] + [
        Placement(card_id=f"c{number}", day="Tue", start_period=number - 6, room="R1")
        for number in range(7, 11)
    ]

    # The busiest day holds six periods, and Wednesday to Friday hold none.
    assert score(problem, placements, ONLY_S3).penalty("S3") == 6


# --- S4: teaching for too long without a break -----------------------------


def test_four_periods_in_a_row_break_a_limit_of_three():
    problem = _one_class_problem(tuple(_card(f"c{n}") for n in range(1, 5)))
    placements = [
        Placement(card_id=f"c{n}", day="Mon", start_period=n, room="R1") for n in range(1, 5)
    ]

    counted = score(problem, placements, ONLY_S4)

    # Periods 1 to 4 in both weeks: one run per week.
    assert counted.penalty("S4") == 2


def test_a_gap_in_the_run_keeps_the_teacher_inside_the_limit():
    problem = _one_class_problem(tuple(_card(f"c{n}") for n in range(1, 5)))
    # Periods 1, 2, 3 and 5: no four neighbouring periods are all taught.
    placements = [
        Placement(card_id="c1", day="Mon", start_period=1, room="R1"),
        Placement(card_id="c2", day="Mon", start_period=2, room="R1"),
        Placement(card_id="c3", day="Mon", start_period=3, room="R1"),
        Placement(card_id="c4", day="Mon", start_period=5, room="R1"),
    ]

    assert score(problem, placements, ONLY_S4).penalty("S4") == 0


def test_a_lower_limit_finds_more_runs():
    problem = _one_class_problem(tuple(_card(f"c{n}") for n in range(1, 5)))
    placements = [
        Placement(card_id=f"c{n}", day="Mon", start_period=n, room="R1") for n in range(1, 5)
    ]

    stricter = Settings(s1_weight=0, s2_weight=0, s3_weight=0, s4_weight=2, max_consecutive=2)

    # Runs of three now count: periods 1-3 and 2-4, in each of the two weeks.
    assert score(problem, placements, stricter).penalty("S4") == 4


def test_a_break_inside_a_run_stops_it_being_counted():
    periods = (
        Period(id=1, start="08:00", end="08:50", starts_block=True),
        Period(id=2, start="09:00", end="09:50", starts_block=True, break_after=True),
        Period(id=3, start="11:00", end="11:50", starts_block=True),
        Period(id=4, start="12:00", end="12:50", starts_block=True),
    )

    assert consecutive_windows(periods, 3) == ()
    assert consecutive_windows(periods, 1) == ((1, 2), (3, 4))


def test_the_iut_grid_has_one_window_of_four_periods():
    problem, _ = load_problem(FIXTURES / "medium.json")

    # Periods 1 to 6 with a break after period 4, so only 1-2-3-4 is a run
    # of four that nothing interrupts.
    assert consecutive_windows(problem.periods, 3) == ((1, 2, 3, 4),)


# --- the weight, and the two counts that must agree ------------------------


def test_a_weight_of_zero_leaves_a_preference_out_of_the_breakdown():
    problem = _one_class_problem((_card("c1"), _card("c2")))
    placements = [
        Placement(card_id="c1", day="Mon", start_period=1, room="R1"),
        Placement(card_id="c2", day="Mon", start_period=3, room="R1"),
    ]

    off = Settings(s1_weight=0, s2_weight=0, s3_weight=0, s4_weight=0)
    counted = score(problem, placements, off)

    assert counted.detail == {}
    assert counted.total == 0


def test_the_weight_multiplies_the_penalty():
    problem = _one_class_problem((_card("c1"), _card("c2")))
    placements = [
        Placement(card_id="c1", day="Mon", start_period=1, room="R1"),
        Placement(card_id="c2", day="Mon", start_period=3, room="R1"),
    ]

    heavy = Settings(s1_weight=10, s2_weight=0, s3_weight=0, s4_weight=0)
    counted = score(problem, placements, heavy)

    assert counted.penalty("S1") == 2
    assert counted.total == 20


@pytest.mark.parametrize("instance", ["tiny.json", "medium.json"])
def test_the_model_and_the_validator_agree_on_the_price(instance):
    problem, _ = load_problem(FIXTURES / instance)

    # `solve` raises SolverBug when the two counts differ, so reaching the end
    # of this test is itself the check. The assertions below say that the
    # improving phase really ran and really produced a valid routine.
    result = solve(problem, time_limit=12.0, workers=2)

    assert result.outcome in ("optimal", "feasible")
    assert result.score is not None
    assert validate(problem, list(result.placements), problem.settings) == []

    again = score(problem, list(result.placements), problem.settings)
    assert again.total == result.score
    assert sorted(again.detail) == ["S1", "S2", "S3", "S4"]


def test_the_improving_phase_never_breaks_a_hard_rule():
    problem, _ = load_problem(FIXTURES / "medium.json")

    result = solve(problem, time_limit=12.0, workers=2)

    assert validate(problem, list(result.placements), problem.settings) == []
    assert len(result.placements) == len(problem.cards)


def test_without_preferences_only_the_first_phase_runs():
    problem, _ = load_problem(FIXTURES / "medium.json")

    result = solve(problem, time_limit=30.0, workers=2, use_preferences=False)

    assert result.score is None
    assert result.score_detail == {}
    # The feasibility phase stops as soon as it has proved its answer, so it
    # gives the time limit back instead of spending it.
    assert result.wall_time < 30.0
