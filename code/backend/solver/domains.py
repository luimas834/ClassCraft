"""The day, period and room options each card may still use.

Throwing away options that can never be valid before the model is built keeps
the search small: the IUT data drops from about 285,000 room options to about
44,000. Every removal here stands for a hard rule, so the model needs no
constraint for it: D1 for H2, D2 for H6, D3 for H7, D4 for H8, D5 for H10,
D6 for H11 and D7 for H12.
"""

from collections import defaultdict
from dataclasses import dataclass

from solver.problem import Card, Problem, Settings, StudentClass, TimeOff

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


@dataclass(frozen=True)
class _Closed:
    """Who is unavailable when, and which rooms are too small for whom.

    All of it is read once, because the filters below ask the same questions
    of every card, every day and every period in turn.
    """

    teachers: dict[str, tuple[TimeOff, ...]]
    rooms: dict[str, tuple[TimeOff, ...]]
    classes: dict[str, tuple[TimeOff, ...]]
    seats: dict[str, int]
    students: dict[str, int]


def build_domains(
    problem: Problem,
    settings: Settings | None = None,
) -> dict[str, tuple[Option, ...]]:
    """The options every card keeps, by card id.

    A card whose tuple is empty can never be placed; the caller reports the
    problem as impossible instead of asking the solver.
    """
    rules = problem.settings if settings is None else settings
    grid = _read_grid(problem)
    rooms = _rooms_by_card(problem)
    closed = _read_closed(problem, rules)

    return {card.id: _options_of(card, grid, rooms[card.id], closed) for card in problem.cards}


def _read_closed(problem: Problem, rules: Settings) -> _Closed:
    """Gather everything the filters need to say no, in the shape they ask for."""
    return _Closed(
        teachers=_time_off_of(problem, "teacher") if rules.h8 else {},
        rooms=_time_off_of(problem, "room") if rules.h10 else {},
        classes=_time_off_of(problem, "class") if rules.h10 else {},
        seats=_room_seats(problem) if rules.h12 else {},
        students=_audience_sizes(problem) if rules.h12 else {},
    )


def _options_of(
    card: Card,
    grid: _Grid,
    rooms: tuple[str | None, ...],
    closed: _Closed,
) -> tuple[Option, ...]:
    """Every option of one card that the filters D1 to D7 leave alone."""
    options: list[Option] = []
    for day in grid.days:
        for start in grid.periods:
            if not _slot_fits_the_grid(grid, card, day, start):  # D1, rule H2
                continue
            if not _keeps_the_fixed_slot(card, day, start):  # D3, rule H7
                continue
            if _is_away(card, closed.teachers, card.teachers, day, start):  # D4, H8
                continue
            if _a_class_is_away(card, closed, day, start):  # D5, rule H10
                continue
            for room in rooms:  # D2, rule H6
                if not _keeps_the_lock(card, day, start, room):  # D6, rule H11
                    continue
                if _is_away(card, closed.rooms, (room,), day, start):  # D5, H10
                    continue
                if _room_is_too_small(card, closed, room):  # D7, rule H12
                    continue
                options.append((day, start, room))
    return tuple(options)


def _a_class_is_away(card: Card, closed: _Closed, day: str, start: int) -> bool:
    """D5: a class in the audience has time off in a period the card covers."""
    classes = tuple({audience.class_id for audience in card.audiences})
    return _is_away(card, closed.classes, classes, day, start)


def _keeps_the_lock(card: Card, day: str, start: int, room: str | None) -> bool:
    """D6: a locked card may only sit where the committee pinned it.

    A lock is an instruction to the next generation, not a property of a
    routine: it says "whatever else you change, leave this one alone".
    """
    if card.lock_day is None:
        return True
    if (card.lock_day, card.lock_period) != (day, start):
        return False
    # A lock made before the card had a room does not tie it to one.
    return card.lock_room is None or card.lock_room == room


def _room_is_too_small(card: Card, closed: _Closed, room: str | None) -> bool:
    """D7: the room has fewer seats than the lesson has students.

    Both numbers have to be known. The department has not given us every room
    capacity or class size, and a guess here would quietly throw away the only
    room a lesson could use.
    """
    if room is None:
        return False
    seats = closed.seats.get(room)
    students = closed.students.get(card.id)
    if seats is None or students is None:
        return False
    return seats < students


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


def _is_away(
    card: Card,
    away: dict[str, tuple[TimeOff, ...]],
    entity_ids: tuple[str | None, ...],
    day: str,
    start: int,
) -> bool:
    """Is any of these teachers, rooms or classes unavailable while the card runs?

    The same question for all three, because time off has the same shape
    whoever it belongs to: a day, perhaps a period, perhaps one week.
    """
    if not away:
        return False
    for entity_id in entity_ids:
        if entity_id is None:
            continue
        entries = away.get(entity_id, ())
        if not entries:
            continue
        for period in covered_periods(card, start):
            if any(_blocks_slot(entry, day, period, card.weeks) for entry in entries):
                return True
    return False


def _blocks_slot(entry: TimeOff, day: str, period: int, weeks: tuple[str, ...]) -> bool:
    """Does a time-off entry cover this slot? An entry with no period covers the day."""
    if entry.day != day:
        return False
    if entry.period is not None and entry.period != period:
        return False
    return entry.week is None or entry.week in weeks


def _time_off_of(problem: Problem, entity_type: str) -> dict[str, tuple[TimeOff, ...]]:
    """The slots each teacher, room or class is unavailable in.

    A preferred slot is a wish, not time off, so it never removes an option.
    """
    collected: dict[str, list[TimeOff]] = defaultdict(list)
    for entry in problem.time_off:
        if entry.entity_type == entity_type and not entry.preferred:
            collected[entry.entity_id].append(entry)
    return {key: tuple(value) for key, value in collected.items()}


def _room_seats(problem: Problem) -> dict[str, int]:
    """How many students each room holds, leaving out the rooms nobody counted."""
    return {room.id: room.capacity for room in problem.rooms if room.capacity is not None}


def _audience_sizes(problem: Problem) -> dict[str, int]:
    """How many students sit in each card, by card id.

    A card whose audience is not fully counted is left out, so D7 lets it use
    any room rather than guessing.
    """
    sizes: dict[str, int] = {}
    for card in problem.cards:
        total = _students_of(problem, card)
        if total is not None:
            sizes[card.id] = total
    return sizes


def _students_of(problem: Problem, card: Card) -> int | None:
    """The students of one card, or None when any part of the count is missing."""
    classes = {item.id: item for item in problem.classes}

    total = 0
    for audience in card.audiences:
        student_class = classes.get(audience.class_id)
        if student_class is None:
            return None
        size = _size_of_audience(student_class, audience.group_id)
        if size is None:
            return None
        total += size
    return total if card.audiences else None


def _size_of_audience(student_class: StudentClass, group_id: str | None) -> int | None:
    """The size of one group, or of the whole class when no group is named."""
    if group_id is None:
        return student_class.size
    for division in student_class.divisions:
        for group in division.groups:
            if group.id == group_id:
                return group.size
    return None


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
