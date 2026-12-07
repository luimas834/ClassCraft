"""Changing a draft through the API: options, moves, unplacing and locks.

Every test builds a small department by hand — a few days and periods, two
rooms, two classes, a shared teacher — so the slot each assertion talks about
can be worked out on paper.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.models import Placement, RoutineVersion

ROUTINES = "/api/v1/routines"


@pytest.fixture()
def grid(make_day, make_period):
    """Two days of three periods, every one of them able to start a block."""
    days = [
        make_day(name="Monday", short_name="Mon", sort_order=1),
        make_day(name="Tuesday", short_name="Tue", sort_order=2),
    ]
    periods = [make_period(number=number, starts_block=True) for number in (1, 2, 3)]
    return days, periods


def _lesson(client, course, audiences, teacher_ids=(), **changes):
    """Create one lesson and return the id of its single card."""
    body = {
        "course_id": course.id,
        "teacher_ids": list(teacher_ids),
        "audiences": audiences,
        "length_periods": 1,
        "per_week": 1,
        "week_pattern": "all",
        "room_mode": "none",
        "room_group_id": None,
        "fixed_room_id": None,
        "allow_same_day": True,
        "note": None,
    }
    body.update(changes)
    response = client.post("/api/v1/lessons", json=body)
    assert response.status_code == 201, response.text
    return response.json()["cards"][0]["id"]


def _draft(db, committee, placements=()):
    """A draft version holding the placements given."""
    version = RoutineVersion(
        name="Draft",
        status="draft",
        source="generated",
        created_by=committee.id,
        score=99,
        score_detail={"S1": {"penalty": 33, "weight": 3}},
    )
    db.add(version)
    db.flush()
    for card_id, day_id, period_id, room_id, locked in placements:
        db.add(
            Placement(
                version_id=version.id,
                card_id=card_id,
                day_id=day_id,
                period_id=period_id,
                room_id=room_id,
                is_locked=locked,
            )
        )
    db.flush()
    return version


# --- the options of one card -----------------------------------------------


def test_options_cover_every_slot_of_the_grid(
    client: TestClient, db, committee, grid, make_course, make_class, sign_in
):
    days, periods = grid
    course, klass = make_course(), make_class()
    sign_in()
    card_id = _lesson(client, course, [{"class_id": klass.id, "group_id": None}])
    version = _draft(db, committee)
    sign_in()

    response = client.get(f"{ROUTINES}/{version.id}/cards/{card_id}/options")

    assert response.status_code == 200, response.text
    slots = response.json()["slots"]
    assert len(slots) == len(days) * len(periods)
    assert {slot["state"] for slot in slots} == {"free"}


def test_a_teacher_already_busy_makes_a_slot_clash(
    client: TestClient, db, committee, grid, make_course, make_class, make_teacher, sign_in
):
    days, periods = grid
    teacher = make_teacher()
    first, second = make_class(code="K1"), make_class(code="K2")
    sign_in()
    busy = _lesson(
        client,
        make_course(code="CSE 1101"),
        [{"class_id": first.id, "group_id": None}],
        teacher_ids=[teacher.id],
    )
    moving = _lesson(
        client,
        make_course(code="CSE 1102"),
        [{"class_id": second.id, "group_id": None}],
        teacher_ids=[teacher.id],
    )
    version = _draft(db, committee, [(busy, days[0].id, periods[0].id, None, False)])
    sign_in()

    slots = client.get(f"{ROUTINES}/{version.id}/cards/{moving}/options").json()["slots"]
    taken = _slot(slots, days[0].id, periods[0].id)

    assert taken["state"] == "clash"
    assert [reason["rule"] for reason in taken["reasons"]] == ["H3"]
    assert taken["reasons"][0]["other_card_id"] == busy
    # Every other slot of the week is still free.
    assert sum(1 for slot in slots if slot["state"] == "free") == len(days) * len(periods) - 1


def test_a_class_already_in_a_lesson_makes_a_slot_clash(
    client: TestClient, db, committee, grid, make_course, make_class, sign_in
):
    days, periods = grid
    klass = make_class()
    sign_in()
    busy = _lesson(client, make_course(code="CSE 1101"), [{"class_id": klass.id, "group_id": None}])
    moving = _lesson(
        client, make_course(code="CSE 1102"), [{"class_id": klass.id, "group_id": None}]
    )
    version = _draft(db, committee, [(busy, days[1].id, periods[2].id, None, False)])
    sign_in()

    slots = client.get(f"{ROUTINES}/{version.id}/cards/{moving}/options").json()["slots"]
    taken = _slot(slots, days[1].id, periods[2].id)

    assert taken["state"] == "clash"
    assert [reason["rule"] for reason in taken["reasons"]] == ["H5"]


def test_the_only_room_being_taken_makes_a_slot_clash(
    client: TestClient,
    db,
    committee,
    grid,
    make_course,
    make_class,
    make_room_group,
    make_room,
    sign_in,
):
    days, periods = grid
    group = make_room_group()
    make_room(room_group_id=group.id)
    first, second = make_class(code="K1"), make_class(code="K2")
    sign_in()
    busy = _lesson(
        client,
        make_course(code="CSE 1101"),
        [{"class_id": first.id, "group_id": None}],
        room_mode="group",
        room_group_id=group.id,
    )
    moving = _lesson(
        client,
        make_course(code="CSE 1102"),
        [{"class_id": second.id, "group_id": None}],
        room_mode="group",
        room_group_id=group.id,
    )
    rooms = client.get("/api/v1/rooms").json()["items"]
    version = _draft(db, committee, [(busy, days[0].id, periods[1].id, rooms[0]["id"], False)])
    sign_in()

    slots = client.get(f"{ROUTINES}/{version.id}/cards/{moving}/options").json()["slots"]
    taken = _slot(slots, days[0].id, periods[1].id)

    assert taken["state"] == "clash"
    assert taken["free_room_ids"] == []
    assert [reason["rule"] for reason in taken["reasons"]] == ["H4"]


def test_a_long_lesson_cannot_start_where_it_would_not_fit(
    client: TestClient, db, committee, make_day, make_period, make_course, make_class, sign_in
):
    day = make_day()
    periods = [
        make_period(number=1, starts_block=True),
        make_period(number=2, starts_block=False),
        make_period(number=3, starts_block=True),
    ]
    course, klass = make_course(), make_class()
    sign_in()
    card_id = _lesson(
        client,
        course,
        [{"class_id": klass.id, "group_id": None}],
        length_periods=2,
    )
    version = _draft(db, committee)
    sign_in()

    slots = client.get(f"{ROUTINES}/{version.id}/cards/{card_id}/options").json()["slots"]
    states = {slot["period_id"]: slot["state"] for slot in slots if slot["day_id"] == day.id}

    # Period 1 starts a block and period 2 follows it, so a two-period lesson
    # fits there. Period 2 is not a block start, and period 3 has nothing
    # after it.
    assert states[periods[0].id] == "free"
    assert states[periods[1].id] == "blocked"
    assert states[periods[2].id] == "blocked"


def test_a_fixed_card_is_blocked_everywhere_but_its_own_slot(
    client: TestClient, db, committee, grid, make_course, make_class, sign_in
):
    days, periods = grid
    course, klass = make_course(), make_class()
    sign_in()
    card_id = _lesson(client, course, [{"class_id": klass.id, "group_id": None}])

    fixed = client.put(
        f"/api/v1/cards/{card_id}/fixed",
        json={"day_id": days[1].id, "period_id": periods[0].id, "reason": "committee"},
    )
    assert fixed.status_code in (200, 204), fixed.text

    version = _draft(db, committee)
    sign_in()

    slots = client.get(f"{ROUTINES}/{version.id}/cards/{card_id}/options").json()["slots"]
    free = [slot for slot in slots if slot["state"] == "free"]

    assert len(free) == 1
    assert (free[0]["day_id"], free[0]["period_id"]) == (days[1].id, periods[0].id)


# --- moving a card ---------------------------------------------------------


def test_moving_to_a_free_slot_saves_it_and_moves_the_revision_on(
    client: TestClient, db, committee, grid, make_course, make_class, sign_in
):
    days, periods = grid
    course, klass = make_course(), make_class()
    sign_in()
    card_id = _lesson(client, course, [{"class_id": klass.id, "group_id": None}])
    version = _draft(db, committee)
    before = version.revision
    sign_in()

    response = client.put(
        f"{ROUTINES}/{version.id}/placements/{card_id}",
        json={
            "day_id": days[0].id,
            "period_id": periods[2].id,
            "room_id": None,
            "revision": before,
        },
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["revision"] == before + 1
    assert body["placement"]["day_id"] == days[0].id
    assert body["placement"]["period_id"] == periods[2].id


def test_moving_a_card_by_hand_makes_the_routine_a_manual_one(
    client: TestClient, db, committee, grid, make_course, make_class, sign_in
):
    days, periods = grid
    course, klass = make_course(), make_class()
    sign_in()
    card_id = _lesson(client, course, [{"class_id": klass.id, "group_id": None}])
    version = _draft(db, committee)
    sign_in()

    client.put(
        f"{ROUTINES}/{version.id}/placements/{card_id}",
        json={
            "day_id": days[0].id,
            "period_id": periods[0].id,
            "room_id": None,
            "revision": version.revision,
        },
    )

    db.expire_all()
    again = db.get(RoutineVersion, version.id)
    assert again.source == "manual"
    # The score the solver gave no longer describes what is on the grid, so it
    # is cleared and worked out again when the routine is read.
    assert again.score is None


def test_a_move_that_clashes_is_refused_until_it_is_forced(
    client: TestClient, db, committee, grid, make_course, make_class, make_teacher, sign_in
):
    days, periods = grid
    teacher = make_teacher()
    first, second = make_class(code="K1"), make_class(code="K2")
    sign_in()
    busy = _lesson(
        client,
        make_course(code="CSE 1101"),
        [{"class_id": first.id, "group_id": None}],
        teacher_ids=[teacher.id],
    )
    moving = _lesson(
        client,
        make_course(code="CSE 1102"),
        [{"class_id": second.id, "group_id": None}],
        teacher_ids=[teacher.id],
    )
    version = _draft(db, committee, [(busy, days[0].id, periods[0].id, None, False)])
    sign_in()

    slot = {
        "day_id": days[0].id,
        "period_id": periods[0].id,
        "room_id": None,
        "revision": version.revision,
    }
    refused = client.put(f"{ROUTINES}/{version.id}/placements/{moving}", json=slot)

    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "clash"
    assert refused.json()["error"]["reasons"][0]["rule"] == "H3"

    forced = client.put(
        f"{ROUTINES}/{version.id}/placements/{moving}",
        json={**slot, "force": True},
    )
    assert forced.status_code == 200, forced.text
    # The clash is now part of the routine, and the problems list says so.
    assert any(problem["rule"] == "H3" for problem in forced.json()["problems"])


def test_a_move_to_a_blocked_slot_is_refused_with_422(
    client: TestClient, db, committee, make_day, make_period, make_course, make_class, sign_in
):
    day = make_day()
    periods = [
        make_period(number=1, starts_block=True),
        make_period(number=2, starts_block=False),
    ]
    course, klass = make_course(), make_class()
    sign_in()
    card_id = _lesson(
        client,
        course,
        [{"class_id": klass.id, "group_id": None}],
        length_periods=2,
    )
    version = _draft(db, committee)
    sign_in()

    response = client.put(
        f"{ROUTINES}/{version.id}/placements/{card_id}",
        json={
            "day_id": day.id,
            "period_id": periods[1].id,
            "room_id": None,
            "revision": version.revision,
        },
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "blocked"


def test_an_old_revision_is_refused(
    client: TestClient, db, committee, grid, make_course, make_class, sign_in
):
    days, periods = grid
    course, klass = make_course(), make_class()
    sign_in()
    card_id = _lesson(client, course, [{"class_id": klass.id, "group_id": None}])
    version = _draft(db, committee)
    stale = version.revision
    sign_in()

    first = client.put(
        f"{ROUTINES}/{version.id}/placements/{card_id}",
        json={
            "day_id": days[0].id,
            "period_id": periods[0].id,
            "room_id": None,
            "revision": stale,
        },
    )
    assert first.status_code == 200, first.text

    again = client.put(
        f"{ROUTINES}/{version.id}/placements/{card_id}",
        json={
            "day_id": days[0].id,
            "period_id": periods[1].id,
            "room_id": None,
            "revision": stale,
        },
    )

    assert again.status_code == 409
    assert again.json()["error"]["code"] == "stale_revision"


def test_a_published_routine_cannot_be_edited(
    client: TestClient, db, committee, grid, make_course, make_class, sign_in
):
    days, periods = grid
    course, klass = make_course(), make_class()
    sign_in()
    card_id = _lesson(client, course, [{"class_id": klass.id, "group_id": None}])

    version = _draft(db, committee)
    version.status = "published"
    db.flush()
    sign_in()

    response = client.put(
        f"{ROUTINES}/{version.id}/placements/{card_id}",
        json={
            "day_id": days[0].id,
            "period_id": periods[0].id,
            "room_id": None,
            "revision": version.revision,
        },
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "not_draft"


def test_the_server_keeps_the_room_a_card_already_has(
    client: TestClient,
    db,
    committee,
    grid,
    make_course,
    make_class,
    make_room_group,
    make_room,
    sign_in,
):
    days, periods = grid
    group = make_room_group()
    make_room(name="R1", room_group_id=group.id)
    make_room(name="R2", room_group_id=group.id)
    course, klass = make_course(), make_class()
    sign_in()
    card_id = _lesson(
        client,
        course,
        [{"class_id": klass.id, "group_id": None}],
        room_mode="group",
        room_group_id=group.id,
    )
    rooms = client.get("/api/v1/rooms").json()["items"]
    second_room = rooms[1]["id"]
    version = _draft(db, committee, [(card_id, days[0].id, periods[0].id, second_room, False)])
    sign_in()

    response = client.put(
        f"{ROUTINES}/{version.id}/placements/{card_id}",
        json={
            "day_id": days[1].id,
            "period_id": periods[2].id,
            "room_id": None,
            "revision": version.revision,
        },
    )

    assert response.status_code == 200, response.text
    assert response.json()["placement"]["room_id"] == second_room


# --- unplacing and locking -------------------------------------------------


def test_unplacing_removes_the_card_from_the_grid(
    client: TestClient, db, committee, grid, make_course, make_class, sign_in
):
    days, periods = grid
    course, klass = make_course(), make_class()
    sign_in()
    card_id = _lesson(client, course, [{"class_id": klass.id, "group_id": None}])
    version = _draft(db, committee, [(card_id, days[0].id, periods[0].id, None, False)])
    sign_in()

    response = client.delete(
        f"{ROUTINES}/{version.id}/placements/{card_id}",
        params={"revision": version.revision},
    )

    assert response.status_code == 200, response.text
    assert db.scalar(select(Placement).where(Placement.card_id == card_id)) is None


def test_a_locked_card_cannot_be_unplaced(
    client: TestClient, db, committee, grid, make_course, make_class, sign_in
):
    days, periods = grid
    course, klass = make_course(), make_class()
    sign_in()
    card_id = _lesson(client, course, [{"class_id": klass.id, "group_id": None}])
    version = _draft(db, committee, [(card_id, days[0].id, periods[0].id, None, False)])
    sign_in()

    locked = client.post(
        f"{ROUTINES}/{version.id}/placements/{card_id}/lock",
        json={"locked": True, "revision": version.revision},
    )
    assert locked.status_code == 200, locked.text
    assert locked.json()["placement"]["is_locked"] is True

    refused = client.delete(
        f"{ROUTINES}/{version.id}/placements/{card_id}",
        params={"revision": locked.json()["revision"]},
    )

    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "locked"


def test_locking_every_card_reports_how_many_changed(
    client: TestClient, db, committee, grid, make_course, make_class, sign_in
):
    days, periods = grid
    first, second = make_class(code="K1"), make_class(code="K2")
    sign_in()
    one = _lesson(client, make_course(code="CSE 1101"), [{"class_id": first.id, "group_id": None}])
    two = _lesson(client, make_course(code="CSE 1102"), [{"class_id": second.id, "group_id": None}])
    version = _draft(
        db,
        committee,
        [
            (one, days[0].id, periods[0].id, None, False),
            (two, days[0].id, periods[1].id, None, False),
        ],
    )
    sign_in()

    response = client.post(
        f"{ROUTINES}/{version.id}/lock-all",
        json={"locked": True, "revision": version.revision},
    )

    assert response.status_code == 200, response.text
    assert response.json()["changed"] == 2

    # Doing it again changes nothing, because both are already locked.
    again = client.post(
        f"{ROUTINES}/{version.id}/lock-all",
        json={"locked": True, "revision": response.json()["revision"]},
    )
    assert again.json()["changed"] == 0


def test_locking_can_be_limited_to_one_class(
    client: TestClient, db, committee, grid, make_course, make_class, sign_in
):
    days, periods = grid
    first, second = make_class(code="K1"), make_class(code="K2")
    sign_in()
    one = _lesson(client, make_course(code="CSE 1101"), [{"class_id": first.id, "group_id": None}])
    two = _lesson(client, make_course(code="CSE 1102"), [{"class_id": second.id, "group_id": None}])
    version = _draft(
        db,
        committee,
        [
            (one, days[0].id, periods[0].id, None, False),
            (two, days[0].id, periods[1].id, None, False),
        ],
    )
    sign_in()

    response = client.post(
        f"{ROUTINES}/{version.id}/lock-all",
        json={"locked": True, "revision": version.revision, "class_id": first.id},
    )

    assert response.json()["changed"] == 1
    db.expire_all()
    rows = {
        row.card_id: row.is_locked
        for row in db.scalars(select(Placement).where(Placement.version_id == version.id)).all()
    }
    assert rows[one] is True
    assert rows[two] is False


# --- who may do any of this ------------------------------------------------


def test_a_teacher_may_not_read_the_options(
    client: TestClient,
    db,
    committee,
    grid,
    make_course,
    make_class,
    make_account,
    make_teacher,
    sign_in,
):
    days, periods = grid
    course, klass = make_course(), make_class()
    sign_in()
    card_id = _lesson(client, course, [{"class_id": klass.id, "group_id": None}])
    version = _draft(db, committee)

    teacher = make_teacher(code="ZZ")
    teacher_account = make_account(role="teacher", email="t@example.edu", teacher_id=teacher.id)
    sign_in(email=teacher_account.email)

    response = client.get(f"{ROUTINES}/{version.id}/cards/{card_id}/options")

    assert response.status_code == 403


def _slot(slots: list[dict], day_id: int, period_id: int) -> dict:
    """The one slot of the answer that is about this day and period."""
    return next(
        slot for slot in slots if slot["day_id"] == day_id and slot["period_id"] == period_id
    )
