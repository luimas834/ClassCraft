"""Publishing tests (IT-27)."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Placement, RoutineVersion, Teacher

ROUTINES = "/api/v1/routines"


@pytest.fixture()
def one_lesson(client: TestClient, make_course, make_class, sign_in):
    """A department with a single one-period lesson, which is easy to place."""
    course, klass = make_course(), make_class()
    sign_in()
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


def a_complete_draft(db: Session, committee, card_id: int, day, period) -> RoutineVersion:
    """A draft in which every card has a slot, so it may be published."""
    version = RoutineVersion(
        name="Routine v1", status="draft", source="generated", created_by=committee.id
    )
    db.add(version)
    db.flush()
    db.add(Placement(version_id=version.id, card_id=card_id, day_id=day.id, period_id=period.id))
    db.commit()
    return version


def test_a_clean_draft_can_be_published(
    client: TestClient, db: Session, committee, one_lesson, make_day, make_period, sign_in
) -> None:
    version = a_complete_draft(db, committee, one_lesson, make_day(), make_period())
    sign_in()

    response = client.post(f"{ROUTINES}/{version.id}/publish")

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "published"
    db.expire_all()
    assert db.get(RoutineVersion, version.id).published_at is not None


def test_a_draft_with_an_unplaced_card_is_refused(
    client: TestClient, db: Session, committee, one_lesson, sign_in
) -> None:
    version = RoutineVersion(
        name="Half done", status="draft", source="manual", created_by=committee.id
    )
    db.add(version)
    db.commit()
    sign_in()

    response = client.post(f"{ROUTINES}/{version.id}/publish")

    assert response.status_code == 409, response.text
    error = response.json()["error"]
    assert error["code"] == "has_problems"
    assert error["unplaced"] == 1


def test_publishing_a_second_version_archives_the_first(
    client: TestClient, db: Session, committee, one_lesson, make_day, make_period, sign_in
) -> None:
    day, period = make_day(), make_period()
    first = a_complete_draft(db, committee, one_lesson, day, period)
    sign_in()
    client.post(f"{ROUTINES}/{first.id}/publish")

    second = a_complete_draft(db, committee, one_lesson, day, period)
    client.post(f"{ROUTINES}/{second.id}/publish")

    listed = {row["id"]: row["status"] for row in client.get(ROUTINES).json()}
    assert listed[first.id] == "archived"
    assert listed[second.id] == "published"


def test_a_published_routine_cannot_be_published_again(
    client: TestClient, db: Session, committee, one_lesson, make_day, make_period, sign_in
) -> None:
    version = a_complete_draft(db, committee, one_lesson, make_day(), make_period())
    sign_in()
    client.post(f"{ROUTINES}/{version.id}/publish")

    response = client.post(f"{ROUTINES}/{version.id}/publish")

    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "not_draft"


def test_the_published_routine_cannot_be_deleted(
    client: TestClient, db: Session, committee, one_lesson, make_day, make_period, sign_in
) -> None:
    version = a_complete_draft(db, committee, one_lesson, make_day(), make_period())
    sign_in()
    client.post(f"{ROUTINES}/{version.id}/publish")

    response = client.delete(f"{ROUTINES}/{version.id}")

    assert response.status_code == 409, response.text


def test_the_snapshot_keeps_the_names_as_they_were(
    client: TestClient,
    db: Session,
    committee,
    make_teacher,
    make_course,
    make_class,
    make_day,
    make_period,
    sign_in,
) -> None:
    """Renaming a teacher after publishing must not change the public copy."""
    teacher = make_teacher(code="AA", name="Able Teacher")
    course, klass = make_course(), make_class()
    sign_in()
    created = client.post(
        "/api/v1/lessons",
        json={
            "course_id": course.id,
            "teacher_ids": [teacher.id],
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
    card_id = created.json()["cards"][0]["id"]
    version = a_complete_draft(db, committee, card_id, make_day(), make_period())
    client.post(f"{ROUTINES}/{version.id}/publish")

    renamed = db.get(Teacher, teacher.id)
    renamed.name = "Somebody Else"
    db.commit()

    public = client.get("/api/v1/public/routine").json()

    names = [person["name"] for person in public["teachers"]]
    assert names == ["Able Teacher"]
