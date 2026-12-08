"""Time off for rooms and classes, locked cards, and rooms big enough.

All three of these rules work by taking options away before the model is
built, so most of what is tested here is which options survive. The validator
side is tested too, except for H11: a lock tells the next generation what to
leave alone, which is not something a finished routine can break.
"""

from solver.domains import build_domains
from solver.problem import (
    Audience,
    Card,
    Day,
    Division,
    Group,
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
from solver.solve import solve
from solver.validator import validate

DAYS = (Day(id="Mon", name="Monday"), Day(id="Tue", name="Tuesday"))
PERIODS = tuple(
    Period(id=number, start="08:00", end="08:50", starts_block=True) for number in range(1, 5)
)


def _problem(
    cards: tuple[Card, ...],
    rooms: tuple[Room, ...] = (),
    classes: tuple[StudentClass, ...] = (),
    time_off: tuple[TimeOff, ...] = (),
    settings: Settings | None = None,
) -> Problem:
    """A two-day, four-period department with whatever the test needs in it."""
    rooms = rooms or (Room(id="R1", type="classroom", pool="P1", name="R1"),)
    classes = classes or (StudentClass(id="K1", name="Class One", kind="regular"),)
    return Problem(
        days=DAYS,
        periods=PERIODS,
        teachers=(Teacher(id="T1", name="Teacher One", printed_as="T1"),),
        rooms=rooms,
        room_groups=(RoomGroup(id="P1", rooms=tuple(r.id for r in rooms), name="Rooms"),),
        classes=classes,
        cards=cards,
        time_off=time_off,
        settings=settings or Settings(),
    )


def _card(card_id: str = "c1", length: int = 1, **extra) -> Card:
    """One card for the whole of class K1, needing a room of the one group."""
    return Card(
        id=card_id,
        course="C1",
        length_periods=length,
        weeks=("A", "B"),
        teachers=("T1",),
        audiences=extra.pop("audiences", (Audience(class_id="K1"),)),
        room_group="P1",
        allow_same_day=True,
        **extra,
    )


# --- H10: rooms and classes have time off too ------------------------------


def test_a_reserved_room_loses_that_slot():
    problem = _problem(
        (_card(),),
        time_off=(TimeOff(entity_type="room", entity_id="R1", day="Mon", period=2),),
    )

    options = build_domains(problem)["c1"]

    assert ("Mon", 2, "R1") not in options
    assert ("Mon", 1, "R1") in options
    assert ("Tue", 2, "R1") in options


def test_a_class_with_time_off_cannot_be_taught_then():
    problem = _problem(
        (_card(),),
        time_off=(TimeOff(entity_type="class", entity_id="K1", day="Mon", period=3),),
    )

    options = build_domains(problem)["c1"]

    assert all(not (day == "Mon" and start == 3) for day, start, _room in options)


def test_a_long_lesson_avoids_a_reservation_in_any_period_it_covers():
    problem = _problem(
        (_card(length=2),),
        time_off=(TimeOff(entity_type="room", entity_id="R1", day="Mon", period=2),),
    )

    options = build_domains(problem)["c1"]

    # Starting at period 1 would run into the reserved period 2.
    assert ("Mon", 1, "R1") not in options
    assert ("Mon", 2, "R1") not in options
    assert ("Mon", 3, "R1") in options


def test_switching_h10_off_ignores_room_and_class_time_off():
    problem = _problem(
        (_card(),),
        time_off=(
            TimeOff(entity_type="room", entity_id="R1", day="Mon", period=2),
            TimeOff(entity_type="class", entity_id="K1", day="Mon", period=3),
        ),
        settings=Settings(h10=False),
    )

    options = build_domains(problem)["c1"]

    assert ("Mon", 2, "R1") in options
    assert ("Mon", 3, "R1") in options


def test_a_second_room_keeps_the_reserved_slot_usable():
    rooms = (
        Room(id="R1", type="classroom", pool="P1", name="R1"),
        Room(id="R2", type="classroom", pool="P1", name="R2"),
    )
    problem = _problem(
        (_card(),),
        rooms=rooms,
        time_off=(TimeOff(entity_type="room", entity_id="R1", day="Mon", period=2),),
    )

    options = build_domains(problem)["c1"]

    assert ("Mon", 2, "R1") not in options
    assert ("Mon", 2, "R2") in options


def test_the_validator_names_a_reserved_room_that_is_in_use():
    problem = _problem(
        (_card(),),
        time_off=(TimeOff(entity_type="room", entity_id="R1", day="Mon", period=2),),
    )
    placements = [Placement(card_id="c1", day="Mon", start_period=2, room="R1")]

    broken = validate(problem, placements)

    assert [item.rule for item in broken] == ["H10"]
    assert broken[0].text == "R1 is reserved on Mon, period 2, but holds C1."


def test_the_validator_names_a_class_taught_during_its_time_off():
    problem = _problem(
        (_card(),),
        time_off=(TimeOff(entity_type="class", entity_id="K1", day="Tue", period=1),),
    )
    placements = [Placement(card_id="c1", day="Tue", start_period=1, room="R1")]

    broken = validate(problem, placements)

    assert [item.rule for item in broken] == ["H10"]
    assert broken[0].text == "Class One has time off on Tue, period 1, but has C1."


# --- H11: a locked card does not move --------------------------------------


def test_a_locked_card_keeps_only_the_slot_it_was_pinned_to():
    problem = _problem((_card(lock_day="Tue", lock_period=3, lock_room="R1"),))

    options = build_domains(problem)["c1"]

    assert options == (("Tue", 3, "R1"),)


def test_a_lock_without_a_room_still_fixes_the_time():
    rooms = (
        Room(id="R1", type="classroom", pool="P1", name="R1"),
        Room(id="R2", type="classroom", pool="P1", name="R2"),
    )
    problem = _problem((_card(lock_day="Tue", lock_period=3),), rooms=rooms)

    options = build_domains(problem)["c1"]

    assert sorted(options) == [("Tue", 3, "R1"), ("Tue", 3, "R2")]


def test_generating_from_a_draft_leaves_the_locked_cards_alone():
    cards = (
        _card("c1", lock_day="Tue", lock_period=4, lock_room="R1"),
        _card("c2"),
        _card("c3"),
    )
    problem = _problem(cards)

    result = solve(problem, time_limit=10.0, workers=2, use_preferences=False)

    placed = {item.card_id: item for item in result.placements}
    assert (placed["c1"].day, placed["c1"].start_period) == ("Tue", 4)
    assert placed["c1"].room == "R1"
    # The others were free to go wherever they fitted.
    assert len(result.placements) == 3


def test_a_lock_in_a_forbidden_slot_makes_the_card_impossible():
    # Locked into period 2, but the room is reserved exactly then.
    problem = _problem(
        (_card(lock_day="Mon", lock_period=2, lock_room="R1"),),
        time_off=(TimeOff(entity_type="room", entity_id="R1", day="Mon", period=2),),
    )

    assert build_domains(problem)["c1"] == ()
    assert solve(problem, time_limit=5.0, workers=1).outcome == "infeasible"


def test_the_validator_has_no_opinion_about_locks():
    problem = _problem((_card(lock_day="Tue", lock_period=3, lock_room="R1"),))
    # The card sits somewhere other than its lock, which no rule of a finished
    # routine speaks about.
    placements = [Placement(card_id="c1", day="Mon", start_period=1, room="R1")]

    assert validate(problem, placements) == []


# --- H12: a seat for every student -----------------------------------------


def _sized_problem(capacity: int | None, class_size: int | None, **extra) -> Problem:
    """One room of a given size and one class of a given size."""
    return _problem(
        (_card(),),
        rooms=(Room(id="R1", type="classroom", pool="P1", capacity=capacity, name="R1"),),
        classes=(StudentClass(id="K1", name="Class One", kind="regular", size=class_size),),
        settings=Settings(h12=True),
        **extra,
    )


def test_a_room_smaller_than_the_class_is_removed():
    problem = _sized_problem(capacity=40, class_size=60)

    assert build_domains(problem)["c1"] == ()


def test_a_room_exactly_big_enough_is_kept():
    problem = _sized_problem(capacity=60, class_size=60)

    assert len(build_domains(problem)["c1"]) == 8


def test_a_missing_room_capacity_leaves_the_card_unrestricted():
    problem = _sized_problem(capacity=None, class_size=60)

    assert len(build_domains(problem)["c1"]) == 8


def test_a_missing_class_size_leaves_the_card_unrestricted():
    problem = _sized_problem(capacity=40, class_size=None)

    assert len(build_domains(problem)["c1"]) == 8


def test_the_room_size_rule_is_off_unless_it_is_switched_on():
    assert Settings().h12 is False

    problem = _problem(
        (_card(),),
        rooms=(Room(id="R1", type="classroom", pool="P1", capacity=10, name="R1"),),
        classes=(StudentClass(id="K1", name="Class One", kind="regular", size=99),),
    )

    assert len(build_domains(problem)["c1"]) == 8


def test_the_sizes_of_two_groups_are_added_up():
    student_class = StudentClass(
        id="K1",
        name="Class One",
        kind="regular",
        size=60,
        divisions=(
            Division(
                id="D1",
                groups=(Group(id="G1", name="A", size=25), Group(id="G2", name="B", size=25)),
            ),
        ),
    )
    card = _card(audiences=(Audience(class_id="K1", group_id="G1"),))
    problem = _problem(
        (card,),
        rooms=(Room(id="R1", type="classroom", pool="P1", capacity=30, name="R1"),),
        classes=(student_class,),
        settings=Settings(h12=True),
    )

    # One group of 25 fits in 30 seats, where the whole class of 60 would not.
    assert len(build_domains(problem)["c1"]) == 8


def test_the_validator_names_a_room_with_too_few_seats():
    problem = _sized_problem(capacity=40, class_size=60)
    placements = [Placement(card_id="c1", day="Mon", start_period=1, room="R1")]

    broken = validate(problem, placements)

    assert [item.rule for item in broken] == ["H12"]
    assert broken[0].text == "R1 has 40 seats but C1 for Class One has 60 students."


def test_the_validator_says_nothing_when_a_size_is_unknown():
    problem = _sized_problem(capacity=40, class_size=None)
    placements = [Placement(card_id="c1", day="Mon", start_period=1, room="R1")]

    assert validate(problem, placements) == []
