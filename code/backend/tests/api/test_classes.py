"""Tests for the class endpoints, including the divisions and groups editor."""

from fastapi.testclient import TestClient

from app.models import User

CLASSES = "/api/v1/classes"

TWO_DIVISIONS = {
    "code": "CSE1-S1",
    "name": "First semester, section 1",
    "kind": "regular",
    "size": 60,
    "divisions": [
        {"name": "Lab groups", "groups": [{"name": "1A", "size": 30}, {"name": "1B"}]},
        {"name": "Electives", "groups": [{"name": "DOT"}, {"name": "English"}]},
    ],
}


def test_the_public_may_not_read_the_classes(client: TestClient) -> None:
    response = client.get(CLASSES)

    assert response.status_code == 401


def test_a_teacher_account_may_not_manage_classes(
    client: TestClient, make_teacher, make_account, sign_in
) -> None:
    teacher = make_teacher()
    make_account(email="teacher@example.edu", role="teacher", teacher_id=teacher.id)
    sign_in(email="teacher@example.edu")

    response = client.get(CLASSES)

    assert response.status_code == 403


def test_a_class_is_created_with_its_divisions_and_groups(
    client: TestClient, committee: User, sign_in
) -> None:
    sign_in()

    response = client.post(CLASSES, json=TWO_DIVISIONS)

    assert response.status_code == 201
    body = response.json()
    assert body["code"] == "CSE1-S1"
    assert len(body["divisions"]) == 2
    assert [group["name"] for group in body["divisions"][0]["groups"]] == ["1A", "1B"]
    assert body["divisions"][0]["groups"][0]["size"] == 30
    assert body["divisions"][0]["groups"][1]["size"] is None
    assert [division["sort_order"] for division in body["divisions"]] == [1, 2]
    # Every group carries the id the editor sends back on the next save.
    assert all(group["id"] for group in body["divisions"][1]["groups"])


def test_a_class_can_be_rewritten_keeping_the_groups_it_sends_back(
    client: TestClient, committee: User, sign_in
) -> None:
    sign_in()
    saved = client.post(CLASSES, json=TWO_DIVISIONS).json()
    labs = saved["divisions"][0]
    kept_group, dropped_group = labs["groups"][0], labs["groups"][1]

    response = client.put(
        f"{CLASSES}/{saved['id']}",
        json={
            "code": "CSE1-S1",
            "name": "First semester, section 1",
            "kind": "regular",
            "size": 55,
            "divisions": [
                {
                    "id": labs["id"],
                    "name": "Lab groups",
                    "groups": [
                        {"id": kept_group["id"], "name": "1A", "size": 28},
                        {"name": "1C"},
                    ],
                }
            ],
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["size"] == 55
    # The second division was left out, so it is gone with its groups.
    assert len(body["divisions"]) == 1
    groups = body["divisions"][0]["groups"]
    assert sorted(group["name"] for group in groups) == ["1A", "1C"]
    assert kept_group["id"] in [group["id"] for group in groups]
    assert dropped_group["id"] not in [group["id"] for group in groups]
    assert [group["size"] for group in groups if group["name"] == "1A"] == [28]


def test_a_duplicate_group_name_in_one_class_is_refused(
    client: TestClient, committee: User, sign_in
) -> None:
    sign_in()

    response = client.post(
        CLASSES,
        json={
            "code": "CSE1-S1",
            "name": "First semester, section 1",
            "kind": "regular",
            "divisions": [
                {"groups": [{"name": "1A"}]},
                {"groups": [{"name": "1a"}]},
            ],
        },
    )

    assert response.status_code == 422
    expected = "Group names must be different inside one class."
    assert response.json()["error"]["fields"]["divisions.1.groups.0.name"] == expected


def test_a_division_without_a_group_is_refused(
    client: TestClient, committee: User, sign_in
) -> None:
    sign_in()

    response = client.post(
        CLASSES,
        json={
            "code": "CSE1-S1",
            "name": "First semester, section 1",
            "kind": "regular",
            "divisions": [{"name": "Lab groups", "groups": []}],
        },
    )

    assert response.status_code == 422
    expected = "A division needs at least one group."
    assert response.json()["error"]["fields"]["divisions.0.groups"] == expected


def test_a_duplicate_class_code_is_refused(
    client: TestClient, committee: User, make_class, sign_in
) -> None:
    make_class(code="CSE1-S1")
    sign_in()

    response = client.post(
        CLASSES, json={"code": "cse1-s1", "name": "Another one", "kind": "regular"}
    )

    assert response.status_code == 409
    assert response.json()["error"]["fields"]["code"] == "This code is already used."


def test_an_unknown_kind_is_refused(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.post(
        CLASSES, json={"code": "CSE1-S1", "name": "First semester", "kind": "evening"}
    )

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["kind"] == "Choose a kind."


def test_the_number_of_students_must_be_from_1_to_500(
    client: TestClient, committee: User, sign_in
) -> None:
    sign_in()

    response = client.post(
        CLASSES,
        json={"code": "CSE1-S1", "name": "First semester", "kind": "regular", "size": 900},
    )

    assert response.status_code == 422
    expected = "Enter a whole number from 1 to 500."
    assert response.json()["error"]["fields"]["size"] == expected


def test_the_list_filters_by_kind_and_shows_the_groups(
    client: TestClient, committee: User, make_class, sign_in
) -> None:
    make_class(code="CSE1-S1", kind="regular", sort_order=1, groups=("1A", "1B"))
    make_class(code="EEE-SRV", name="Service class", kind="service", sort_order=2)
    sign_in()

    page = client.get(CLASSES, params={"kind": "regular"}).json()

    assert page["total"] == 1
    assert page["items"][0]["code"] == "CSE1-S1"
    assert [g["name"] for g in page["items"][0]["divisions"][0]["groups"]] == ["1A", "1B"]
    assert page["items"][0]["lesson_count"] == 0


def test_a_class_is_deleted_with_its_divisions_and_groups(
    client: TestClient, committee: User, make_class, sign_in
) -> None:
    klass = make_class(code="CSE1-S1", groups=("1A", "1B"))
    sign_in()

    response = client.delete(f"{CLASSES}/{klass.id}")

    assert response.status_code == 204
    assert client.get(f"{CLASSES}/{klass.id}").status_code == 404


def test_one_class_can_be_read_on_its_own(
    client: TestClient, committee: User, make_class, sign_in
) -> None:
    klass = make_class(code="CSE1-S1", groups=("1A",))
    sign_in()

    response = client.get(f"{CLASSES}/{klass.id}")

    assert response.status_code == 200
    assert response.json()["divisions"][0]["groups"][0]["name"] == "1A"
