"""What the editor is told about one card: which slots it may be dragged to.

The editor paints the grid from this answer, so the labels have to be exactly
right: green for a slot where nothing breaks, red with a sentence for one
where something does, and grey for a slot no lesson of that shape may use.
"""

from pathlib import Path
from time import perf_counter

from solver.loader_json import load_problem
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
from solver.validator import move_options

IUT_DATA = Path(__file__).parents[2] / "app" / "seed_data" / "iut_cse.json"

# Part 5.8 asks for an answer in under 300 ms, because the editor asks this
# on every drag and has to feel instant. That budget is about the server the
# committee uses, and this test runs wherever the tests run — including a CI
# runner with two slow shared cores.
#
# So the test asserts a looser figure. What it is really guarding against is
# somebody making `move_options` re-read the whole routine for every slot of
# the grid, which would be ten or more times slower; it is not trying to
# notice fifty milliseconds of drift on a borrowed machine. The real budget
# is checked by hand on the server, as step 7 of the deploy guide says.
BUDGET_SECONDS = 0.3
CI_HEADROOM = 5

DAYS = (Day(id="Mon", name="Monday"), Day(id="Tue", name="Tuesday"))


def _periods(count: int = 3, blocks: tuple[int, ...] = (1, 2, 3)) -> tuple[Period, ...]:
    return tuple(
        Period(id=number, start="08:00", end="08:50", starts_block=number in blocks)
        for number in range(1, count + 1)
    )


def _problem(
    cards: tuple[Card, ...],
    rooms: tuple[Room, ...] = (),
    classes: tuple[StudentClass, ...] = (),
    periods: tuple[Period, ...] | None = None,
    time_off: tuple[TimeOff, ...] = (),
    settings: Settings | None = None,
) -> Problem:
    rooms = rooms or (Room(id="R1", type="classroom", pool="P1", name="R1"),)
    classes = classes or (
        StudentClass(id="K1", name="Class One", kind="regular"),
        StudentClass(id="K2", name="Class Two", kind="regular"),
    )
    return Problem(
        days=DAYS,
        periods=periods or _periods(),
        teachers=(
            Teacher(id="T1", name="Teacher One", printed_as="T1"),
            Teacher(id="T2", name="Teacher Two", printed_as="T2"),
        ),
        rooms=rooms,
        room_groups=(RoomGroup(id="P1", rooms=tuple(r.id for r in rooms), name="Rooms"),),
        classes=classes,
        cards=cards,
        time_off=time_off,
        settings=settings or Settings(),
    )


def _card(
    card_id: str,
    course: str = "C1",
    teachers: tuple[str, ...] = ("T1",),
    class_id: str = "K1",
    group_id: str | None = None,
    length: int = 1,
    room_group: str | None = "P1",
    **extra,
) -> Card:
    return Card(
        id=card_id,
        course=course,
        length_periods=length,
        weeks=("A", "B"),
        teachers=teachers,
        audiences=(Audience(class_id=class_id, group_id=group_id),),
        room_group=room_group,
        allow_same_day=True,
        **extra,
    )


def _at(slots, day: str, period: int):
    """The one option of the answer that is about this slot."""
    return next(slot for slot in slots if slot.day == day and slot.period == period)


def test_every_slot_of_the_grid_gets_a_label():
    problem = _problem((_card("c1"),))

    slots = move_options(problem, [], "c1")

    assert len(slots) == len(DAYS) * 3
    assert {slot.state for slot in slots} == {"free"}


def test_a_card_never_clashes_with_itself():
    problem = _problem((_card("c1"),))
    # The card already sits in the slot it is being asked about.
    placements = [Placement(card_id="c1", day="Mon", start_period=1, room="R1")]

    assert _at(move_options(problem, placements, "c1"), "Mon", 1).state == "free"


def test_a_busy_teacher_is_named_as_the_reason():
    problem = _problem((_card("c1"), _card("c2", course="C2", class_id="K2")))
    placements = [Placement(card_id="c1", day="Mon", start_period=2, room="R1")]

    slot = _at(move_options(problem, placements, "c2"), "Mon", 2)

    assert slot.state == "clash"
    assert [reason["rule"] for reason in slot.reasons] == ["H3"]
    assert slot.reasons[0]["other_card_id"] == "c1"
    assert "T1" in slot.reasons[0]["text"]


def test_a_busy_class_is_named_as_the_reason():
    problem = _problem((_card("c1"), _card("c2", course="C2", teachers=("T2",))))
    placements = [Placement(card_id="c1", day="Tue", start_period=3, room="R1")]

    slot = _at(move_options(problem, placements, "c2"), "Tue", 3)

    assert slot.state == "clash"
    assert [reason["rule"] for reason in slot.reasons] == ["H5"]


