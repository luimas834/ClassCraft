"""What a teacher account can and cannot reach.

The point of these tests is the boundary. A teacher may read their own
routine and submit their own availability; they may not see anybody else's,
and a committee account may not use these endpoints at all. The teacher id is
never part of a request, so the tests check that the server really does take
it from the signed-in account.
"""

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.models import SETTINGS_ID, AppSettings, Placement, RoutineVersion, Teacher, TimeOff

ME = "/api/v1/me"


@pytest.fixture()
def grid(make_day, make_period):
    """One day, two periods."""
    return make_day(), [make_period(number=1), make_period(number=2)]


@pytest.fixture()
def teacher_login(db, make_teacher, make_account, sign_in):
    """Make a teacher with an account and sign in as them."""

    def build(code: str = "AA", email: str = "aa@example.edu"):
        teacher = make_teacher(code=code, name=f"Teacher {code}", email=email)
        make_account(role="teacher", email=email, teacher_id=teacher.id)
        sign_in(email=email)
        return teacher

    return build


@pytest.fixture()
def window(db):
    """Open or close the availability window."""

    def set_window(open_now: bool = True, deadline: date | None = None):
        settings = db.get(AppSettings, SETTINGS_ID)
        settings.availability_window_open = open_now
        settings.availability_deadline = deadline
        db.flush()
        return settings

    return set_window


# --- my routine ------------------------------------------------------------


def test_a_teacher_sees_only_their_own_cards(
    client: TestClient,
    db,
    committee,
    grid,
    make_course,
    make_class,
    make_teacher,
    make_account,
    sign_in,
):
    day, periods = grid
    mine = make_teacher(code="AA", name="Teacher AA", email="aa@example.edu")
    theirs = make_teacher(code="BB", name="Teacher BB", email="bb@example.edu")
    make_account(role="teacher", email="aa@example.edu", teacher_id=mine.id)
    klass = make_class()
    sign_in()

    my_card = _lesson(client, make_course(code="CSE 1101"), klass, [mine.id])
    their_card = _lesson(client, make_course(code="CSE 1102"), klass, [theirs.id])

    version = _published(
        db,
        client,
        committee,
        [(my_card, day.id, periods[0].id), (their_card, day.id, periods[1].id)],
    )
    assert version is not None

    sign_in(email="aa@example.edu")
    response = client.get(f"{ME}/routine")

    assert response.status_code == 200, response.text
    cards = response.json()["cards"]
    assert [card["card_id"] for card in cards] == [my_card]
    # The week itself is still whole, so the grid draws the same shape.
    assert len(response.json()["periods"]) == 2


def test_my_routine_says_so_when_nothing_is_published(client: TestClient, db, teacher_login):
    teacher_login()

    response = client.get(f"{ME}/routine")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "no_published_routine"


# --- my availability -------------------------------------------------------


