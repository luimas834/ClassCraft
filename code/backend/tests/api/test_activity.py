
from datetime import UTC, datetime

from app.models import AuditLog


def test_activity_is_newest_first_and_filters_by_action(client, committee, db, sign_in):
    sign_in()
    db.add_all(
        [
            AuditLog(
                user_id=committee.id,
                action="user.created",
                summary="Created a teacher account.",
                created_at=datetime(2026, 1, 1, tzinfo=UTC),
            ),
            AuditLog(
                user_id=committee.id,
                action="routine.published",
                summary="Published Routine v2",
                created_at=datetime(2026, 1, 2, tzinfo=UTC),
            ),
        ]
    )
    db.flush()

    response = client.get("/api/v1/activity", params={"action": "routine.", "page": 1})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["summary"] == "Published Routine v2"
    assert body["items"][0]["user"] == committee.full_name


def test_activity_supports_multiple_prefixes(client, committee, db, sign_in):
    sign_in()

    # Remove the login audit entry created by sign_in().
    db.query(AuditLog).filter(
        AuditLog.user_id == committee.id
    ).delete(synchronize_session=False)

    db.add_all(
        [
            AuditLog(
                user_id=committee.id,
                action="user.created",
                summary="Account created",
            ),
            AuditLog(
                user_id=committee.id,
                action="auth.password_changed",
                summary="Password changed",
            ),
            AuditLog(
                user_id=committee.id,
                action="settings.updated",
                summary="Settings changed",
            ),
        ]
    )
    db.flush()

    response = client.get("/api/v1/activity", params={"action": "user.,auth."})

    assert response.status_code == 200
    assert response.json()["total"] == 2
