"""Tests for the hard rules of the CP-SAT model.

Each rule gets a small world of one or two cards that the rule makes
impossible, and a variant in which the rule is happy. The worlds are built by
hand so that only the rule under test can decide the answer.
"""

import json
from pathlib import Path

from solver.loader_json import load_problem
from solver.problem import (
    Audience,
    Card,
    Day,
    Division,
    Group,
    Period,
    Problem,
    Room,
    RoomGroup,
    Settings,
    StudentClass,
    Teacher,
    TimeOff,
)
from solver.solve import SolveResult, solve

FIXTURES = Path(__file__).parent.parent / "fixtures"

# A routine was found, whether or not the search also proved it is the best one.
FOUND = ("optimal", "feasible")

TEACHERS = (Teacher(id="T1", name="Teacher One"), Teacher(id="T2", name="Teacher Two"))


def _period(number: int) -> Period:
    """One period of fifty minutes. Every period of the small world starts a block."""
    return Period(id=number, start=f"{8 + number}:00", end=f"{8 + number}:50", starts_block=True)


def _division(number: int, names: tuple[str, ...]) -> Division:
    """One division of class X, holding the groups with these names."""
    return Division(id=f"X-D{number}", groups=tuple(Group(id=name, name=name) for name in names))


def _class_x(groups: tuple[tuple[str, ...], ...]) -> StudentClass:
    """Class X, with one division per tuple of group names."""
    return StudentClass(
        id="X",
        name="Class X",
        kind="regular",
        divisions=tuple(_division(number, names) for number, names in enumerate(groups, start=1)),
    )


def _world(
    cards: tuple[Card, ...],
    *,
    days: tuple[str, ...] = ("Mon",),
    periods: tuple[int, ...] = (1,),
    rooms: tuple[str, ...] = ("R1",),
    divisions: tuple[tuple[str, ...], ...] = (("A", "B"),),
    time_off: tuple[TimeOff, ...] = (),
    settings: Settings | None = None,
) -> Problem:
    """A small world with two teachers, one room group and two classes.

    Class X has the given divisions and class Y has none. No break follows any
    period, so only the end of the day stops a two-period lesson.
    """
    return Problem(
        days=tuple(Day(id=day) for day in days),
        periods=tuple(_period(number) for number in periods),
        teachers=TEACHERS,
        rooms=tuple(Room(id=room, type="classroom", pool="POOL") for room in rooms),
        room_groups=(RoomGroup(id="POOL", rooms=rooms),),
        classes=(_class_x(divisions), StudentClass(id="Y", name="Class Y", kind="regular")),
        cards=cards,
        time_off=time_off,
        settings=settings or Settings(),
    )


def _card(
    card_id: str,
    *,
    course: str = "Course One",
    teachers: tuple[str, ...] = ("T1",),
    class_id: str = "X",
    group: str | None = None,
    length: int = 1,
    weeks: tuple[str, ...] = ("A", "B"),
    fixed: tuple[str, int] | None = None,
    allow_same_day: bool = False,
) -> Card:
    """One lesson of the small world. It uses a room of the only room group."""
    return Card(
        id=card_id,
        course=course,
        length_periods=length,
        weeks=weeks,
        teachers=teachers,
        audiences=(Audience(class_id=class_id, group_id=group),),
        room_group="POOL",
        allow_same_day=allow_same_day,
        fixed_day=fixed[0] if fixed else None,
        fixed_period=fixed[1] if fixed else None,
    )


def _solve(problem: Problem) -> SolveResult:
    """Solve a small world with one worker, so two runs give the same answer."""
    return solve(problem, time_limit=10.0, workers=1)


def test_every_card_is_placed_exactly_once():
    problem = _world(
        (_card("C1"), _card("C2", class_id="Y", teachers=("T2",))),
        rooms=("R1", "R2"),
    )

    result = _solve(problem)

    assert result.outcome in FOUND
    assert sorted(item.card_id for item in result.placements) == ["C1", "C2"]


def test_a_long_lesson_sits_in_two_periods_in_a_row():
    problem = _world((_card("C1", length=2),), periods=(1, 2))

    result = _solve(problem)

    # Starting in period 2 would run past the end of the day.
    assert result.placements[0].start_period == 1


def test_h3_refuses_two_lessons_of_one_teacher_at_one_time():
    problem = _world(
        (_card("C1"), _card("C2", class_id="Y")),
        rooms=("R1", "R2"),
    )

    assert _solve(problem).outcome == "infeasible"


def test_h3_allows_two_lessons_of_one_teacher_in_different_weeks():
    problem = _world(
        (_card("C1", weeks=("A",)), _card("C2", class_id="Y", weeks=("B",))),
        rooms=("R1", "R2"),
    )

    assert _solve(problem).outcome in FOUND


def test_h4_refuses_two_lessons_in_one_room_at_one_time():
    problem = _world((_card("C1"), _card("C2", class_id="Y", teachers=("T2",))))

    assert _solve(problem).outcome == "infeasible"


