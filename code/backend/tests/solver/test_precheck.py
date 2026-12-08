"""Tests for the data checks PC-01 to PC-13 (IT-28).

Each test builds the smallest Problem that triggers exactly one code, so a
failure names the test that broke rather than a whole data set.
"""

from solver.precheck import run_checks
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


def codes(problem: Problem) -> list[str]:
    """Only the codes, so a test can say what was found and what was not."""
    return [item.code for item in run_checks(problem)]


def a_day(day_id: str = "1", name: str = "Monday") -> Day:
    return Day(id=day_id, active=True, name=name)


def periods(count: int = 4, break_after: int | None = None) -> tuple[Period, ...]:
    """A simple grid: every odd period starts a block."""
    return tuple(
        Period(
            id=number,
            start=f"{7 + number}:00",
            end=f"{8 + number}:00",
            starts_block=number % 2 == 1,
            break_after=number == break_after,
        )
        for number in range(1, count + 1)
    )


def a_class(
    class_id: str = "1", name: str = "CSE1-S1", groups: tuple[str, ...] = ()
) -> StudentClass:
    divisions = ()
    if groups:
        divisions = (
            Division(
                id="d1",
                groups=tuple(Group(id=f"g{index}", name=name) for index, name in enumerate(groups)),
            ),
        )
    return StudentClass(id=class_id, name=name, kind="regular", divisions=divisions, size=60)


def a_card(card_id: str = "1", **changes) -> Card:
    values = {
        "id": card_id,
        "course": "10",
        "course_code": "CSE 4105",
        "lesson": "100",
        "length_periods": 1,
        "weeks": ("A", "B"),
        "teachers": ("t1",),
        "audiences": (Audience(class_id="1"),),
    }
    values.update(changes)
    return Card(**values)


def a_problem(**changes) -> Problem:
    values = {
        "days": (a_day(),),
        "periods": periods(),
        "teachers": (Teacher(id="t1", name="Able Teacher", printed_as="AA"),),
        "rooms": (Room(id="r1", type="classroom", pool="p1", name="R-101"),),
        "room_groups": (RoomGroup(id="p1", rooms=("r1",), name="Classrooms"),),
        "classes": (a_class(),),
        "cards": (a_card(),),
    }
    values.update(changes)
    return Problem(**values)


def test_an_empty_grid_is_the_only_thing_reported() -> None:
    found = run_checks(a_problem(days=(), periods=()))

    assert [item.code for item in found] == ["PC-01"]
    assert found[0].sentence == "The period grid is empty. Add days and periods."
    assert found[0].fix["route"] == "/app/data/grid"


def test_a_lesson_without_a_class_is_an_error() -> None:
    found = run_checks(a_problem(cards=(a_card(audiences=()),)))

    assert "PC-02" in [item.code for item in found]
    sentence = next(item.sentence for item in found if item.code == "PC-02")
    assert sentence == "CSE 4105 has no class. Open the lesson and choose a class."


def test_a_lesson_longer_than_every_block_is_an_error() -> None:
    # A break after period 1 leaves no block longer than one period.
    grid = (
        Period(id=1, start="08:00", end="09:00", starts_block=True, break_after=True),
        Period(id=2, start="09:00", end="10:00", starts_block=True, break_after=True),
    )
    found = run_checks(a_problem(periods=grid, cards=(a_card(length_periods=2),)))

    sentence = next(item.sentence for item in found if item.code == "PC-03")
    assert sentence == "CSE 4105 lasts 2 periods but no block in the grid is that long."


def test_a_card_whose_room_is_never_free_has_no_slot() -> None:
    """Every period of the only room is taken by time off, so nothing is left."""
    away = tuple(
        TimeOff(entity_type="room", entity_id="r1", day="1", period=number)
        for number in range(1, 5)
    )
    found = run_checks(a_problem(cards=(a_card(room_group="p1"),), time_off=away))

    sentence = next(item.sentence for item in found if item.code == "PC-04")
    assert sentence == (
        "CSE 4105 for CSE1-S1 has no possible slot: " "no room of Classrooms is free of time off."
    )


def test_a_card_locked_into_a_slot_it_may_not_use_says_so() -> None:
    card = a_card(room_group="p1", lock_day="1", lock_period=2, lock_room="r1")
    away = (TimeOff(entity_type="room", entity_id="r1", day="1", period=2),)
    found = run_checks(a_problem(cards=(card,), time_off=away))

    sentence = next(item.sentence for item in found if item.code == "PC-04")
    assert sentence.endswith("the card is locked in a slot that is not allowed.")


def test_a_teacher_with_no_free_period_is_reported() -> None:
    away = tuple(
        TimeOff(entity_type="teacher", entity_id="t1", day="1", period=number)
        for number in range(1, 5)
    )
    found = run_checks(a_problem(time_off=away))

    sentence = next(item.sentence for item in found if item.code == "PC-05")
    assert sentence == "Able Teacher must teach 1 periods but is available for 0."
    route = next(item.fix["route"] for item in found if item.code == "PC-05")
    assert route == "/app/data/time-off?teacher=t1"


