from io import BytesIO

from openpyxl import load_workbook

from app.services.export_excel import workbook_bytes


def export_view(two_cards: bool = False) -> dict:
    card = {
        "card_id": 1,
        "course": {"code": "CSE 4105", "colour": 0},
        "length": 2,
        "weeks": "all",
        "teacher_ids": [4],
        "audiences": [{"class_id": 3, "group_id": None}],
        "placement": {"day_id": 1, "period_id": 10, "room_id": 5},
    }
    cards = [card]
    if two_cards:
        cards.append(
            {
                **card,
                "card_id": 2,
                "course": {"code": "CSE 4107", "colour": 1},
                "length": 1,
            }
        )
    return {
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
        "cards": cards,
    }


def test_two_period_card_is_a_merged_range():
    content = workbook_bytes(export_view(), "class", "all", "both")
    workbook = load_workbook(BytesIO(content))

    assert "B4:C4" in {str(item) for item in workbook["CSE1"].merged_cells.ranges}


def test_cards_sharing_a_cell_are_written_on_separate_lines():
    content = workbook_bytes(export_view(two_cards=True), "class", "all", "both")
    workbook = load_workbook(BytesIO(content))

    value = workbook["CSE1"]["B4"].value
    assert "CSE 4105" in value
    assert "CSE 4107" in value
    assert "\n" in value
