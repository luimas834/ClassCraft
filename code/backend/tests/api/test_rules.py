"""Rules API tests (IT-27)."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Card, ConstraintSetting

RULES = "/api/v1/rules"


def test_the_list_has_the_core_rules_the_switches_and_the_preferences(
    client: TestClient, committee, sign_in
) -> None:
    sign_in()

    body = client.get(RULES).json()

    assert [rule["code"] for rule in body["core"]] == [
        "H1",
        "H2",
        "H3",
        "H4",
        "H5",
        "H6",
        "H7",
        "H11",
    ]
    assert [rule["code"] for rule in body["switches"]] == ["H8", "H9", "H10", "H12"]
    assert [rule["code"] for rule in body["preferences"]] == ["S1", "S2", "S3", "S4"]


def test_every_rule_carries_a_sentence_a_member_can_read(
    client: TestClient, committee, sign_in
) -> None:
    sign_in()
    body = client.get(RULES).json()

    for group in ("core", "switches", "preferences"):
        for rule in body[group]:
            assert rule["title"]
            assert rule["description"].endswith(".")


def test_a_preference_weight_can_be_changed(
    client: TestClient, db: Session, committee, sign_in
) -> None:
    sign_in()

    response = client.patch(f"{RULES}/S1", json={"weight": 8})

    assert response.status_code == 200, response.text
    assert response.json()["weight"] == 8
    assert client.get(RULES).json()["preferences"][0]["weight"] == 8


def test_a_weight_above_ten_is_refused(client: TestClient, committee, sign_in) -> None:
    sign_in()

    response = client.patch(f"{RULES}/S1", json={"weight": 11})

    assert response.status_code == 422, response.text
    assert "weight" in response.json()["error"]["fields"]


def test_a_core_rule_cannot_be_switched_off(client: TestClient, committee, sign_in) -> None:
    sign_in()

    response = client.patch(f"{RULES}/H1", json={"enabled": False})

    assert response.status_code == 422, response.text
    assert "code" in response.json()["error"]["fields"]


def test_the_periods_in_a_row_parameter_has_a_range(client: TestClient, committee, sign_in) -> None:
    sign_in()

    good = client.patch(f"{RULES}/S4", json={"params": {"max_consecutive": 4}})
    bad = client.patch(f"{RULES}/S4", json={"params": {"max_consecutive": 9}})

    assert good.status_code == 200, good.text
    assert good.json()["params"]["max_consecutive"] == 4
    assert bad.status_code == 422, bad.text


def test_a_switch_can_be_turned_off(client: TestClient, db: Session, committee, sign_in) -> None:
    sign_in()

    client.patch(f"{RULES}/H9", json={"enabled": False})

    db.expire_all()
    assert db.get(ConstraintSetting, "H9").enabled is False


def test_reset_puts_every_rule_back(client: TestClient, committee, sign_in) -> None:
    sign_in()
    client.patch(f"{RULES}/S1", json={"weight": 9})
    client.patch(f"{RULES}/H9", json={"enabled": False})

    body = client.post(f"{RULES}/reset").json()

    assert body["preferences"][0]["weight"] == 3
    assert body["switches"][1]["enabled"] is True


def test_a_fixed_card_appears_as_a_specific_rule(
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
    day = make_day()
    period = make_period(number=1, starts_block=True)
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
    card_id = created.json()["cards"][0]["id"]

    card = db.get(Card, card_id)
    card.fixed_day_id = day.id
    card.fixed_period_id = period.id
    card.fixed_reason = "external"
    db.commit()

    specific = client.get(RULES).json()["specific"]

    assert any(rule["type"] == "fixed_card" for rule in specific)
    assert "Monday, period 1" in specific[0]["label"]
    assert specific[0]["detail"] == "Decided outside the department."


def test_a_teacher_may_not_change_a_rule(
    client: TestClient, make_account, make_teacher, sign_in
) -> None:
    teacher = make_teacher()
    make_account(email="teacher@example.edu", role="teacher", teacher_id=teacher.id)
    sign_in(email="teacher@example.edu")

    assert client.patch(f"{RULES}/S1", json={"weight": 1}).status_code == 403