def test_two_groups_of_one_division_do_not_clash():
    student_class = StudentClass(
        id="K1",
        name="Class One",
        kind="regular",
        divisions=(Division(id="D1", groups=(Group(id="G1", name="A"), Group(id="G2", name="B"))),),
    )
    rooms = (
        Room(id="R1", type="classroom", pool="P1", name="R1"),
        Room(id="R2", type="classroom", pool="P1", name="R2"),
    )
    problem = _problem(
        (
            _card("c1", group_id="G1"),
            _card("c2", course="C2", teachers=("T2",), group_id="G2"),
        ),
        rooms=rooms,
        classes=(student_class,),
    )
    placements = [Placement(card_id="c1", day="Mon", start_period=1, room="R1")]

    # Two groups of the same division are taught side by side on purpose.
    assert _at(move_options(problem, placements, "c2"), "Mon", 1).state == "free"


def test_the_last_free_room_being_taken_is_a_clash():
    problem = _problem((_card("c1"), _card("c2", course="C2", teachers=("T2",), class_id="K2")))
    placements = [Placement(card_id="c1", day="Mon", start_period=1, room="R1")]

    slot = _at(move_options(problem, placements, "c2"), "Mon", 1)

    assert slot.state == "clash"
    assert slot.free_room_ids == ()
    assert [reason["rule"] for reason in slot.reasons] == ["H4"]


def test_a_second_room_keeps_the_slot_free_and_offers_it():
    rooms = (
        Room(id="R1", type="classroom", pool="P1", name="R1"),
        Room(id="R2", type="classroom", pool="P1", name="R2"),
    )
    problem = _problem(
        (_card("c1"), _card("c2", course="C2", teachers=("T2",), class_id="K2")),
        rooms=rooms,
    )
    placements = [Placement(card_id="c1", day="Mon", start_period=1, room="R1")]

    slot = _at(move_options(problem, placements, "c2"), "Mon", 1)

    assert slot.state == "free"
    assert slot.free_room_ids == ("R2",)


def test_a_long_lesson_is_blocked_where_it_cannot_start():
    # Only period 1 starts a block, and a two-period lesson needs a period
    # after it as well.
    problem = _problem((_card("c1", length=2),), periods=_periods(3, blocks=(1,)))

    slots = move_options(problem, [], "c1")

    assert _at(slots, "Mon", 1).state == "free"
    assert _at(slots, "Mon", 2).state == "blocked"
    assert _at(slots, "Mon", 3).state == "blocked"


def test_a_fixed_card_has_exactly_one_slot_that_is_not_blocked():
    problem = _problem((_card("c1", fixed_day="Tue", fixed_period=2),))

    slots = move_options(problem, [], "c1")
    free = [slot for slot in slots if slot.state != "blocked"]

    assert len(free) == 1
    assert (free[0].day, free[0].period) == ("Tue", 2)


def test_a_reserved_room_is_not_offered():
    rooms = (
        Room(id="R1", type="classroom", pool="P1", name="R1"),
        Room(id="R2", type="classroom", pool="P1", name="R2"),
    )
    problem = _problem(
        (_card("c1"),),
        rooms=rooms,
        time_off=(TimeOff(entity_type="room", entity_id="R1", day="Mon", period=1),),
    )

    slot = _at(move_options(problem, [], "c1"), "Mon", 1)

    assert slot.free_room_ids == ("R2",)


def test_a_class_with_time_off_reports_it_as_a_clash():
    problem = _problem(
        (_card("c1"),),
        time_off=(TimeOff(entity_type="class", entity_id="K1", day="Mon", period=2),),
    )

    slot = _at(move_options(problem, [], "c1"), "Mon", 2)

    assert slot.state == "clash"
    assert [reason["rule"] for reason in slot.reasons] == ["H10"]


def test_a_lesson_that_needs_no_room_offers_none():
    problem = _problem((_card("c1", room_group=None),))

    slot = _at(move_options(problem, [], "c1"), "Mon", 1)

    assert slot.state == "free"
    assert slot.free_room_ids == ()


def test_the_full_department_data_is_answered_inside_the_budget():
    problem, current = load_problem(IUT_DATA)
    card_id = current[0].card_id

    # The best of three. A single timing on a shared machine measures what
    # else that machine was doing, and the editor's own second drag is always
    # the warm one anyway.
    best = min(_time_one(problem, current, card_id) for _ in range(3))

    allowed = BUDGET_SECONDS * CI_HEADROOM
    assert best < allowed, (
        f"move_options took {best:.3f} s, which is more than {allowed:.1f} s. "
        f"The budget on the server is {BUDGET_SECONDS:.1f} s, so something has "
        "become much slower rather than slightly."
    )


def _time_one(problem, placements, card_id) -> float:
    """How long one call takes, in seconds."""
    started = perf_counter()
    slots = move_options(problem, placements, card_id)
    took = perf_counter() - started
    assert slots, "move_options answered with no slots at all"
    return took