def test_h4_allows_two_lessons_when_a_second_room_is_free():
    problem = _world(
        (_card("C1"), _card("C2", class_id="Y", teachers=("T2",))),
        rooms=("R1", "R2"),
    )

    assert _solve(problem).outcome in FOUND


def test_h5_allows_two_groups_of_one_division_at_the_same_time():
    problem = _world(
        (_card("C1", group="A"), _card("C2", group="B", teachers=("T2",))),
        rooms=("R1", "R2"),
    )

    assert _solve(problem).outcome in FOUND


def test_h5_refuses_two_groups_of_different_divisions_at_the_same_time():
    problem = _world(
        (_card("C1", group="A"), _card("C2", group="Arabic", teachers=("T2",))),
        rooms=("R1", "R2"),
        divisions=(("A", "B"), ("Arabic", "Bangla")),
    )

    assert _solve(problem).outcome == "infeasible"


def test_h5_refuses_the_whole_class_together_with_one_of_its_groups():
    problem = _world(
        (_card("C1"), _card("C2", group="A", teachers=("T2",))),
        rooms=("R1", "R2"),
    )

    assert _solve(problem).outcome == "infeasible"


def test_h7_keeps_a_fixed_card_in_the_slot_it_was_given():
    problem = _world((_card("C1", fixed=("Tue", 2)),), days=("Mon", "Tue"), periods=(1, 2))

    placement = _solve(problem).placements[0]

    assert (placement.day, placement.start_period) == ("Tue", 2)


def test_h7_refuses_two_fixed_cards_that_want_the_same_room_and_slot():
    problem = _world(
        (
            _card("C1", fixed=("Mon", 1)),
            _card("C2", class_id="Y", teachers=("T2",), fixed=("Mon", 1)),
        ),
    )

    assert _solve(problem).outcome == "infeasible"


def test_h8_keeps_a_teacher_off_a_day_they_are_not_available():
    problem = _world(
        (_card("C1"),),
        days=("Mon", "Tue"),
        time_off=(TimeOff(entity_type="teacher", entity_id="T1", day="Mon"),),
    )

    assert _solve(problem).placements[0].day == "Tue"


def test_h8_refuses_a_card_whose_teacher_is_never_available():
    problem = _world(
        (_card("C1"),),
        time_off=(TimeOff(entity_type="teacher", entity_id="T1", day="Mon"),),
    )

    assert _solve(problem).outcome == "infeasible"


def test_h8_switched_off_lets_a_teacher_teach_during_their_time_off():
    problem = _world(
        (_card("C1"),),
        time_off=(TimeOff(entity_type="teacher", entity_id="T1", day="Mon"),),
        settings=Settings(h8=False),
    )

    assert _solve(problem).outcome in FOUND


def test_h9_refuses_the_same_course_twice_on_one_day():
    problem = _world(
        (_card("C1", group="A"), _card("C2", group="A", teachers=("T2",))),
        periods=(1, 2),
        rooms=("R1", "R2"),
    )

    assert _solve(problem).outcome == "infeasible"


def test_h9_allows_the_same_course_on_two_different_days():
    problem = _world(
        (_card("C1", group="A"), _card("C2", group="A", teachers=("T2",))),
        days=("Mon", "Tue"),
        periods=(1, 2),
        rooms=("R1", "R2"),
    )

    assert _solve(problem).outcome in FOUND


def test_h9_switched_off_allows_the_same_course_twice_on_one_day():
    problem = _world(
        (_card("C1", group="A"), _card("C2", group="A", teachers=("T2",))),
        periods=(1, 2),
        rooms=("R1", "R2"),
        settings=Settings(h9=False),
    )

    assert _solve(problem).outcome in FOUND


def test_a_project_slot_may_be_held_twice_on_one_day():
    problem = _world(
        (
            _card("C1", group="A", allow_same_day=True),
            _card("C2", group="A", teachers=("T2",), allow_same_day=True),
        ),
        periods=(1, 2),
        rooms=("R1", "R2"),
    )

    assert _solve(problem).outcome in FOUND


def test_the_tiny_instance_gives_the_hand_made_answer():
    problem, _ = load_problem(FIXTURES / "tiny.json")
    written = json.loads((FIXTURES / "tiny.json").read_text(encoding="utf-8"))["expected"]
    expected = sorted(
        (item["card_id"], item["day"], item["start_period"], item["room"]) for item in written
    )

    # `solve` hands every routine to the validator, so a run that returns at
    # all has already been checked against every rule that is switched on.
    result = solve(problem, time_limit=5.0, workers=1)

    assert result.outcome in FOUND
    found = sorted(
        (item.card_id, item.day, item.start_period, item.room) for item in result.placements
    )
    assert found == expected


def test_the_medium_instance_is_solved_within_ten_seconds():
    problem, _ = load_problem(FIXTURES / "medium.json")

    # The ten seconds of Part 5.10 are the budget for finding a valid routine.
    # The improving phase is meant to use every second it is given, so asking
    # for it here would measure the time limit instead of the solver.
    result = solve(problem, time_limit=10.0, workers=2, use_preferences=False)

    assert result.outcome in FOUND
    assert len(result.placements) == len(problem.cards)
    assert result.wall_time < 10
