"""The day, period and room options each card may still use.

Throwing away options that can never be valid before the model is built keeps
the search small: the IUT data drops from about 285,000 room options to about
44,000. Every removal here stands for a hard rule, so the model needs no
constraint for it.
"""

from dataclasses import dataclass

from solver.problem import Card, Problem

# One option of a card: the day, the period it starts in, and the room it is
# in. The room is `None` for a lesson that needs no room at all.
Option = tuple[str, int, str | None]


@dataclass(frozen=True)
class _Grid:
    """The period grid in the shape the filters need."""

    days: tuple[str, ...]
    periods: tuple[int, ...]
    block_starts: frozenset[int]
    break_after: frozenset[int]


def build_domains(problem: Problem) -> dict[str, tuple[Option, ...]]:
    """The options every card keeps, by card id.

    A card whose tuple is empty can never be placed; the caller reports the
    problem as impossible instead of asking the solver.
    """
    grid = _read_grid(problem)
    rooms = _rooms_by_card(problem)

    return {card.id: _options_of(card, grid, rooms[card.id]) for card in problem.cards}


def _options_of(card: Card, grid: _Grid, rooms: tuple[str | None, ...]) -> tuple[Option, ...]:
    """Every option of one card that the filters D1 to D3 leave alone."""
    options: list[Option] = []
    for day in grid.days:
        for start in grid.periods:
            if not _slot_fits_the_grid(grid, card, day, start):  # D1, rule H2
                continue
            if not _keeps_the_fixed_slot(card, day, start):  # D3, rule H7
                continue
            options.extend((day, start, room) for room in rooms)  # D2, rule H6
    return tuple(options)


def _slot_fits_the_grid(grid: _Grid, card: Card, day: str, start: int) -> bool:
    """D1: a long lesson starts a block and never runs across a break."""
    if day not in grid.days:
        return False
    covered = covered_periods(card, start)
    if any(period not in grid.periods for period in covered):
        return False
    if card.length_periods > 1 and start not in grid.block_starts:
        return False
    # The last period of a lesson may be followed by a break; an earlier one
    # may not, because the lesson would then run through the break.
    return not any(period in grid.break_after for period in covered[:-1])


def _keeps_the_fixed_slot(card: Card, day: str, start: int) -> bool:
    """D3: a card the department fixed may only sit in the slot it was given."""
    if card.fixed_day is None and card.fixed_period is None:
        return True
    return card.fixed_day == day and card.fixed_period == start


def _rooms_by_card(problem: Problem) -> dict[str, tuple[str | None, ...]]:
    """D2: the rooms each card may use, in the order the data lists them."""
    group_rooms = {group.id: group.rooms for group in problem.room_groups}
    active = {room.id for room in problem.rooms if room.active}

    chosen: dict[str, tuple[str | None, ...]] = {}
    for card in problem.cards:
        if card.exact_room is not None:
            chosen[card.id] = (card.exact_room,)
        elif card.room_group is not None:
            rooms = group_rooms.get(card.room_group, ())
            chosen[card.id] = tuple(room for room in rooms if room in active)
        else:
            # A lesson with no room need is placed without a room.
            chosen[card.id] = (None,)
    return chosen


def _read_grid(problem: Problem) -> _Grid:
    """Read the days and periods once, so the filters do not walk them again."""
    return _Grid(
        days=tuple(day.id for day in problem.days if day.active),
        periods=tuple(period.id for period in problem.periods),
        block_starts=frozenset(period.id for period in problem.periods if period.starts_block),
        break_after=frozenset(period.id for period in problem.periods if period.break_after),
    )


def covered_periods(card: Card, start: int) -> tuple[int, ...]:
    """The periods a card sits in: its start period and the ones after it."""
    return tuple(range(start, start + card.length_periods))
