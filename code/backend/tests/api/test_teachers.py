"""Tests for the teacher endpoints."""

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditLog, Teacher, User

TEACHERS = "/api/v1/teachers"


def test_the_public_may_not_read_the_teachers(client: TestClient) -> None:
    response = client.get(TEACHERS)

    assert response.status_code == 401


def test_a_teacher_account_may_not_manage_teachers(
    client: TestClient, make_teacher, make_account, sign_in
) -> None:
    teacher = make_teacher()
    make_account(email="teacher@example.edu", role="teacher", teacher_id=teacher.id)
    sign_in(email="teacher@example.edu")

    response = client.get(TEACHERS)

    assert response.status_code == 403


def test_a_teacher_can_be_added(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.post(
        TEACHERS, json={"code": "msr", "name": "Mohammad Rahman", "tag": "PT"}
    )

    assert response.status_code == 201
    body = response.json()
    # Codes are stored upper case, whatever the form sent.
    assert body["code"] == "MSR"
    assert body["tag"] == "PT"
    assert body["lesson_count"] == 0
    assert body["has_account"] is False


def test_a_duplicate_code_is_refused(
    client: TestClient, committee: User, make_teacher, sign_in
) -> None:
    make_teacher(code="AA")
    sign_in()

    response = client.post(TEACHERS, json={"code": "aa", "name": "Another Person"})

    assert response.status_code == 409
    assert response.json()["error"]["fields"]["code"] == "This code is already used."


def test_a_missing_code_is_refused(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.post(TEACHERS, json={"code": "   ", "name": "No Code"})

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["code"] == "Enter a code."


def test_a_code_that_is_too_long_is_refused(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.post(TEACHERS, json={"code": "ABCDEFGHI", "name": "Long Code"})

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["code"] == "Use 1 to 8 letters or digits."


def test_a_code_with_a_space_is_refused(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.post(TEACHERS, json={"code": "A B", "name": "Spaced Code"})

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["code"] == "Use 1 to 8 letters or digits."


def test_a_missing_name_is_refused(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.post(TEACHERS, json={"code": "AA", "name": "A"})

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["name"] == "Enter the teacher's name."


def test_a_long_tag_is_refused(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.post(
        TEACHERS, json={"code": "AA", "name": "Able Teacher", "tag": "far-too-long-tag"}
    )

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["tag"] == "Use at most 10 characters."


def test_an_address_that_is_not_an_email_is_refused(
    client: TestClient, committee: User, sign_in
) -> None:
    sign_in()

    response = client.post(
        TEACHERS, json={"code": "AA", "name": "Able Teacher", "email": "not-an-address"}
    )

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["email"] == (
        "This does not look like an email address."
    )


def test_the_list_can_be_searched(
    client: TestClient, committee: User, make_teacher, sign_in
) -> None:
    make_teacher(code="AA", name="Able Teacher")
    make_teacher(code="BB", name="Baker Teacher")
    sign_in()

    response = client.get(TEACHERS, params={"search": "aa"})

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["code"] == "AA"


def test_the_list_can_be_filtered_by_type(
    client: TestClient, committee: User, make_teacher, sign_in
) -> None:
    make_teacher(code="AA", is_external=False)
    make_teacher(code="BB", is_external=True)
    sign_in()

    response = client.get(TEACHERS, params={"is_external": True})

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["code"] == "BB"


def test_the_list_can_be_filtered_by_whether_there_is_an_account(
    client: TestClient, committee: User, make_teacher, make_account, sign_in
) -> None:
    with_account = make_teacher(code="AA", email="able@example.edu")
    make_teacher(code="BB")
    make_account(email="able@example.edu", role="teacher", teacher_id=with_account.id)
    sign_in()

    response = client.get(TEACHERS, params={"has_account": True})

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["code"] == "AA"
    assert response.json()["items"][0]["has_account"] is True


def test_the_list_can_be_sorted_backwards(
    client: TestClient, committee: User, make_teacher, sign_in
) -> None:
    make_teacher(code="AA")
    make_teacher(code="BB")
    sign_in()

    response = client.get(TEACHERS, params={"sort": "-code"})

    assert response.status_code == 200
    assert [row["code"] for row in response.json()["items"]] == ["BB", "AA"]


def test_the_list_can_be_cut_into_pages(
    client: TestClient, committee: User, make_teacher, sign_in
) -> None:
    make_teacher(code="AA")
    make_teacher(code="BB")
    make_teacher(code="CC")
    sign_in()

    response = client.get(TEACHERS, params={"page_size": 2})

    assert response.status_code == 200
    assert response.json()["total"] == 3
    assert len(response.json()["items"]) == 2


def test_one_teacher_can_be_read(
    client: TestClient, committee: User, make_teacher, sign_in
) -> None:
    teacher = make_teacher(code="AA")
    sign_in()

    response = client.get(f"{TEACHERS}/{teacher.id}")

    assert response.status_code == 200
    assert response.json()["code"] == "AA"


def test_an_unknown_teacher_is_not_found(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.get(f"{TEACHERS}/9999")

    assert response.status_code == 404


def test_a_teacher_can_be_changed(
    client: TestClient, committee: User, make_teacher, sign_in, db: Session
) -> None:
    teacher = make_teacher(code="AA", name="Old Name")
    sign_in()

    response = client.patch(f"{TEACHERS}/{teacher.id}", json={"name": "New Name"})

    assert response.status_code == 200
    assert response.json()["name"] == "New Name"


def test_a_teacher_can_be_deactivated(
    client: TestClient, committee: User, make_teacher, sign_in, db: Session
) -> None:
    teacher = make_teacher(code="AA")
    sign_in()

    response = client.patch(f"{TEACHERS}/{teacher.id}", json={"is_active": False})

    assert response.status_code == 200
    db.refresh(teacher)
    assert teacher.is_active is False


def test_changing_to_a_used_code_is_refused(
    client: TestClient, committee: User, make_teacher, sign_in
) -> None:
    make_teacher(code="AA")
    second = make_teacher(code="BB")
    sign_in()

    response = client.patch(f"{TEACHERS}/{second.id}", json={"code": "AA"})

    assert response.status_code == 409
    assert response.json()["error"]["fields"]["code"] == "This code is already used."


def test_a_teacher_can_be_deleted(
    client: TestClient, committee: User, make_teacher, sign_in, db: Session
) -> None:
    teacher = make_teacher(code="AA")
    sign_in()

    response = client.delete(f"{TEACHERS}/{teacher.id}")

    assert response.status_code == 204
    assert db.get(Teacher, teacher.id) is None


def test_a_teacher_with_an_account_may_not_be_deleted(
    client: TestClient, committee: User, make_teacher, make_account, sign_in
) -> None:
    teacher = make_teacher(code="AA", email="able@example.edu")
    make_account(email="able@example.edu", role="teacher", teacher_id=teacher.id)
    sign_in()

    response = client.delete(f"{TEACHERS}/{teacher.id}")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "in_use"


def test_adding_a_teacher_writes_an_activity_row(
    client: TestClient, committee: User, sign_in, db: Session
) -> None:
    sign_in()
    client.post(TEACHERS, json={"code": "AA", "name": "Able Teacher"})

    rows = db.scalars(select(AuditLog).where(AuditLog.action == "teacher.created")).all()
    assert len(rows) == 1
    assert rows[0].summary == "Added the teacher AA."
    assert rows[0].user_id == committee.id
