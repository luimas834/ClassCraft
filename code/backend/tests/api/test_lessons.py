"""The lesson and fixed-card endpoints."""

from fastapi.testclient import TestClient

LESSONS = "/api/v1/lessons"


def lesson_payload(
    course,
    klass,
    *,
    per_week=2,
    length=1,
    teachers=None,
    audiences=None,
):
    return {
        "course_id": course.id,
        "teacher_ids": teachers if teachers is not None else [],
        "audiences": (
            audiences
            if audiences is not None
            else [{"class_id": klass.id, "group_id": None}]
        ),
        "length_periods": length,
        "per_week": per_week,
        "week_pattern": "all",
        "room_mode": "none",
        "room_group_id": None,
        "fixed_room_id": None,
        "allow_same_day": False,
        "note": None,
    }


def test_create_lesson_makes_one_card_per_weekly_meeting(
    client: TestClient, committee, make_course, make_class, sign_in
):
    course, klass = make_course(), make_class()
    sign_in()

    response = client.post(LESSONS, json=lesson_payload(course, klass))

    assert response.status_code == 201, response.text
    lesson = response.json()
    assert [card["ordinal"] for card in lesson["cards"]] == [1, 2]
    assert client.get(f"{LESSONS}/{lesson['id']}").json()["per_week"] == 2


def test_updating_per_week_adds_and_removes_highest_ordinals(
    client: TestClient, committee, make_course, make_class, sign_in
):
    course, klass = make_course(), make_class()
    sign_in()
    created = client.post(
        LESSONS, json=lesson_payload(course, klass, per_week=2)
    ).json()
    lesson_id = created["id"]

    raised = client.put(
        f"{LESSONS}/{lesson_id}",
        json=lesson_payload(course, klass, per_week=4),
    )
    assert raised.status_code == 200
    assert [card["ordinal"] for card in raised.json()["cards"]] == [1, 2, 3, 4]

    lowered = client.put(
        f"{LESSONS}/{lesson_id}",
        json=lesson_payload(course, klass, per_week=1),
    )
    assert [card["ordinal"] for card in lowered.json()["cards"]] == [1]


def test_lesson_requires_at_least_one_audience(
    client: TestClient, committee, make_course, make_class, sign_in
):
    course, klass = make_course(), make_class()
    sign_in()

    response = client.post(
        LESSONS, json=lesson_payload(course, klass, audiences=[])
    )

    assert response.status_code == 422
    assert "audiences" in response.json()["error"]["fields"]


def test_a_group_must_belong_to_the_selected_class(
    client: TestClient, committee, make_course, make_class, sign_in
):
    course = make_course()
    first = make_class(groups=("1A",))
    second = make_class(code="CSE1-S2", groups=("2A",))
    group_id = first.divisions[0].groups[0].id
    body = lesson_payload(
        course,
        second,
        audiences=[{"class_id": second.id, "group_id": group_id}],
    )
    sign_in()

    response = client.post(LESSONS, json=body)

    assert response.status_code == 422


def test_joint_lesson_can_target_two_classes(
    client, committee, make_course, make_class, sign_in
):
    course = make_course()
    first = make_class()
    second = make_class(code="CSE1-S2")
    body = lesson_payload(
        course,
        first,
        audiences=[
            {"class_id": first.id},
            {"class_id": second.id},
        ],
    )
    sign_in()

    response = client.post(LESSONS, json=body)

    assert response.status_code == 201
    assert len(response.json()["audiences"]) == 2


def test_whole_class_and_its_group_cannot_overlap_in_one_lesson(
    client, committee, make_course, make_class, sign_in
):
    course = make_course()
    klass = make_class(groups=("1A",))
    group_id = klass.divisions[0].groups[0].id
    body = lesson_payload(
        course,
        klass,
        audiences=[
            {"class_id": klass.id},
            {"class_id": klass.id, "group_id": group_id},
        ],
    )
    sign_in()

    response = client.post(LESSONS, json=body)

    assert response.status_code == 422


def test_fixed_card_rejects_a_slot_that_breaks_h2(
    client: TestClient,
    committee,
    make_course,
    make_class,
    make_day,
    make_period,
    sign_in,
):
    course, klass = make_course(), make_class()
    day = make_day()
    first = make_period(number=1, starts_block=True)
    make_period(number=2, starts_block=False)
    body = lesson_payload(course, klass, per_week=1, length=2)
    sign_in()

    created = client.post(LESSONS, json=body)
    assert created.status_code == 201, created.text
    card_id = created.json()["cards"][0]["id"]

    valid = client.put(
        f"/api/v1/cards/{card_id}/fixed",
        json={
            "day_id": day.id,
            "period_id": first.id,
            "reason": "committee",
        },
    )
    assert valid.status_code == 200

    invalid_period = make_period(number=3, starts_block=False)
    invalid = client.put(
        f"/api/v1/cards/{card_id}/fixed",
        json={
            "day_id": day.id,
            "period_id": invalid_period.id,
            "reason": "committee",
        },
    )
    assert invalid.status_code == 422