def test_a_class_with_more_lessons_than_the_week_holds_is_reported() -> None:
    # Five one-period lessons, but the week has only four cells.
    many = tuple(a_card(card_id=str(number), lesson=str(number)) for number in range(1, 6))
    found = run_checks(a_problem(cards=many, teachers=()))

    sentence = next(item.sentence for item in found if item.code == "PC-06")
    assert sentence == "CSE1-S1 has 5 periods of lessons but only 4 free periods."


def test_groups_of_one_division_are_not_added_together() -> None:
    """Two groups taught at the same time take one period, not two."""
    klass = a_class(groups=("1A", "1B"))
    cards = tuple(
        a_card(card_id=str(index), lesson=str(index), audiences=(Audience("1", group),))
        for index, group in enumerate(("g0", "g1"), start=1)
    )
    # Four cells, and the two group cards together need only one of them.
    found = run_checks(a_problem(classes=(klass,), cards=cards, teachers=()))

    assert "PC-06" not in [item.code for item in found]


def test_a_room_group_asked_for_more_than_it_has_is_reported() -> None:
    many = tuple(
        a_card(card_id=str(number), lesson=str(number), room_group="p1", teachers=())
        for number in range(1, 6)
    )
    found = run_checks(a_problem(cards=many, classes=()))

    sentence = next(item.sentence for item in found if item.code == "PC-07")
    assert sentence == "Classrooms rooms are needed for 5 periods; 4 are available."


def test_one_named_room_asked_for_too_much_is_reported() -> None:
    many = tuple(
        a_card(card_id=str(number), lesson=str(number), exact_room="r1", teachers=())
        for number in range(1, 6)
    )
    found = run_checks(a_problem(cards=many, classes=()))

    sentence = next(item.sentence for item in found if item.code == "PC-08")
    assert sentence == "R-101 is needed for 5 periods; 4 are available."


def test_two_cards_fixed_into_the_same_slot_are_reported() -> None:
    one = a_card(card_id="1", lesson="1", fixed_day="1", fixed_period=1)
    two = a_card(card_id="2", lesson="2", fixed_day="1", fixed_period=1)
    found = run_checks(a_problem(cards=(one, two)))

    sentence = next(item.sentence for item in found if item.code == "PC-09")
    assert sentence == (
        "CSE 4105 for CSE1-S1 and CSE 4105 for CSE1-S1 are both fixed on Monday, period 1."
    )


def test_alternate_week_partners_may_share_a_fixed_slot() -> None:
    one = a_card(card_id="1", lesson="1", weeks=("A",), fixed_day="1", fixed_period=1)
    two = a_card(card_id="2", lesson="2", weeks=("B",), fixed_day="1", fixed_period=1)

    assert "PC-09" not in codes(a_problem(cards=(one, two)))


def test_a_course_needing_more_days_than_exist_is_reported() -> None:
    many = tuple(a_card(card_id=str(number), teachers=()) for number in range(1, 3))
    found = run_checks(a_problem(cards=many, classes=(a_class(),)))

    sentence = next(item.sentence for item in found if item.code == "PC-10")
    assert sentence == "CSE 4105 for CSE1-S1 needs 2 different days but only 1 are possible."


def test_the_same_course_twice_a_day_is_allowed_when_the_lesson_says_so() -> None:
    many = tuple(
        a_card(card_id=str(number), teachers=(), allow_same_day=True) for number in range(1, 3)
    )

    assert "PC-10" not in codes(a_problem(cards=many))


def test_unsure_lessons_are_a_warning_not_an_error() -> None:
    found = run_checks(a_problem(cards=(a_card(notes=("needs_confirmation",)),)))

    item = next(one for one in found if one.code == "PC-11")
    assert item.level == "warning"
    assert item.sentence == "1 lessons need confirmation."


def test_missing_sizes_are_only_reported_when_the_size_rule_is_on() -> None:
    sizeless = StudentClass(id="1", name="CSE1-S1", kind="regular", size=None)

    assert "PC-12" not in codes(a_problem(classes=(sizeless,)))
    assert "PC-12" in codes(a_problem(classes=(sizeless,), settings=Settings(h12=True)))


def test_lessons_with_no_teacher_are_a_note() -> None:
    found = run_checks(a_problem(cards=(a_card(teachers=()),)))

    item = next(one for one in found if one.code == "PC-13")
    assert item.level == "info"
    assert item.sentence == "1 lessons have no teacher."


def test_tidy_data_gives_nothing_at_all() -> None:
    assert codes(a_problem()) == []


def test_errors_come_before_warnings_and_notes() -> None:
    unsure_and_teacherless = a_card(teachers=(), notes=("needs_confirmation",), audiences=())
    found = run_checks(a_problem(cards=(unsure_and_teacherless,)))

    levels = [item.level for item in found]
    assert levels == sorted(levels, key=lambda level: {"error": 0, "warning": 1, "info": 2}[level])
