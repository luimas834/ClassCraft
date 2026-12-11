from app.services.export_pdf import pdf_bytes


def test_pdf_export_returns_a_pdf_document():
    view = {
        "version": {"id": 2},
        "labels": {"department": "CSE", "semester": "Winter 2026"},
        "days": [{"id": 1, "name": "Monday", "short_name": "Mon"}],
        "periods": [
            {"id": 10, "number": 1, "start": "08:00", "end": "09:15"},
            {"id": 11, "number": 2, "start": "09:15", "end": "10:30"},
        ],
        "classes": [{"id": 3, "code": "CSE1", "name": "Class 1", "divisions": []}],
        "teachers": [{"id": 4, "code": "KH", "name": "Kind Helper"}],
        "rooms": [{"id": 5, "name": "R-101"}],
        "cards": [
            {
                "card_id": 1,
                "course": {"code": "CSE 4105", "colour": 0},
                "length": 2,
                "weeks": "all",
                "teacher_ids": [4],
                "audiences": [{"class_id": 3, "group_id": None}],
                "placement": {"day_id": 1, "period_id": 10, "room_id": 5},
            }
        ],
    }

    content = pdf_bytes(view, "class", "all", "both")

    assert content.startswith(b"%PDF")
