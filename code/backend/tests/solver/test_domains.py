"""Tests for the options a card keeps after the impossible ones are removed."""

from dataclasses import replace
from pathlib import Path

from solver.domains import Option, build_domains
from solver.loader_json import load_problem
from solver.problem import Card, Problem, TimeOff

FIXTURES = Path(__file__).parent.parent / "fixtures"
IUT_DATA = Path(__file__).parents[2] / "app" / "seed_data" / "iut_cse.json"


def _iut() -> Problem:
    """The full IUT data: five days, six periods, block starts 1, 3 and 5."""
    problem, _ = load_problem(IUT_DATA)
    return problem


def _tiny() -> Problem:
    """The tiny instance: two days, four periods, block starts 1 and 3."""
    problem, _ = load_problem(FIXTURES / "tiny.json")
    return problem


def _card(problem: Problem, length: int, room_pool: bool = True) -> Card:
    """The first card of this length that is free to move anywhere."""
    return next(
        card
        for card in problem.cards
        if card.length_periods == length
        and card.fixed_day is None
        and (card.room_group is not None) == room_pool
    )


def _card_of_teacher(problem: Problem, code: str) -> Card:
    """The first card this teacher takes."""
    return next(card for card in problem.cards if code in card.teachers)


def _starts(options: tuple[Option, ...]) -> list[int]:
    return sorted({start for _day, start, _room in options})


def _days(options: tuple[Option, ...]) -> list[str]:
    return sorted({day for day, _start, _room in options})


def _rooms(options: tuple[Option, ...]) -> set[str | None]:
    return {room for _day, _start, room in options}


def test_a_two_period_card_may_start_only_at_1_3_and_5():
    problem = _iut()
    card = _card(problem, length=2)

    options = build_domains(problem)[card.id]

    assert _starts(options) == [1, 3, 5]


def test_a_one_period_card_may_start_in_every_period():
    problem = _iut()
    card = _card(problem, length=1)

    options = build_domains(problem)[card.id]

    assert _starts(options) == [1, 2, 3, 4, 5, 6]


def test_a_card_may_use_every_active_day():
    problem = _iut()
    card = _card(problem, length=1)

    options = build_domains(problem)[card.id]

    assert _days(options) == ["Fri", "Mon", "Thu", "Tue", "Wed"]


def test_a_day_that_is_switched_off_is_dropped():
    problem = _iut()
    friday_off = tuple(
        replace(day, active=False) if day.id == "Fri" else day for day in problem.days
    )
    card = _card(problem, length=1)

    options = build_domains(replace(problem, days=friday_off))[card.id]

    assert "Fri" not in _days(options)


def test_a_two_period_card_never_runs_across_the_lunch_break():
    problem = _tiny()
    card = _card(problem, length=2)

    options = build_domains(problem)[card.id]

    # Four periods, block starts 1 and 3, the break follows period 2. Starting
    # at 2 is not a block start, and a start at 4 would run past the last
    # period, so only 1 and 3 are left.
    assert _starts(options) == [1, 3]


def test_a_fixed_card_keeps_only_the_slot_the_department_gave_it():
    problem = _iut()
    card = next(item for item in problem.cards if item.fixed_day is not None)

    options = build_domains(problem)[card.id]
    slots = {(day, start) for day, start, _room in options}

    assert slots == {(card.fixed_day, card.fixed_period)}


def test_a_teacher_who_is_away_takes_that_day_out_of_the_options():
    problem = _iut()
    card = _card_of_teacher(problem, "ZH")

    options = build_domains(problem)[card.id]

    # ZH comes from another department and is only here on Wednesday.
    assert _days(options) == ["Wed"]


def test_switching_off_h8_gives_the_days_back():
    problem = _iut()
    card = _card_of_teacher(problem, "ZH")

    options = build_domains(problem, replace(problem.settings, h8=False))[card.id]

    assert _days(options) == ["Fri", "Mon", "Thu", "Tue", "Wed"]


def test_a_card_whose_teacher_is_never_available_keeps_nothing():
    problem = _iut()
    card = _card_of_teacher(problem, "ZH")
    always_away = tuple(
        TimeOff(entity_type="teacher", entity_id="ZH", day=day.id) for day in problem.days
    )

    options = build_domains(replace(problem, time_off=always_away))[card.id]

    assert options == ()


def test_a_card_with_an_exact_room_keeps_only_that_room():
    problem = _iut()
    card = next(item for item in problem.cards if item.exact_room is not None)

    options = build_domains(problem)[card.id]

    assert _rooms(options) == {card.exact_room}


def test_a_card_with_a_room_group_may_use_every_room_of_the_group():
    problem = _iut()
    card = _card(problem, length=1)
    group = next(item for item in problem.room_groups if item.id == card.room_group)

    options = build_domains(problem)[card.id]

    assert _rooms(options) == set(group.rooms)


def test_a_room_that_is_switched_off_is_dropped():
    problem = _iut()
    card = _card(problem, length=1)
    group = next(item for item in problem.room_groups if item.id == card.room_group)
    closed = group.rooms[0]
    rooms = tuple(
        replace(room, active=False) if room.id == closed else room for room in problem.rooms
    )

    options = build_domains(replace(problem, rooms=rooms))[card.id]

    assert closed not in _rooms(options)


def test_a_card_that_needs_no_room_is_placed_without_one():
    problem = _iut()
    card = next(
        item for item in problem.cards if item.exact_room is None and item.room_group is None
    )

    options = build_domains(problem)[card.id]

    assert _rooms(options) == {None}


def test_far_fewer_options_are_kept_than_the_whole_grid_holds():
    problem = _iut()
    whole_grid = len(problem.days) * len(problem.periods) * len(problem.rooms) * len(problem.cards)

    kept = sum(len(options) for options in build_domains(problem).values())

    # About 285,000 options without the filters, about 49,000 with them.
    assert kept < whole_grid / 4
