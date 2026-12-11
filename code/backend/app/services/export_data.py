"""Shared table model for PDF and Excel routine exports."""

from typing import Any

COURSE_PALETTE = (
    ("DBEAFE", "3B82F6"),
    ("DCFCE7", "22C55E"),
    ("FEF3C7", "F59E0B"),
    ("FFE4E6", "F43F5E"),
    ("EDE9FE", "8B5CF6"),
    ("CFFAFE", "06B6D4"),
    ("FFEDD5", "F97316"),
    ("ECFCCB", "84CC16"),
    ("FCE7F3", "EC4899"),
    ("CCFBF1", "14B8A6"),
    ("E0E7FF", "6366F1"),
    ("E7E5E4", "78716C"),
)


def build_export(view: dict[str, Any], view_kind: str, ids: str, week: str) -> dict[str, Any]:
    """Build one day-by-period table for every selected class, teacher or room."""
    if view_kind not in {"class", "teacher", "room"}:
        raise ValueError("Choose class, teacher or room.")
    if week not in {"both", "A", "B"}:
        raise ValueError("Choose both, A or B.")

    collection = {
        "class": view.get("classes", []),
        "teacher": view.get("teachers", []),
        "room": view.get("rooms", []),
    }[view_kind]
    selected_ids = None if ids == "all" else {int(value) for value in ids.split(",") if value}
    selected = [item for item in collection if selected_ids is None or item["id"] in selected_ids]
    periods = view.get("periods", [])
    days = view.get("days", [])
    period_index = {period["id"]: index for index, period in enumerate(periods)}
    grid_columns = []
    grid_column_for_period = {}
    for index, period in enumerate(periods):
        grid_column_for_period[index] = len(grid_columns)
        grid_columns.append({"kind": "period", "period": period})
        if period.get("break_after"):
            grid_columns.append({"kind": "break", "period": period})

    items = []
    for item in selected:
        cards = [
            card
            for card in view.get("cards", [])
            if _belongs(card, view_kind, item["id"])
            and card.get("placement")
            and (week == "both" or card.get("weeks") in ("all", week))
        ]
        cells: dict[tuple[int, int], list[dict[str, Any]]] = {}
        occupants: dict[tuple[int, int], list[dict[str, Any]]] = {}
        for card in cards:
            placement = card["placement"]
            start = period_index.get(placement["period_id"])
            if start is None:
                continue
            day_id = placement["day_id"]
            cells.setdefault((day_id, start), []).append(card)
            for index in range(start, min(start + int(card.get("length", 1)), len(periods))):
                occupants.setdefault((day_id, index), []).append(card)

        rows = []
        merges = []
        for day_index, day in enumerate(days):
            row = []
            for index, _period in enumerate(periods):
                found = cells.get((day["id"], index), [])
                row.append(
                    "\n".join(
                        _card_label(view, card, view_kind, item["id"]) for card in found
                    )
                )
                if found and max(int(card.get("length", 1)) for card in found) > 1:
                    length = max(int(card.get("length", 1)) for card in found)
                    start_ids = {card["card_id"] for card in found}
                    covered = [
                        occupants.get((day["id"], covered_index), [])
                        for covered_index in range(index, min(index + length, len(periods)))
                    ]
                    same_cards_cover_every_period = all(
                        {card["card_id"] for card in entries} == start_ids
                        for entries in covered
                    )
                    same_length = all(int(card.get("length", 1)) == length for card in found)
                    if same_cards_cover_every_period and same_length:
                        start_column = grid_column_for_period[index]
                        last_index = min(index + length - 1, len(periods) - 1)
                        end_column = grid_column_for_period[last_index]
                        merges.append(
                            {
                                "row": day_index + 4,
                                "start_col": start_column + 2,
                                "end_col": end_column + 2,
                            }
                        )

            merge_by_start = {
                merge["start_col"] - 2: merge["end_col"] - merge["start_col"] + 1
                for merge in merges
                if merge["row"] == day_index + 4
            }
            display_columns = []
            index = 0
            while index < len(periods):
                span = merge_by_start.get(grid_column_for_period[index], 1)
                found = cells.get((day["id"], index), [])
                display_columns.append(
                    {
                        "kind": "period",
                        "cards": [
                            {
                                "label": _card_label(view, card, view_kind, item["id"]),
                                "background": _course_colour(card.get("course", {}))[0],
                                "border": _course_colour(card.get("course", {}))[1],
                            }
                            for card in found
                        ],
                        "colspan": span,
                    }
                )
                last_period = min(index + span - 1, len(periods) - 1)
                if periods[last_period].get("break_after"):
                    display_columns.append({"kind": "break", "cards": [], "colspan": 1})
                index += span
            rows.append(
                {
                    "day": day,
                    "cells": row,
                    "display_columns": display_columns,
                }
            )

        legend_by_code = {}
        for card in cards:
            course = card.get("course", {})
            code = course.get("code", "Lesson")
            background, border = _course_colour(course)
            legend_by_code[code] = {"code": code, "background": background, "border": border}

        items.append(
            {
                "id": item["id"],
                "name": item.get("name") or item.get("code", ""),
                "code": item.get("code", item.get("name", "")),
                "sheet_name": _sheet_name(item.get("code") or item.get("name") or str(item["id"])),
                "rows": rows,
                "merges": merges,
                "cards": cards,
                "cells": cells,
                "legend": list(legend_by_code.values()),
            }
        )

    labels = view.get("labels", {})
    return {
        "title": " · ".join(
            part
            for part in (
                labels.get("institution"),
                labels.get("department"),
                labels.get("semester"),
            )
            if part
        ),
        "semester": labels.get("semester", ""),
        "week": week,
        "view": view_kind,
        "periods": periods,
        "columns": grid_columns,
        "items": items,
    }


