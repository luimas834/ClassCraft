"""Routine version API and database constraint tests (IT-19)."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models import GenerationJob, Placement, RoutineVersion

ROUTINES = "/api/v1/routines"


def create_lesson(client, course, klass, sign_in):
    sign_in()
    response = client.post(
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
    assert response.status_code == 201, response.text
    return response.json()["cards"][0]["id"]


def test_create_empty_draft_and_read_routine_view(
    client: TestClient, committee, make_course, make_class, sign_in
):
    course, klass = make_course(), make_class()
    create_lesson(client, course, klass, sign_in)
    sign_in()

    created = client.post(ROUTINES, json={"name": "Test routine"})
    assert created.status_code == 201, created.text

    response = client.get(f"{ROUTINES}/{created.json()['id']}")
    assert response.status_code == 200, response.text
    view = response.json()

    assert view["version"]["name"] == "Test routine"
    assert view["version"]["status"] == "draft"
    assert view["cards"]
    assert all(card["placement"] is None for card in view["cards"])


def test_copy_duplicates_placements_and_locks(
    client,
    db,
    committee,
    make_course,
    make_class,
    make_day,
    make_period,
    sign_in,
):
    course, klass = make_course(), make_class()
    card_id = create_lesson(client, course, klass, sign_in)
    day = make_day()
    period = make_period(number=1, starts_block=True)

    original = RoutineVersion(
        name="Original",
        status="draft",
        source="manual",
        created_by=committee.id,
    )
    db.add(original)
    db.flush()

    db.add(
        Placement(
            version_id=original.id,
            card_id=card_id,
            day_id=day.id,
            period_id=period.id,
            room_id=None,
            is_locked=True,
        )
    )
    db.flush()
    sign_in()

    response = client.post(
        ROUTINES,
        json={"name": "Copied routine", "copy_of": original.id},
    )
    assert response.status_code == 201, response.text
    copied_id = response.json()["id"]

    copied = db.scalar(
        select(Placement).where(
            Placement.version_id == copied_id,
            Placement.card_id == card_id,
        )
    )
    assert copied is not None
    assert copied.day_id == day.id
    assert copied.period_id == period.id
    assert copied.room_id is None
    assert copied.is_locked is True


def test_deleting_published_routine_returns_409(
    client: TestClient, db, committee, sign_in
):
    published = RoutineVersion(
        name="Published routine",
        status="published",
        source="manual",
        created_by=committee.id,
        snapshot={},
    )
    db.add(published)
    db.flush()
    sign_in()

    response = client.delete(f"{ROUTINES}/{published.id}")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


def test_database_rejects_second_published_version(db, committee):
    first = RoutineVersion(
        name="Published one",
        status="published",
        source="manual",
        created_by=committee.id,
    )
    db.add(first)
    db.flush()

    second = RoutineVersion(
        name="Published two",
        status="published",
        source="manual",
        created_by=committee.id,
    )
    with pytest.raises(IntegrityError):
        with db.begin_nested():
            db.add(second)
            db.flush()


def test_database_rejects_second_queued_job(db, committee):
    first = GenerationJob(
        kind="generate",
        status="queued",
        time_limit_seconds=60,
        params={},
        requested_by=committee.id,
    )
    db.add(first)
    db.flush()

    second = GenerationJob(
        kind="generate",
        status="queued",
        time_limit_seconds=60,
        params={},
        requested_by=committee.id,
    )
    with pytest.raises(IntegrityError):
        with db.begin_nested():
            db.add(second)
            db.flush()


