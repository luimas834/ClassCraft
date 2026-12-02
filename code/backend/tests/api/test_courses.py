"""Tests for the course endpoints."""

from fastapi.testclient import TestClient

from app.models import User

COURSES = "/api/v1/courses"


def test_the_public_may_not_read_the_courses(client: TestClient) -> None:
    response = client.get(COURSES)

    assert response.status_code == 401


def test_a_teacher_account_may_not_manage_courses(
    client: TestClient, make_teacher, make_account, sign_in
) -> None:
    teacher = make_teacher()
    make_account(email="teacher@example.edu", role="teacher", teacher_id=teacher.id)
    sign_in(email="teacher@example.edu")

    response = client.get(COURSES)

    assert response.status_code == 403


def test_a_course_is_created_with_an_automatic_colour(
    client: TestClient, committee: User, sign_in
) -> None:
    sign_in()

    response = client.post(
        COURSES, json={"code": "CSE 4105", "title": "Computer Networks", "kind": "theory"}
    )

    assert response.status_code == 201
    body = response.json()
    assert body["code"] == "CSE 4105"
    # Null means "work the colour out from the code", the Automatic choice.
    assert body["colour"] is None
    assert body["lesson_count"] == 0


def test_a_chosen_colour_is_kept(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.post(COURSES, json={"code": "CSE 4108", "kind": "lab", "colour": 4})

    assert response.status_code == 201
    assert response.json()["colour"] == 4
    assert response.json()["title"] is None


def test_a_colour_outside_the_palette_is_refused(
    client: TestClient, committee: User, sign_in
) -> None:
    sign_in()

    response = client.post(COURSES, json={"code": "CSE 4108", "kind": "lab", "colour": 12})

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["colour"] == "Choose a colour from 0 to 11."


def test_a_duplicate_course_code_is_refused(
    client: TestClient, committee: User, make_course, sign_in
) -> None:
    make_course(code="CSE 4105")
    sign_in()

    response = client.post(COURSES, json={"code": "cse 4105", "kind": "theory"})

    assert response.status_code == 409
    assert response.json()["error"]["fields"]["code"] == "This code is already used."


def test_a_course_without_a_code_is_refused(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.post(COURSES, json={"code": "   ", "kind": "theory"})

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["code"] == "Enter a course code."


def test_an_unknown_kind_is_refused(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.post(COURSES, json={"code": "CSE 4105", "kind": "seminar"})

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["kind"] == "Choose a kind."


def test_a_long_title_is_refused(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.post(COURSES, json={"code": "CSE 4105", "title": "x" * 121, "kind": "theory"})

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["title"] == "Use at most 120 characters."


def test_a_course_can_be_changed(client: TestClient, committee: User, make_course, sign_in) -> None:
    course = make_course(code="CSE 4105", title="Old title", kind="theory")
    sign_in()

    response = client.patch(f"{COURSES}/{course.id}", json={"title": "Computer Networks"})

    assert response.status_code == 200
    assert response.json()["title"] == "Computer Networks"
    assert response.json()["kind"] == "theory"


def test_a_course_can_be_deleted(client: TestClient, committee: User, make_course, sign_in) -> None:
    course = make_course(code="CSE 4105")
    sign_in()

    response = client.delete(f"{COURSES}/{course.id}")

    assert response.status_code == 204
    assert client.get(COURSES).json()["total"] == 0


def test_the_list_filters_by_kind(
    client: TestClient, committee: User, make_course, sign_in
) -> None:
    make_course(code="CSE 4105", kind="theory")
    make_course(code="CSE 4108", title="Networks Lab", kind="lab")
    sign_in()

    page = client.get(COURSES, params={"kind": "lab"}).json()

    assert page["total"] == 1
    assert page["items"][0]["code"] == "CSE 4108"


def test_the_list_can_be_searched_by_title(
    client: TestClient, committee: User, make_course, sign_in
) -> None:
    make_course(code="CSE 4105", title="Computer Networks")
    make_course(code="CSE 4103", title="Operating Systems")
    sign_in()

    page = client.get(COURSES, params={"search": "operating"}).json()

    assert page["total"] == 1
    assert page["items"][0]["code"] == "CSE 4103"


def test_an_unknown_course_is_not_found(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.patch(f"{COURSES}/9999", json={"title": "Nothing"})

    assert response.status_code == 404
