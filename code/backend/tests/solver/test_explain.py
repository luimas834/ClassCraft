
"""Tests for solver infeasibility explanations (IT-50)."""

from solver.explain import explain_infeasibility
from solver.problem import (
    Card,
    Day,
    Period,
    Problem,
    Settings,
    Teacher,
)


def a_card(card_id: str, course: str) -> Card:
    return Card(
        id=card_id,
        course=course,
        length_periods=1,
        weeks=("A",),
        teachers=("t1",),
        audiences=(),
    )


def a_problem(cards: tuple[Card, ...]) -> Problem:
    return Problem(
        days=(Day(id="1", name="Monday", active=True),),
        periods=(
            Period(
                id=1,
                start="08:00",
                end="09:00",
                starts_block=True,
                break_after=False,
            ),
        ),
        teachers=(
            Teacher(id="t1", name="Able Teacher", printed_as="AA"),
        ),
        rooms=(),
        room_groups=(),
        classes=(),
        cards=cards,
        settings=Settings(h9=False),
    )


def test_two_lessons_for_the_same_teacher_report_a_conflict() -> None:
    problem = a_problem(
        cards=(
            a_card("1", "course-1"),
            a_card("2", "course-2"),
        )
    )

    result = explain_infeasibility(problem)

    assert result.status == "infeasible"
    assert "H1" in result.conflict_rules
    assert "H3" in result.conflict_rules
    assert "teacher" in result.message.lower()
    assert result.is_minimal is True


def test_a_lesson_with_no_legal_slot_is_reported() -> None:
    card = a_card("1", "course-1")
    card = Card(
        id=card.id,
        course=card.course,
        length_periods=card.length_periods,
        weeks=card.weeks,
        teachers=card.teachers,
        audiences=card.audiences,
        fixed_day="missing-day",
    )

    result = explain_infeasibility(a_problem(cards=(card,)))

    assert result.status == "domain_infeasible"
    assert result.domain_empty_cards == ("1",)
    assert result.is_minimal is False


def test_a_feasible_problem_has_no_conflict() -> None:
    problem = a_problem(cards=(a_card("1", "course-1"),))

    result = explain_infeasibility(problem)

    assert result.status == "feasible"
    assert result.conflict_rules == ()
    assert result.domain_empty_cards == ()
