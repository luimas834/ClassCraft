"""Tests for account management by the committee."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import User
from app.security import TEMPORARY_PASSWORD_LENGTH, password_matches
from tests.conftest import PASSWORD

USERS = "/api/v1/users"


def test_the_public_may_not_list_accounts(client: TestClient) -> None:
    response = client.get(USERS)

    assert response.status_code == 401


def test_a_teacher_may_not_list_accounts(
    client: TestClient, make_account, make_teacher, sign_in
) -> None:
    teacher = make_teacher()
    make_account(email="teacher@example.edu", role="teacher", teacher_id=teacher.id)
    sign_in(email="teacher@example.edu")

    response = client.get(USERS)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"


def test_the_list_answers_one_page(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.get(USERS)

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["page"] == 1
    assert body["page_size"] == 25
    assert body["items"][0]["email"] == committee.email


def test_the_list_can_be_searched(
    client: TestClient, committee: User, make_account, sign_in
) -> None:
    make_account(email="dean@example.edu", full_name="Department Dean")
    sign_in()

    response = client.get(USERS, params={"search": "dean"})

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["email"] == "dean@example.edu"


def test_the_list_can_be_cut_into_small_pages(
    client: TestClient, committee: User, make_account, sign_in
) -> None:
    make_account(email="second@example.edu", full_name="Second Person")
    sign_in()

    response = client.get(USERS, params={"page": 2, "page_size": 1})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert len(body["items"]) == 1


def test_the_list_can_be_filtered_by_role(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.get(USERS, params={"role": "teacher"})

    assert response.status_code == 200
    assert response.json()["total"] == 0


def test_an_unknown_sort_column_is_refused(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.get(USERS, params={"sort": "password_hash"})

    assert response.status_code == 422
    assert "sort" in response.json()["error"]["fields"]


def test_creating_an_account_returns_a_password_once(
    client: TestClient, committee: User, sign_in, db: Session
) -> None:
    sign_in()

    response = client.post(
        USERS,
        json={"email": "New@Example.edu", "full_name": "New Member", "role": "committee"},
    )

    assert response.status_code == 201
    body = response.json()
    assert len(body["temporary_password"]) == TEMPORARY_PASSWORD_LENGTH
    # The address is stored in lower case, whatever the form sent.
    assert body["user"]["email"] == "new@example.edu"
    assert body["user"]["must_change_password"] is True

    created = db.get(User, body["user"]["id"])
    assert created is not None
    assert password_matches(created.password_hash, body["temporary_password"])


def test_a_temporary_password_avoids_look_alike_characters(
    client: TestClient, committee: User, sign_in
) -> None:
    sign_in()

    response = client.post(
        USERS, json={"email": "look@example.edu", "full_name": "Look Alike", "role": "committee"}
    )

    password = response.json()["temporary_password"]
    assert not set(password) & set("0O1lI")


def test_a_duplicate_address_is_refused(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.post(
        USERS,
        json={"email": committee.email, "full_name": "Second Try", "role": "committee"},
    )

    assert response.status_code == 409
    assert response.json()["error"]["fields"]["email"] == "This email address is already used."


def test_a_teacher_account_names_its_teacher(
    client: TestClient, committee: User, make_teacher, sign_in
) -> None:
    teacher = make_teacher()
    sign_in()

    response = client.post(
        USERS,
        json={
            "email": "t@example.edu",
            "full_name": "A Teacher",
            "role": "teacher",
            "teacher_id": teacher.id,
        },
    )

    assert response.status_code == 201
    assert response.json()["user"]["teacher"]["code"] == "AA"


def test_a_teacher_account_without_a_teacher_is_refused(
    client: TestClient, committee: User, sign_in
) -> None:
    sign_in()

    response = client.post(
        USERS, json={"email": "t@example.edu", "full_name": "A Teacher", "role": "teacher"}
    )

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["teacher_id"] == (
        "Choose the teacher this account is for."
    )


def test_one_teacher_may_not_have_two_accounts(
    client: TestClient, committee: User, make_teacher, make_account, sign_in
) -> None:
    teacher = make_teacher()
    make_account(email="first@example.edu", role="teacher", teacher_id=teacher.id)
    sign_in()

    response = client.post(
        USERS,
        json={
            "email": "second@example.edu",
            "full_name": "A Teacher",
            "role": "teacher",
            "teacher_id": teacher.id,
        },
    )

    assert response.status_code == 409
    assert response.json()["error"]["message"] == "AA already has an account."


def test_bulk_creates_accounts_for_teachers_with_an_email(
    client: TestClient, committee: User, make_teacher, sign_in
) -> None:
    make_teacher(code="AA", name="Able Teacher", email="able@example.edu")
    make_teacher(code="BB", name="Baker Teacher", email="baker@example.edu")
    sign_in()

    response = client.post(f"{USERS}/bulk-teachers", json={"all_with_email": True})

    assert response.status_code == 200
    body = response.json()
    assert len(body["created"]) == 2
    assert body["skipped"] == []
    assert {row["email"] for row in body["created"]} == {"able@example.edu", "baker@example.edu"}


def test_bulk_skips_teachers_without_an_email_or_with_an_account(
    client: TestClient, committee: User, make_teacher, make_account, sign_in
) -> None:
    with_email = make_teacher(code="AA", email="able@example.edu")
    make_teacher(code="BB", email=None)
    already = make_teacher(code="CC", email="cc@example.edu")
    make_account(email="cc@example.edu", role="teacher", teacher_id=already.id)
    sign_in()

    response = client.post(
        f"{USERS}/bulk-teachers",
        json={"teacher_ids": [with_email.id, already.id]},
    )

    assert response.status_code == 200
    body = response.json()
    assert [row["email"] for row in body["created"]] == ["able@example.edu"]
    assert len(body["skipped"]) == 1
    assert body["skipped"][0]["teacher"]["code"] == "CC"
    assert body["skipped"][0]["reason"] == "This teacher already has an account."


def test_bulk_without_a_choice_is_refused(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.post(f"{USERS}/bulk-teachers", json={})

    assert response.status_code == 422
    assert "teacher_ids" in response.json()["error"]["fields"]


def test_a_short_name_is_refused(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.post(
        USERS, json={"email": "x@example.edu", "full_name": "X", "role": "committee"}
    )

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["full_name"] == "Use 2 to 100 characters."


def test_a_name_that_is_not_an_email_is_refused(
    client: TestClient, committee: User, sign_in
) -> None:
    sign_in()

    response = client.post(
        USERS, json={"email": "not-an-address", "full_name": "No Address", "role": "committee"}
    )

    assert response.status_code == 422
    assert "email" in response.json()["error"]["fields"]


def test_an_account_can_be_renamed(
    client: TestClient, committee: User, make_account, sign_in, db: Session
) -> None:
    other = make_account(email="other@example.edu", full_name="Old Name")
    sign_in()

    response = client.patch(f"{USERS}/{other.id}", json={"full_name": "New Name"})

    assert response.status_code == 200
    assert response.json()["full_name"] == "New Name"


def test_editing_an_unknown_account_is_not_found(
    client: TestClient, committee: User, sign_in
) -> None:
    sign_in()

    response = client.patch(f"{USERS}/9999", json={"full_name": "Nobody Here"})

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_you_may_not_deactivate_yourself(
    client: TestClient, committee: User, make_account, sign_in
) -> None:
    # A second committee account exists, so switching this one off would not
    # empty the committee: the refusal is about it being your own account.
    make_account(email="other@example.edu")
    sign_in()

    response = client.patch(f"{USERS}/{committee.id}", json={"is_active": False})

    assert response.status_code == 409
    assert response.json()["error"]["message"] == "You cannot deactivate your own account."


def test_the_last_committee_account_may_not_be_deactivated(
    client: TestClient, committee: User, sign_in
) -> None:
    # The only active committee account tries to switch itself off, which
    # would leave nobody who can manage the system.
    sign_in()

    response = client.patch(f"{USERS}/{committee.id}", json={"is_active": False})

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "last_committee"
    assert response.json()["error"]["message"] == (
        "At least one active committee account is required."
    )


def test_another_committee_account_may_be_deactivated(
    client: TestClient, committee: User, make_account, sign_in, db: Session
) -> None:
    other = make_account(email="other@example.edu")
    sign_in()

    response = client.patch(f"{USERS}/{other.id}", json={"is_active": False})

    assert response.status_code == 200
    db.refresh(other)
    assert other.is_active is False


def test_a_deactivated_account_can_be_switched_back_on(
    client: TestClient, committee: User, make_account, sign_in, db: Session
) -> None:
    other = make_account(email="other@example.edu", is_active=False)
    sign_in()

    response = client.patch(f"{USERS}/{other.id}", json={"is_active": True})

    assert response.status_code == 200
    db.refresh(other)
    assert other.is_active is True


def test_resetting_a_password_forces_a_change(
    client: TestClient, committee: User, make_account, sign_in, db: Session
) -> None:
    other = make_account(email="other@example.edu")
    old_hash = other.password_hash
    sign_in()

    response = client.post(f"{USERS}/{other.id}/reset-password")

    assert response.status_code == 200
    new_password = response.json()["temporary_password"]
    db.refresh(other)
    assert other.password_hash != old_hash
    assert other.must_change_password is True
    assert password_matches(other.password_hash, new_password)
    assert not password_matches(other.password_hash, PASSWORD)
