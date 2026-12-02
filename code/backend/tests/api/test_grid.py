"""Tests for the period grid endpoints."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import User
from app.services.seed import ensure_default_grid

GRID = "/api/v1/grid"
DAYS = "/api/v1/grid/days"
PERIODS = "/api/v1/grid/periods"

WEEK = [
    {"name": "Monday", "short_name": "Mon", "is_active": True},
    {"name": "Tuesday", "short_name": "Tue", "is_active": True},
]


def test_the_public_may_not_read_the_grid(client: TestClient) -> None:
    response = client.get(GRID)

    assert response.status_code == 401


def test_a_teacher_may_read_the_grid(
    client: TestClient, make_teacher, make_account, sign_in
) -> None:
    teacher = make_teacher()
    make_account(email="teacher@example.edu", role="teacher", teacher_id=teacher.id)
    sign_in(email="teacher@example.edu")

    response = client.get(GRID)

    assert response.status_code == 200


def test_a_teacher_may_not_change_the_grid(
    client: TestClient, make_teacher, make_account, sign_in
) -> None:
    teacher = make_teacher()
    make_account(email="teacher@example.edu", role="teacher", teacher_id=teacher.id)
    sign_in(email="teacher@example.edu")

    response = client.put(DAYS, json=WEEK)

    assert response.status_code == 403


def test_the_default_grid_is_the_iut_week(
    client: TestClient, committee: User, db: Session, sign_in
) -> None:
    ensure_default_grid(db)
    db.flush()
    sign_in()

    grid = client.get(GRID).json()

    assert len(grid["days"]) == 7
    assert [day["name"] for day in grid["days"] if day["is_active"]] == [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
    ]
    assert len(grid["periods"]) == 6
    assert [p["number"] for p in grid["periods"] if p["starts_block"]] == [1, 3, 5]
    assert [p["number"] for p in grid["periods"] if p["break_after"]] == [4]
    assert grid["periods"][0]["start_time"] == "08:00:00"


def test_the_default_grid_is_written_only_once(db: Session, make_day) -> None:
    make_day(name="Someday", short_name="Som", sort_order=1)

    assert ensure_default_grid(db) is False


def test_the_days_keep_the_order_they_were_sent(
    client: TestClient, committee: User, sign_in
) -> None:
    sign_in()

    response = client.put(DAYS, json=WEEK)

    assert response.status_code == 200
    assert [day["name"] for day in response.json()] == ["Monday", "Tuesday"]
    assert [day["sort_order"] for day in response.json()] == [1, 2]


def test_the_days_can_be_reordered_and_renamed(
    client: TestClient, committee: User, sign_in
) -> None:
    sign_in()
    saved = client.put(DAYS, json=WEEK).json()
    monday, tuesday = saved[0], saved[1]

    response = client.put(
        DAYS,
        json=[
            {"id": tuesday["id"], "name": "Tuesday", "short_name": "Tue", "is_active": True},
            {"id": monday["id"], "name": "Monday", "short_name": "Mo", "is_active": False},
        ],
    )

    assert response.status_code == 200
    assert [day["name"] for day in response.json()] == ["Tuesday", "Monday"]
    assert [day["sort_order"] for day in response.json()] == [1, 2]
    assert response.json()[1]["short_name"] == "Mo"
    assert response.json()[1]["is_active"] is False


def test_a_day_the_new_list_leaves_out_is_removed(
    client: TestClient, committee: User, sign_in
) -> None:
    sign_in()
    saved = client.put(DAYS, json=WEEK).json()

    client.put(
        DAYS,
        json=[{"id": saved[0]["id"], "name": "Monday", "short_name": "Mon", "is_active": True}],
    )

    assert [day["name"] for day in client.get(GRID).json()["days"]] == ["Monday"]


def test_the_week_may_not_lose_every_day(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.put(DAYS, json=[{"name": "Monday", "short_name": "Mon", "is_active": False}])

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["days"] == "Keep at least one day."


def test_two_days_may_not_share_a_name(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.put(
        DAYS,
        json=[
            {"name": "Monday", "short_name": "Mon", "is_active": True},
            {"name": "monday", "short_name": "Mo2", "is_active": True},
        ],
    )

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["1.name"] == "Day names must be different."


def test_a_short_name_needs_two_to_four_letters(
    client: TestClient, committee: User, sign_in
) -> None:
    sign_in()

    response = client.put(DAYS, json=[{"name": "Monday", "short_name": "M"}])

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["0.short_name"] == "Use 2 to 4 characters."


def test_an_unknown_day_is_refused(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.put(
        DAYS, json=[{"id": 9999, "name": "Monday", "short_name": "Mon", "is_active": True}]
    )

    assert response.status_code == 404


def test_the_periods_are_numbered_by_their_order(
    client: TestClient, committee: User, sign_in
) -> None:
    sign_in()

    response = client.put(
        PERIODS,
        json=[
            {"start_time": "08:00", "end_time": "09:15", "starts_block": True},
            {"start_time": "09:15", "end_time": "10:30", "break_after": True},
        ],
    )

    assert response.status_code == 200
    assert [period["number"] for period in response.json()] == [1, 2]
    assert response.json()[0]["starts_block"] is True
    assert response.json()[1]["break_after"] is True
    assert client.get(GRID).json()["periods"][1]["start_time"] == "09:15:00"


def test_the_periods_are_renumbered_when_the_first_one_goes(
    client: TestClient, committee: User, sign_in
) -> None:
    sign_in()
    saved = client.put(
        PERIODS,
        json=[
            {"start_time": "08:00", "end_time": "09:15"},
            {"start_time": "09:15", "end_time": "10:30"},
        ],
    ).json()

    response = client.put(
        PERIODS,
        json=[{"id": saved[1]["id"], "start_time": "09:15", "end_time": "10:30"}],
    )

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": saved[1]["id"],
            "number": 1,
            "start_time": "09:15:00",
            "end_time": "10:30:00",
            "starts_block": False,
            "break_after": False,
        }
    ]


def test_a_period_must_end_after_it_starts(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.put(PERIODS, json=[{"start_time": "09:15", "end_time": "08:00"}])

    assert response.status_code == 422
    expected = "The end time must be after the start time."
    assert response.json()["error"]["fields"]["0.end_time"] == expected


def test_two_periods_may_not_overlap(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.put(
        PERIODS,
        json=[
            {"start_time": "08:00", "end_time": "09:15"},
            {"start_time": "09:00", "end_time": "10:30"},
        ],
    )

    assert response.status_code == 422
    expected = "Period 2 overlaps period 1."
    assert response.json()["error"]["fields"]["1.start_time"] == expected


def test_a_day_may_not_lose_all_its_periods(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.put(PERIODS, json=[])

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["periods"] == "Keep at least one period."
