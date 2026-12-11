"""Compare two saved RoutineViews by the stable card id."""

from typing import Any


def diff(view_a: dict[str, Any], view_b: dict[str, Any]) -> dict[str, Any]:
    """Describe placement changes between two RoutineViews."""
    cards_a = {card["card_id"]: card for card in view_a.get("cards", [])}
    cards_b = {card["card_id"]: card for card in view_b.get("cards", [])}
    ids_a, ids_b = set(cards_a), set(cards_b)

    only_in_a = [
        _only_card(view_a, cards_a[card_id]) for card_id in sorted(ids_a - ids_b)
    ]
    only_in_b = [
        _only_card(view_b, cards_b[card_id]) for card_id in sorted(ids_b - ids_a)
    ]

    moved = []
    same_count = 0
    for card_id in sorted(ids_a & ids_b):
        before = _position(view_a, cards_a[card_id])
        after = _position(view_b, cards_b[card_id])
        if before == after:
            same_count += 1
            continue

        if before is None or after is None:
            change = "time"
        else:
            time_changed = (before.get("day"), before.get("period")) != (
                after.get("day"), after.get("period")
            )
            room_changed = before.get("room") != after.get("room")
            change = "both" if time_changed and room_changed else "time" if time_changed else "room"
        moved.append(
            {
                "card_id": card_id,
                "label": _label(view_a, cards_a[card_id]),
                "before": before,
                "after": after,
                "change": change,
            }
        )

    return {
        "a": view_a.get("version", {}).get("id"),
        "b": view_b.get("version", {}).get("id"),
        "moved_count": len(moved),
        "same_count": same_count,
        "moved": moved,
        "only_in_a": only_in_a,
        "only_in_b": only_in_b,
    }


def _only_card(view: dict[str, Any], card: dict[str, Any]) -> dict[str, Any]:
    return {"card_id": card["card_id"], "label": _label(view, card)}


def _position(view: dict[str, Any], card: dict[str, Any]) -> dict[str, Any] | None:
    placement = card.get("placement")
    if not placement:
        return None

    day = next(
        (one for one in view.get("days", []) if one["id"] == placement["day_id"]),
        None,
    )
    period = next(
        (one for one in view.get("periods", []) if one["id"] == placement["period_id"]),
        None,
    )
    room = next(
        (one for one in view.get("rooms", []) if one["id"] == placement.get("room_id")),
        None,
    )
    return {
        "day": day.get("short_name", day.get("name", "")) if day else "",
        "period": period.get("number") if period else None,
        "room": room.get("name") if room else None,
    }


def _label(view: dict[str, Any], card: dict[str, Any]) -> str:
    course = card.get("course", {}).get("code", "Lesson")
    classes = {
        one["id"]: one.get("code", one.get("name", ""))
        for one in view.get("classes", [])
    }
    teachers = {
        one["id"]: one.get("code", one.get("name", ""))
        for one in view.get("teachers", [])
    }
    audience_labels = []
    for item in card.get("audiences", []):
        class_id = item.get("class_id")
        class_label = classes.get(class_id, "")
        group_label = _group_name(view, class_id, item.get("group_id"))
        audience_labels.append(" ".join(part for part in (class_label, group_label) if part))
    audience = ", ".join(audience_labels)
    teacher_codes = ", ".join(
        teachers.get(teacher_id, "")
        for teacher_id in card.get("teacher_ids", [])
    )
    parts = [course, audience, teacher_codes]
    return " · ".join(part for part in parts if part)



def _group_name(view: dict[str, Any], class_id: int, group_id: int | None) -> str | None:
    if group_id is None:
        return None
    for klass in view.get("classes", []):
        if klass["id"] != class_id:
            continue
        for division in klass.get("divisions", []):
            for group in division.get("groups", []):
                if group["id"] == group_id:
                    return group.get("name")
    return None
