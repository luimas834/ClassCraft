from app.services.compare import diff


def sample_view(version_id: int) -> dict:
    return {
        "version": {"id": version_id},
        "days": [{"id": 1, "short_name": "Mon"}],
        "periods": [
            {"id": 10, "number": 1},
            {"id": 11, "number": 2},
        ],
        "rooms": [{"id": 20, "name": "R-101"}, {"id": 21, "name": "R-102"}],
        "classes": [{"id": 30, "code": "CSE1"}],
        "teachers": [{"id": 40, "code": "KH"}],
        "cards": [
            {
                "card_id": 1,
                "course": {"code": "CSE 4105"},
                "audiences": [{"class_id": 30}],
                "teacher_ids": [40],
                "placement": {"day_id": 1, "period_id": 10, "room_id": 20},
            }
        ],
    }


def test_identical_views_have_no_moved_cards():
    view = sample_view(1)

    result = diff(view, {**view, "version": {"id": 2}})

    assert result["moved_count"] == 0
    assert result["same_count"] == 1
    assert result["moved"] == []


def test_reports_time_room_and_unplaced_changes():
    before = sample_view(1)
    before["cards"].extend(
        [
            {
                **before["cards"][0],
                "card_id": 2,
                "placement": {"day_id": 1, "period_id": 10, "room_id": 20},
            },
            {
                **before["cards"][0],
                "card_id": 3,
                "placement": {"day_id": 1, "period_id": 10, "room_id": 20},
            },
        ]
    )
    after = sample_view(2)
    after["cards"] = [
        {
            **after["cards"][0],
            "placement": {"day_id": 1, "period_id": 11, "room_id": 20},
        },
        {
            **after["cards"][0],
            "card_id": 2,
            "placement": {"day_id": 1, "period_id": 10, "room_id": 21},
        },
        {**after["cards"][0], "card_id": 3, "placement": None},
    ]

    result = diff(before, after)

    assert result["moved_count"] == 3
    assert {row["change"] for row in result["moved"]} == {"time", "room"}
    assert result["moved"][-1]["after"] is None
