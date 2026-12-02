"""The yes-or-no questions CP-SAT answers about a routine.

The puzzle is written as Boolean variables: "does this card start on this day,
in this period, in this room?" Two families are used, because the teacher and
class rules do not care which room a lesson is in and stay much smaller
without it.
"""

from dataclasses import dataclass

from ortools.sat.python import cp_model

from solver.domains import Option


@dataclass(frozen=True)
class Variables:
    """The variables of one model.

    `x[card, day, period, room]` is true when the card starts there in that
    room. `y[card, day, period]` is true when it starts there in any room, and
    is the only family a lesson that needs no room has. `starts` lists the day
    and period pairs each card kept, so the rules can walk them without
    searching the dictionaries.
    """

    x: dict[tuple[str, str, int, str], cp_model.IntVar]
    y: dict[tuple[str, str, int], cp_model.IntVar]
    starts: dict[str, tuple[tuple[str, int], ...]]


def build_variables(
    model: cp_model.CpModel,
    domains: dict[str, tuple[Option, ...]],
) -> Variables:
    """Make one variable per option and link the room answers to the slot answer."""
    x: dict[tuple[str, str, int, str], cp_model.IntVar] = {}
    y: dict[tuple[str, str, int], cp_model.IntVar] = {}
    starts: dict[str, tuple[tuple[str, int], ...]] = {}

    for card_id, options in domains.items():
        rooms_by_start = _rooms_by_start(options)
        starts[card_id] = tuple(rooms_by_start)
        for (day, period), rooms in rooms_by_start.items():
            slot = model.new_bool_var(f"y[{card_id},{day},{period}]")
            y[(card_id, day, period)] = slot
            _add_room_variables(model, x, card_id, day, period, rooms, slot)

    return Variables(x=x, y=y, starts=starts)


def _add_room_variables(
    model: cp_model.CpModel,
    x: dict[tuple[str, str, int, str], cp_model.IntVar],
    card_id: str,
    day: str,
    period: int,
    rooms: list[str | None],
    slot: cp_model.IntVar,
) -> None:
    """One variable per room of this start, tied to the start itself."""
    in_room = []
    for room in rooms:
        if room is None:
            continue
        variable = model.new_bool_var(f"x[{card_id},{day},{period},{room}]")
        x[(card_id, day, period, room)] = variable
        in_room.append(variable)

    if in_room:
        # Exactly one of the rooms is used when the card starts here, and none
        # of them when it starts somewhere else.
        model.add(sum(in_room) == slot)


def _rooms_by_start(options: tuple[Option, ...]) -> dict[tuple[str, int], list[str | None]]:
    """The rooms each start of one card may use, keeping the order of the data."""
    grouped: dict[tuple[str, int], list[str | None]] = {}
    for day, period, room in options:
        grouped.setdefault((day, period), []).append(room)
    return grouped
