"""Dashboard tests (IT-27)."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.services.seed import DATASETS, SEED_DATA_DIR, ensure_default_grid, load_dataset

DASHBOARD = "/api/v1/dashboard"
SETTINGS = "/api/v1/settings"
DEMO = SEED_DATA_DIR / DATASETS["demo"]


@pytest.fixture()
def demo(db: Session) -> Session:
    ensure_default_grid(db)
    load_dataset(db, DEMO)
    db.commit()
    return db


def test_an_empty_database_has_every_count_at_zero(client: TestClient, committee, sign_in) -> None:
    sign_in()

    body = client.get(DASHBOARD).json()

    assert body["counts"] == {
        "teachers": 0,
        "rooms": 0,
        "classes": 0,
        "courses": 0,
        "lessons": 0,
        "cards": 0,
        # Nothing exists yet, so nothing is missing a size either.
        "classes_without_size": 0,
        "rooms_without_capacity": 0,
    }
    assert body["latest_draft"] is None
    assert body["published"] is None


def test_the_counts_match_the_demo_data(
    client: TestClient, demo: Session, committee, sign_in
) -> None:
    sign_in()

    counts = client.get(DASHBOARD).json()["counts"]

    assert counts["teachers"] == 6
    assert counts["rooms"] == 5
    assert counts["classes"] == 3
    assert counts["cards"] == 30


def test_the_first_step_is_done_once_there_are_cards(
    client: TestClient, demo: Session, committee, sign_in
) -> None:
    sign_in()

    steps = {step["key"]: step for step in client.get(DASHBOARD).json()["steps"]}

    assert steps["data"]["state"] == "done"
    assert "6 teachers" in steps["data"]["hint"]
    assert steps["generate"]["state"] == "done"
    assert steps["publish"]["state"] == "todo"


def test_the_check_step_waits_until_a_check_has_been_run(
    client: TestClient, demo: Session, committee, sign_in
) -> None:
    sign_in()
    before = client.get(DASHBOARD).json()
    assert before["last_check"] is None
    assert _step(before, "check")["state"] == "todo"

    client.post("/api/v1/checks/run")

    after = client.get(DASHBOARD).json()
    assert after["last_check"]["errors"] == 0
    assert _step(after, "check")["state"] == "done"


def test_the_window_setting_is_reported_and_can_be_changed(
    client: TestClient, demo: Session, committee, sign_in
) -> None:
    sign_in()
    assert client.get(DASHBOARD).json()["availability"]["window_open"] is False

    client.patch(SETTINGS, json={"availability_window_open": True})

    assert client.get(DASHBOARD).json()["availability"]["window_open"] is True


def test_an_empty_name_in_the_settings_is_refused(client: TestClient, committee, sign_in) -> None:
    sign_in()

    response = client.patch(SETTINGS, json={"department_name": "   "})

    assert response.status_code == 422, response.text
    assert "department_name" in response.json()["error"]["fields"]


def test_a_deadline_in_the_past_is_refused(client: TestClient, committee, sign_in) -> None:
    sign_in()

    response = client.patch(SETTINGS, json={"availability_deadline": "2020-01-01"})

    assert response.status_code == 422, response.text


def test_recent_activity_shows_the_newest_first(
    client: TestClient, demo: Session, committee, sign_in
) -> None:
    sign_in()
    client.post("/api/v1/checks/run")

    rows = client.get(DASHBOARD).json()["recent_activity"]

    assert rows
    assert rows[0]["action"] == "checks.run"
    assert rows[0]["user"] == committee.full_name


def test_a_teacher_may_not_open_the_dashboard(
    client: TestClient, make_account, make_teacher, sign_in
) -> None:
    teacher = make_teacher()
    make_account(email="teacher@example.edu", role="teacher", teacher_id=teacher.id)
    sign_in(email="teacher@example.edu")

    assert client.get(DASHBOARD).status_code == 403


def _step(body: dict, key: str) -> dict:
    return next(step for step in body["steps"] if step["key"] == key)
