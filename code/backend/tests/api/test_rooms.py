"""Tests for the room and room-group endpoints."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Room, RoomGroup, User

ROOMS = "/api/v1/rooms"
GROUPS = "/api/v1/room-groups"


def test_the_public_may_not_read_the_rooms(client: TestClient) -> None:
    response = client.get(ROOMS)

    assert response.status_code == 401


def test_a_teacher_account_may_not_manage_rooms(
    client: TestClient, make_teacher, make_account, sign_in
) -> None:
    teacher = make_teacher()
    make_account(email="teacher@example.edu", role="teacher", teacher_id=teacher.id)
    sign_in(email="teacher@example.edu")

    response = client.get(ROOMS)

    assert response.status_code == 403


def test_a_room_group_can_be_added(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.post(GROUPS, json={"name": "Labs", "kind": "lab"})

    assert response.status_code == 201
    assert response.json()["name"] == "Labs"
    assert response.json()["room_count"] == 0


def test_a_duplicate_group_name_is_refused(
    client: TestClient, committee: User, make_room_group, sign_in
) -> None:
    make_room_group(name="Labs", kind="lab")
    sign_in()

    response = client.post(GROUPS, json={"name": "labs", "kind": "lab"})

    assert response.status_code == 409
    assert response.json()["error"]["fields"]["name"] == "This group already exists."


def test_a_group_without_a_name_is_refused(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.post(GROUPS, json={"name": "  ", "kind": "lab"})

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["name"] == "Enter a group name."


def test_an_unknown_type_is_refused(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.post(GROUPS, json={"name": "Labs", "kind": "workshop"})

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["kind"] == "Choose a type."


def test_the_group_list_counts_its_rooms(
    client: TestClient, committee: User, make_room_group, make_room, sign_in
) -> None:
    group = make_room_group(name="Labs", kind="lab")
    make_room(name="L-1", kind="lab", room_group_id=group.id)
    make_room(name="L-2", kind="lab", room_group_id=group.id)
    sign_in()

    response = client.get(GROUPS)

    assert response.status_code == 200
    assert response.json()[0]["room_count"] == 2


def test_a_group_with_rooms_may_not_be_deleted(
    client: TestClient, committee: User, make_room_group, make_room, sign_in
) -> None:
    group = make_room_group(name="Labs", kind="lab")
    make_room(name="L-1", kind="lab", room_group_id=group.id)
    sign_in()

    response = client.delete(f"{GROUPS}/{group.id}")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "in_use"
    assert response.json()["error"]["message"] == "Labs still has 1 rooms and 0 lessons."


def test_an_empty_group_can_be_deleted(
    client: TestClient, committee: User, make_room_group, sign_in, db: Session
) -> None:
    group = make_room_group(name="Labs", kind="lab")
    sign_in()

    response = client.delete(f"{GROUPS}/{group.id}")

    assert response.status_code == 204
    assert db.get(RoomGroup, group.id) is None


def test_a_group_type_may_not_change_while_it_holds_rooms(
    client: TestClient, committee: User, make_room_group, make_room, sign_in
) -> None:
    group = make_room_group(name="Labs", kind="lab")
    make_room(name="L-1", kind="lab", room_group_id=group.id)
    sign_in()

    response = client.patch(f"{GROUPS}/{group.id}", json={"name": "Labs", "kind": "classroom"})

    assert response.status_code == 422
    assert "kind" in response.json()["error"]["fields"]


def test_a_room_can_be_added(
    client: TestClient, committee: User, make_room_group, sign_in
) -> None:
    group = make_room_group(name="Labs", kind="lab")
    sign_in()

    response = client.post(
        ROOMS, json={"name": "L-1", "kind": "lab", "room_group_id": group.id, "capacity": 40}
    )

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "L-1"
    assert body["room_group_id"] == group.id
    assert body["lesson_count"] == 0


def test_a_fixed_room_needs_no_group(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.post(ROOMS, json={"name": "Auditorium", "kind": "other"})

    assert response.status_code == 201
    assert response.json()["room_group_id"] is None


def test_a_duplicate_room_name_is_refused(
    client: TestClient, committee: User, make_room, sign_in
) -> None:
    make_room(name="L-1", kind="lab")
    sign_in()

    response = client.post(ROOMS, json={"name": "l-1", "kind": "lab"})

    assert response.status_code == 409
    assert response.json()["error"]["fields"]["name"] == "This room already exists."


def test_a_room_without_a_name_is_refused(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.post(ROOMS, json={"name": " ", "kind": "lab"})

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["name"] == "Enter a room name."


def test_a_room_may_not_join_a_group_of_another_type(
    client: TestClient, committee: User, make_room_group, sign_in
) -> None:
    group = make_room_group(name="Labs", kind="lab")
    sign_in()

    response = client.post(
        ROOMS, json={"name": "R-1", "kind": "classroom", "room_group_id": group.id}
    )

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["room_group_id"] == "This group is for lab rooms."


def test_a_capacity_outside_the_range_is_refused(
    client: TestClient, committee: User, sign_in
) -> None:
    sign_in()

    response = client.post(ROOMS, json={"name": "L-1", "kind": "lab", "capacity": 0})

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["capacity"] == (
        "Enter a whole number from 1 to 1000."
    )


def test_the_room_list_can_be_filtered_by_type(
    client: TestClient, committee: User, make_room, sign_in
) -> None:
    make_room(name="L-1", kind="lab")
    make_room(name="R-1", kind="classroom")
    sign_in()

    response = client.get(ROOMS, params={"kind": "lab"})

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["name"] == "L-1"


def test_the_room_list_can_be_filtered_by_group(
    client: TestClient, committee: User, make_room_group, make_room, sign_in
) -> None:
    group = make_room_group(name="Labs", kind="lab")
    make_room(name="L-1", kind="lab", room_group_id=group.id)
    make_room(name="L-2", kind="lab")
    sign_in()

    response = client.get(ROOMS, params={"room_group_id": group.id})

    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_the_room_list_can_be_searched_and_paged(
    client: TestClient, committee: User, make_room, sign_in
) -> None:
    make_room(name="L-1", kind="lab")
    make_room(name="L-2", kind="lab")
    make_room(name="R-1", kind="classroom")
    sign_in()

    response = client.get(ROOMS, params={"search": "l-", "page_size": 1})

    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert len(response.json()["items"]) == 1


def test_a_room_can_be_changed(
    client: TestClient, committee: User, make_room, sign_in, db: Session
) -> None:
    room = make_room(name="L-1", kind="lab")
    sign_in()

    response = client.patch(f"{ROOMS}/{room.id}", json={"capacity": 55})

    assert response.status_code == 200
    assert response.json()["capacity"] == 55


def test_changing_a_room_type_away_from_its_group_is_refused(
    client: TestClient, committee: User, make_room_group, make_room, sign_in
) -> None:
    group = make_room_group(name="Labs", kind="lab")
    room = make_room(name="L-1", kind="lab", room_group_id=group.id)
    sign_in()

    response = client.patch(f"{ROOMS}/{room.id}", json={"kind": "classroom"})

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["room_group_id"] == "This group is for lab rooms."


def test_a_room_can_be_deleted(
    client: TestClient, committee: User, make_room, sign_in, db: Session
) -> None:
    room = make_room(name="L-1", kind="lab")
    sign_in()

    response = client.delete(f"{ROOMS}/{room.id}")

    assert response.status_code == 204
    assert db.get(Room, room.id) is None


def test_an_unknown_room_is_not_found(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.patch(f"{ROOMS}/9999", json={"capacity": 10})

    assert response.status_code == 404
    assert response.json()["error"]["message"] == "This room was not found."


def test_an_unknown_group_is_not_found(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.delete(f"{GROUPS}/9999")

    assert response.status_code == 404
    assert response.json()["error"]["message"] == "This room group was not found."
