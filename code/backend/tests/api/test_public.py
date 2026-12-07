"""Public API tests (IT-27). These endpoints must work with no cookie at all."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Placement, RoutineVersion

INFO = "/api/v1/public/info"
ROUTINE = "/api/v1/public/routine"


def publish_something(client: TestClient, db: Session, committee, card_id, day, period) -> int:
    version = RoutineVersion(
        name="Routine v1", status="draft", source="generated", created_by=committee.id
    )
    db.add(version)
    db.flush()
    db.add(Placement(version_id=version.id, card_id=card_id, day_id=day.id, period_id=period.id))
    db.commit()

    response = client.post(f"/api/v1/routines/{version.id}/publish")
    assert response.status_code == 200, response.text
    return version.id


def a_lesson(client: TestClient, course, klass) -> int:
    created = client.post(
        "/api/v1/lessons",
        json={
            "course_id": course.id,
            "teacher_ids": [],
            "audiences": [{"class_id": klass.id, "group_id": None}],
            "length_periods": 1,
            "per_week": 1,
            "week_pattern": "all",
            "room_mode": "none",
            "room_group_id": None,
            "fixed_room_id": None,
            "allow_same_day": False,
            "note": None,
        },
    )
    assert created.status_code == 201, created.text
    return created.json()["cards"][0]["id"]


def test_the_header_names_are_readable_without_signing_in(client: TestClient) -> None:
    response = client.get(INFO)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["institution_name"]
    assert body["has_published"] is False
    assert body["published_at"] is None


def test_there_is_nothing_to_show_before_the_first_publish(client: TestClient) -> None:
    response = client.get(ROUTINE)

    assert response.status_code == 404, response.text
    assert response.json()["error"]["code"] == "no_published_routine"


def test_the_published_routine_is_readable_with_no_cookie(
    client: TestClient,
    db: Session,
    committee,
    make_course,
    make_class,
    make_day,
    make_period,
    sign_in,
) -> None:
    course, klass = make_course(), make_class()
    sign_in()
    card_id = a_lesson(client, course, klass)
    publish_something(client, db, committee, card_id, make_day(), make_period())

    # Throw the session away: a student has none.
    client.cookies.clear()

    body = client.get(ROUTINE).json()

    assert body["version"]["status"] == "published"
    assert len(body["cards"]) == 1
    assert body["cards"][0]["placement"] is not None
    assert client.get(INFO).json()["has_published"] is True


def test_editing_a_lesson_after_publishing_leaves_the_public_copy_alone(
    client: TestClient,
    db: Session,
    committee,
    make_course,
    make_class,
    make_day,
    make_period,
    sign_in,
) -> None:
    course, klass = make_course(), make_class()
    sign_in()
    card_id = a_lesson(client, course, klass)
    publish_something(client, db, committee, card_id, make_day(), make_period())

    second = make_course(code="CSE 4999")
    a_lesson(client, second, klass)

    body = client.get(ROUTINE).json()

    # The new lesson exists in the department, but not in what was published.
    assert len(body["cards"]) == 1
