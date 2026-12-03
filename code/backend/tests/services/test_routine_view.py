"""Tests for building the shared RoutineView."""

from sqlalchemy.orm import Session

from app.models import (
    AppSettings,
    Card,
    Lesson,
    Placement,
    RoutineVersion,
)
from app.services.routine_view import build


def test_draft_view_includes_placed_and_unplaced_cards(
    db: Session,
    make_course,
    make_day,
    make_period,
    make_room,
) -> None:
    """Placed cards expose their placement; unplaced cards expose null."""

    settings = AppSettings(id=1)
    db.add(settings)

    course = make_course()
    day = make_day()
    period = make_period()

    lesson = Lesson(
        course_id=course.id,
        length_periods=1,
        per_week=3,
        room_mode="none",
    )
    db.add(lesson)
    db.flush()

    cards = [
        Card(lesson_id=lesson.id, ordinal=ordinal)
        for ordinal in (1, 2, 3)
    ]
    db.add_all(cards)

    version = RoutineVersion(
        name="Test routine",
        status="draft",
        source="manual",
    )
    db.add(version)
    db.flush()

    db.add_all(
        [
            Placement(
                version_id=version.id,
                card_id=cards[0].id,
                day_id=day.id,
                period_id=period.id,
                room_id=None,
                is_locked=False,
            ),
            Placement(
                version_id=version.id,
                card_id=cards[1].id,
                day_id=day.id,
                period_id=period.id,
                room_id=None,
                is_locked=True,
            ),
        ]
    )
    db.flush()

    result = build(db, version)

    assert result["version"]["id"] == version.id
    assert result["version"]["name"] == "Test routine"
    assert len(result["cards"]) == 3

    by_id = {card["card_id"]: card for card in result["cards"]}

    assert by_id[cards[0].id]["placement"] == {
        "day_id": day.id,
        "period_id": period.id,
        "room_id": None,
        "locked": False,
    }
    assert by_id[cards[1].id]["placement"] == {
        "day_id": day.id,
        "period_id": period.id,
        "room_id": None,
        "locked": True,
    }
    assert by_id[cards[2].id]["placement"] is None

    assert result["problems"] == []
    assert result["labels"]["institution"] == settings.institution_name