def _belongs(card: dict[str, Any], view_kind: str, item_id: int) -> bool:
    if view_kind == "class":
        return any(audience.get("class_id") == item_id for audience in card.get("audiences", []))
    if view_kind == "teacher":
        return item_id in card.get("teacher_ids", [])
    return bool(card.get("placement")) and card["placement"].get("room_id") == item_id


def _card_label(view: dict[str, Any], card: dict[str, Any], view_kind: str, item_id: int) -> str:
    course = card.get("course", {}).get("code", "Lesson")
    classes = {one["id"]: one.get("code", one.get("name", "")) for one in view.get("classes", [])}
    teachers = {one["id"]: one.get("code", one.get("name", "")) for one in view.get("teachers", [])}
    rooms = {one["id"]: one.get("name", "") for one in view.get("rooms", [])}
    audiences = card.get("audiences", [])
    class_codes = [classes.get(one.get("class_id"), "") for one in audiences]
    teacher_codes = [teachers.get(one, "") for one in card.get("teacher_ids", [])]
    room_name = rooms.get(card.get("placement", {}).get("room_id"), "")
    group_name = _group_name(view, audiences, item_id) if view_kind == "class" else None

    if view_kind == "class":
        second = " · ".join(part for part in (" ".join(teacher_codes), room_name) if part)
        first = " · ".join(part for part in (course, group_name) if part)
    elif view_kind == "teacher":
        second = " · ".join(part for part in (", ".join(class_codes), room_name) if part)
        first = course
    else:
        second = " · ".join(
            part for part in (", ".join(class_codes), " ".join(teacher_codes)) if part
        )
        first = course
    label = " · ".join(part for part in (first, second) if part)
    if card.get("weeks") in ("A", "B"):
        label += f" [{card['weeks']}]"
    return label


def _group_name(view: dict[str, Any], audiences: list[dict[str, Any]], class_id: int) -> str | None:
    audience = next(
        (
            one
            for one in audiences
            if one.get("class_id") == class_id and one.get("group_id")
        ),
        None,
    )
    if not audience:
        return None
    for klass in view.get("classes", []):
        if klass["id"] != class_id:
            continue
        for division in klass.get("divisions", []):
            for group in division.get("groups", []):
                if group["id"] == audience["group_id"]:
                    return group["name"]
    return None


def _course_colour(course: dict[str, Any]) -> tuple[str, str]:
    if course.get("colour") is not None:
        return COURSE_PALETTE[int(course["colour"]) % len(COURSE_PALETTE)]
    index = sum(ord(char) for char in str(course.get("code", ""))) % len(COURSE_PALETTE)
    return COURSE_PALETTE[index]


def _sheet_name(value: str) -> str:
    cleaned = "".join("_" if char in "[]:*?/\\" else char for char in value)
    return (cleaned or "Routine")[:31]
