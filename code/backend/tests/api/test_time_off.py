"""Time-off grids replace all cells atomically."""

from fastapi.testclient import TestClient

TIME_OFF = "/api/v1/time-off"


def test_time_off_put_replaces_cells_and_get_returns_them(
    client: TestClient,
    committee,
    make_teacher,
    make_day,
    make_period,
    sign_in,
):
    teacher = make_teacher()
    day = make_day()
    first = make_period()
    second = make_period(number=2, starts_block=False)
    sign_in()
    payload = {
        "cells": [
            {
                "day_id": day.id,
                "period_id": first.id,
                "status": "unavailable",
            },
            {
                "day_id": day.id,
                "period_id": second.id,
                "status": "preferred",
            },
        ]
    }

    response = client.put(
        f"{TIME_OFF}?owner=teacher&id={teacher.id}", json=payload
    )

    assert response.status_code == 200, response.text
    saved = client.get(
        f"{TIME_OFF}?owner=teacher&id={teacher.id}"
    ).json()
    assert len(saved["cells"]) == 2
    assert {cell["status"] for cell in saved["cells"]} == {
        "unavailable",
        "preferred",
    }


def test_preferred_is_rejected_for_rooms(
    client: TestClient, committee, make_room, make_day, make_period, sign_in
):
    room = make_room()
    day = make_day()
    period = make_period()
    sign_in()

    response = client.put(
        f"{TIME_OFF}?owner=room&id={room.id}",
        json={
            "cells": [
                {
                    "day_id": day.id,
                    "period_id": period.id,
                    "status": "preferred",
                }
            ]
        },
    )

    assert response.status_code == 422


def test_duplicate_cells_are_rejected_without_replacing_existing_grid(
    client: TestClient,
    committee,
    make_teacher,
    make_day,
    make_period,
    sign_in,
):
    teacher = make_teacher()
    day = make_day()
    period = make_period()
    sign_in()
    valid = {
        "cells": [
            {
                "day_id": day.id,
                "period_id": period.id,
                "status": "unavailable",
            }
        ]
    }
    saved = client.put(
        f"{TIME_OFF}?owner=teacher&id={teacher.id}", json=valid
    )
    assert saved.status_code == 200

    response = client.put(
        f"{TIME_OFF}?owner=teacher&id={teacher.id}",
        json={"cells": valid["cells"] * 2},
    )

    assert response.status_code == 422
    after = client.get(f"{TIME_OFF}?owner=teacher&id={teacher.id}").json()
    assert len(after["cells"]) == 1


def test_teacher_role_cannot_manage_another_teachers_time_off(
    client, make_teacher, make_account, sign_in
):
    target = make_teacher(code="AA")
    own = make_teacher(code="BB")
    make_account(
        email="teacher@example.edu", role="teacher", teacher_id=own.id
    )
    sign_in(email="teacher@example.edu")

    response = client.get(f"{TIME_OFF}?owner=teacher&id={target.id}")

    assert response.status_code == 403