def test_preferred_and_unavailable_cells_come_back_as_they_went_in(
    client: TestClient, db, grid, teacher_login, window
):
    day, periods = grid
    window(open_now=True)
    teacher_login()

    response = client.put(
        f"{ME}/availability",
        json={
            "cells": [
                {
                    "day_id": day.id,
                    "period_id": periods[0].id,
                    "status": "unavailable",
                    "reason": None,
                },
                {
                    "day_id": day.id,
                    "period_id": periods[1].id,
                    "status": "preferred",
                    "reason": None,
                },
            ]
        },
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert [cell["status"] for cell in body["cells"]] == ["unavailable", "preferred"]
    assert body["submitted_at"] is not None
    assert body["window_open"] is True

    again = client.get(f"{ME}/availability").json()
    assert [cell["status"] for cell in again["cells"]] == ["unavailable", "preferred"]


def test_submitting_replaces_what_was_there_before(
    client: TestClient, db, grid, teacher_login, window
):
    day, periods = grid
    window(open_now=True)
    teacher_login()

    first = {
        "cells": [
            {"day_id": day.id, "period_id": periods[0].id, "status": "unavailable", "reason": None},
            {"day_id": day.id, "period_id": periods[1].id, "status": "unavailable", "reason": None},
        ]
    }
    client.put(f"{ME}/availability", json=first)

    second = {
        "cells": [
            {"day_id": day.id, "period_id": periods[1].id, "status": "preferred", "reason": None}
        ]
    }
    response = client.put(f"{ME}/availability", json=second)

    assert len(response.json()["cells"]) == 1
    assert response.json()["cells"][0]["status"] == "preferred"


def test_submitting_with_the_window_closed_is_refused(
    client: TestClient, db, grid, teacher_login, window
):
    day, periods = grid
    window(open_now=False)
    teacher_login()

    response = client.put(
        f"{ME}/availability",
        json={
            "cells": [
                {
                    "day_id": day.id,
                    "period_id": periods[0].id,
                    "status": "unavailable",
                    "reason": None,
                }
            ]
        },
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "window_closed"


def test_submitting_after_the_deadline_is_refused(
    client: TestClient, db, grid, teacher_login, window
):
    day, periods = grid
    window(open_now=True, deadline=date.today() - timedelta(days=1))
    teacher_login()

    response = client.put(
        f"{ME}/availability",
        json={
            "cells": [
                {
                    "day_id": day.id,
                    "period_id": periods[0].id,
                    "status": "unavailable",
                    "reason": None,
                }
            ]
        },
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "window_closed"
    assert "deadline" in response.json()["error"]["message"].lower()


def test_a_deadline_still_to_come_lets_the_teacher_through(
    client: TestClient, db, grid, teacher_login, window
):
    day, periods = grid
    window(open_now=True, deadline=date.today() + timedelta(days=3))
    teacher_login()

    response = client.put(
        f"{ME}/availability",
        json={
            "cells": [
                {
                    "day_id": day.id,
                    "period_id": periods[0].id,
                    "status": "unavailable",
                    "reason": None,
                }
            ]
        },
    )

    assert response.status_code == 200, response.text


def test_reading_availability_works_even_when_the_window_is_shut(
    client: TestClient, db, grid, teacher_login, window
):
    window(open_now=False)
    teacher_login()

    response = client.get(f"{ME}/availability")

    assert response.status_code == 200
    assert response.json()["window_open"] is False
    assert response.json()["cells"] == []


def test_a_submission_raises_the_dashboard_count(
    client: TestClient, db, committee, grid, make_teacher, make_account, sign_in, window
):
    day, periods = grid
    window(open_now=True)
    teacher = make_teacher(code="AA", name="Teacher AA", email="aa@example.edu")
    make_account(role="teacher", email="aa@example.edu", teacher_id=teacher.id)

    sign_in()
    before = client.get("/api/v1/dashboard").json()["availability"]
    assert before["submitted"] == 0
    assert before["total"] == 1

    sign_in(email="aa@example.edu")
    client.put(
        f"{ME}/availability",
        json={
            "cells": [
                {
                    "day_id": day.id,
                    "period_id": periods[0].id,
                    "status": "unavailable",
                    "reason": None,
                }
            ]
        },
    )

    sign_in()
    after = client.get("/api/v1/dashboard").json()["availability"]
    assert after["submitted"] == 1


def test_a_placeholder_teacher_is_not_counted_as_someone_to_ask(
    client: TestClient, db, committee, make_teacher, sign_in
):
    make_teacher(code="AA", name="Teacher AA")
    make_teacher(code="TBA", name="To be announced")
    db.scalars(select(Teacher).where(Teacher.code == "TBA")).one().is_placeholder = True
    db.flush()
    sign_in()

    counts = client.get("/api/v1/dashboard").json()["availability"]

    assert counts["total"] == 1


# --- the boundary ----------------------------------------------------------


def test_a_committee_account_may_not_use_the_teacher_endpoints(
    client: TestClient, db, committee, sign_in
):
    sign_in()

    assert client.get(f"{ME}/routine").status_code == 403
    assert client.get(f"{ME}/availability").status_code == 403
    assert client.put(f"{ME}/availability", json={"cells": []}).status_code == 403


def test_a_teacher_may_not_reach_another_teachers_grid_through_time_off(
    client: TestClient, db, grid, make_teacher, teacher_login
):
    other = make_teacher(code="BB", name="Teacher BB", email="bb@example.edu")
    teacher_login()

    read = client.get("/api/v1/time-off", params={"owner": "teacher", "id": other.id})
    wrote = client.put(
        "/api/v1/time-off",
        params={"owner": "teacher", "id": other.id},
        json={"cells": []},
    )

    assert read.status_code == 403
    assert wrote.status_code == 403


def test_a_teacher_only_ever_writes_their_own_rows(
    client: TestClient, db, grid, make_teacher, teacher_login, window
):
    day, periods = grid
    window(open_now=True)
    other = make_teacher(code="BB", name="Teacher BB", email="bb@example.edu")
    db.add(
        TimeOff(
            teacher_id=other.id,
            day_id=day.id,
            period_id=periods[0].id,
            status="unavailable",
        )
    )
    db.flush()
    mine = teacher_login()

    client.put(
        f"{ME}/availability",
        json={
            "cells": [
                {
                    "day_id": day.id,
                    "period_id": periods[1].id,
                    "status": "preferred",
                    "reason": None,
                }
            ]
        },
    )

    db.expire_all()
    theirs = db.scalars(select(TimeOff).where(TimeOff.teacher_id == other.id)).all()
    ours = db.scalars(select(TimeOff).where(TimeOff.teacher_id == mine.id)).all()

    # Replacing one teacher's grid must leave every other teacher's alone.
    assert len(theirs) == 1
    assert len(ours) == 1


def test_signing_out_closes_the_teacher_endpoints(client: TestClient, db, teacher_login):
    teacher_login()
    client.post("/api/v1/auth/logout")

    assert client.get(f"{ME}/availability").status_code == 401


# --- helpers ---------------------------------------------------------------


def _lesson(client, course, klass, teacher_ids):
    """One lesson of one period and the id of its card."""
    response = client.post(
        "/api/v1/lessons",
        json={
            "course_id": course.id,
            "teacher_ids": list(teacher_ids),
            "audiences": [{"class_id": klass.id, "group_id": None}],
            "length_periods": 1,
            "per_week": 1,
            "week_pattern": "all",
            "room_mode": "none",
            "room_group_id": None,
            "fixed_room_id": None,
            "allow_same_day": True,
            "note": None,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["cards"][0]["id"]


def _published(db, client, committee, placements):
    """A published version holding the placements given."""
    version = RoutineVersion(
        name="Published",
        status="draft",
        source="manual",
        created_by=committee.id,
    )
    db.add(version)
    db.flush()
    for card_id, day_id, period_id in placements:
        db.add(
            Placement(
                version_id=version.id,
                card_id=card_id,
                day_id=day_id,
                period_id=period_id,
                room_id=None,
            )
        )
    db.flush()

    response = client.post(f"/api/v1/routines/{version.id}/publish")
    assert response.status_code == 200, response.text
    return version