def test_multi_period_lesson_needs_a_valid_block(
    client, committee, make_course, make_class, sign_in
):
    course, klass = make_course(), make_class()
    sign_in()

    response = client.post(
        LESSONS,
        json=lesson_payload(course, klass, length=2),
    )

    assert response.status_code == 422
    assert "length_periods" in response.json()["error"]["fields"]


def test_room_group_mode_requires_a_room_group(
    client, committee, make_course, make_class, sign_in
):
    course, klass = make_course(), make_class()
    body = lesson_payload(course, klass)
    body["room_mode"] = "group"
    sign_in()

    response = client.post(LESSONS, json=body)

    assert response.status_code == 422
    assert "room_group_id" in response.json()["error"]["fields"]


def test_teacher_role_cannot_manage_lessons(
    client, make_teacher, make_account, sign_in
):
    teacher = make_teacher()
    make_account(
        email="teacher@example.edu", role="teacher", teacher_id=teacher.id
    )
    sign_in(email="teacher@example.edu")

    assert client.get(LESSONS).status_code == 403


def test_room_group_with_a_lesson_cannot_be_deleted(
    client, committee, make_course, make_class, make_room_group, sign_in
):
    course, klass = make_course(), make_class()
    room_group = make_room_group()
    body = lesson_payload(course, klass)
    body["room_mode"] = "group"
    body["room_group_id"] = room_group.id
    sign_in()
    created = client.post(LESSONS, json=body)
    assert created.status_code == 201, created.text

    response = client.delete(f"/api/v1/room-groups/{room_group.id}")

    assert response.status_code == 409


def test_room_group_lessons_count_for_rooms_in_the_group(
    client,
    committee,
    make_course,
    make_class,
    make_room_group,
    make_room,
    sign_in,
):
    course, klass = make_course(), make_class()
    room_group = make_room_group()
    room = make_room(room_group_id=room_group.id)
    body = lesson_payload(course, klass, per_week=2)
    body["room_mode"] = "group"
    body["room_group_id"] = room_group.id
    sign_in()
    created = client.post(LESSONS, json=body)
    assert created.status_code == 201, created.text

    room_row = client.get(f"/api/v1/rooms/{room.id}").json()

    assert room_row["lesson_count"] == 1
    assert room_row["periods_per_week"] == 2


def test_fixed_room_with_a_lesson_cannot_be_deleted(
    client, committee, make_course, make_class, make_room, sign_in
):
    course, klass = make_course(), make_class()
    room = make_room(name="R-1", kind="classroom")
    body = lesson_payload(course, klass)
    body["room_mode"] = "fixed"
    body["fixed_room_id"] = room.id
    sign_in()
    created = client.post(LESSONS, json=body)
    assert created.status_code == 201, created.text

    response = client.delete(f"/api/v1/rooms/{room.id}")

    assert response.status_code == 409


def test_teacher_with_a_lesson_cannot_be_deleted(
    client, committee, make_teacher, make_course, make_class, sign_in
):
    teacher = make_teacher()
    course, klass = make_course(), make_class()
    sign_in()
    created = client.post(
        LESSONS,
        json=lesson_payload(course, klass, teachers=[teacher.id]),
    )
    assert created.status_code == 201, created.text

    response = client.delete(f"/api/v1/teachers/{teacher.id}")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "in_use"


def test_lesson_counts_and_period_totals_are_real(
    client,
    committee,
    make_teacher,
    make_course,
    make_class,
    make_period,
    sign_in,
):
    teacher = make_teacher()
    course, klass = make_course(), make_class()
    make_period(number=1, starts_block=True)
    make_period(number=2, starts_block=False)
    sign_in()

    response = client.post(
        LESSONS,
        json=lesson_payload(
            course, klass, per_week=3, length=2, teachers=[teacher.id]
        ),
    )
    assert response.status_code == 201, response.text

    teacher_row = client.get(f"/api/v1/teachers/{teacher.id}").json()
    class_row = client.get(f"/api/v1/classes/{klass.id}").json()
    course_row = client.get(f"/api/v1/courses/{course.id}").json()
    assert teacher_row["lesson_count"] == 1
    assert class_row["lesson_count"] == 1
    assert course_row["lesson_count"] == 1
    assert teacher_row["periods_per_week"] == 6
    assert class_row["periods_per_week"] == 6
    assert course_row["periods_per_week"] == 6
