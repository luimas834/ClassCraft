"""Tests for signing in, signing out and changing a password."""

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import SETTINGS_ID, AppSettings, User
from app.security import COOKIE_NAME
from app.services.seed import ensure_first_committee_account, ensure_settings_row
from tests.conftest import PASSWORD

LOGIN = "/api/v1/auth/login"
ME = "/api/v1/auth/me"
LOGOUT = "/api/v1/auth/logout"
CHANGE = "/api/v1/auth/change-password"


def test_signing_in_sets_the_session_cookie(client: TestClient, committee: User) -> None:
    response = client.post(LOGIN, json={"email": committee.email, "password": PASSWORD})

    assert response.status_code == 200
    assert response.json()["email"] == committee.email
    assert COOKIE_NAME in response.cookies


def test_the_email_is_compared_without_case(client: TestClient, committee: User) -> None:
    response = client.post(LOGIN, json={"email": "COMMITTEE@EXAMPLE.EDU", "password": PASSWORD})

    assert response.status_code == 200


def test_a_wrong_password_is_refused(client: TestClient, committee: User) -> None:
    response = client.post(LOGIN, json={"email": committee.email, "password": "wrong-password"})

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"
    assert response.json()["error"]["message"] == "Email or password is wrong."


def test_an_unknown_address_gets_the_same_answer(client: TestClient) -> None:
    response = client.post(LOGIN, json={"email": "nobody@example.edu", "password": PASSWORD})

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"


def test_a_deactivated_account_may_not_sign_in(client: TestClient, make_account) -> None:
    account = make_account(email="gone@example.edu", is_active=False)

    response = client.post(LOGIN, json={"email": account.email, "password": PASSWORD})

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "account_disabled"


def test_me_without_a_cookie_is_refused(client: TestClient) -> None:
    response = client.get(ME)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "not_authenticated"


def test_me_with_a_damaged_token_is_refused(client: TestClient, committee: User) -> None:
    client.cookies.set(COOKIE_NAME, "this-is-not-a-token")

    response = client.get(ME)

    assert response.status_code == 401


def test_me_answers_who_is_signed_in(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.get(ME)

    assert response.status_code == 200
    assert response.json() == {
        "id": committee.id,
        "email": committee.email,
        "full_name": committee.full_name,
        "role": "committee",
        "teacher_id": None,
        "must_change_password": False,
    }


def test_signing_in_records_the_time(
    client: TestClient, committee: User, sign_in, db: Session
) -> None:
    assert committee.last_login_at is None

    sign_in()

    db.refresh(committee)
    assert committee.last_login_at is not None


def test_signing_out_clears_the_cookie(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.post(LOGOUT)

    assert response.status_code == 204
    assert client.get(ME).status_code == 401


def test_a_wrong_current_password_is_named_on_its_field(
    client: TestClient, committee: User, sign_in
) -> None:
    sign_in()

    response = client.post(
        CHANGE, json={"current_password": "not-the-one", "new_password": "a-new-password"}
    )

    assert response.status_code == 422
    assert response.json()["error"]["fields"] == {
        "current_password": "The current password is wrong."
    }


def test_a_short_new_password_is_refused(client: TestClient, committee: User, sign_in) -> None:
    sign_in()

    response = client.post(CHANGE, json={"current_password": PASSWORD, "new_password": "short"})

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["new_password"] == "Use at least 10 characters."


def test_the_new_password_must_differ_from_the_current_one(
    client: TestClient, committee: User, sign_in
) -> None:
    sign_in()

    response = client.post(CHANGE, json={"current_password": PASSWORD, "new_password": PASSWORD})

    assert response.status_code == 422
    assert response.json()["error"]["fields"]["new_password"] == (
        "Choose a password you have not used here before."
    )


def test_changing_the_password_clears_the_forced_change(
    client: TestClient, make_account, sign_in, db: Session
) -> None:
    account = make_account(email="fresh@example.edu", must_change_password=True)
    sign_in(email=account.email)
    old_hash = account.password_hash

    response = client.post(
        CHANGE, json={"current_password": PASSWORD, "new_password": "chosen-by-the-user"}
    )

    assert response.status_code == 204
    db.refresh(account)
    assert account.must_change_password is False
    assert account.password_hash != old_hash


def test_a_temporary_password_may_not_be_used_outside_auth(
    client: TestClient, make_account, sign_in
) -> None:
    make_account(email="fresh@example.edu", must_change_password=True)
    sign_in(email="fresh@example.edu")

    response = client.get("/api/v1/users")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "password_change_required"


def test_the_stored_hash_is_argon2_and_not_the_password(committee: User) -> None:
    assert committee.password_hash.startswith("$argon2")
    assert PASSWORD not in committee.password_hash


def test_the_first_start_setup_runs_twice_without_making_two_accounts(db: Session) -> None:
    ensure_settings_row(db)
    first = ensure_first_committee_account(db)
    db.flush()

    second = ensure_first_committee_account(db)
    db.flush()

    assert first is not None
    assert second is None
    accounts = db.scalars(select(User).where(User.role == "committee")).all()
    assert len(accounts) == 1
    assert db.get(AppSettings, SETTINGS_ID) is not None


def test_the_first_start_setup_forces_a_password_change(db: Session) -> None:
    account = ensure_first_committee_account(db)

    assert account is not None
    assert account.must_change_password is True
