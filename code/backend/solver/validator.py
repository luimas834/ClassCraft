"""Checks a finished routine against the hard rules with plain loops.

The validator is the referee for the solver. It never imports OR-Tools, so a
mistake in the solver's model cannot hide a clash from this check.
"""

from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations

from solver.problem import Card, Placement, Problem, Settings, TimeOff

# What one card claims of one class in one slot: the card id and the group, if any.
_Seat = tuple[str, str | None]


@dataclass(frozen=True)
class Violation:
    """One broken hard rule, with a sentence a committee member can read."""

    rule: str
    card_ids: tuple[str, ...]
    day: str | None
    period: int | None
    text: str


@dataclass(frozen=True)
class _Grid:
    """The period grid in the shape the checks need."""

    active_days: frozenset[str]
    periods: frozenset[int]
    block_starts: frozenset[int]
    break_after: frozenset[int]


def validate(
    problem: Problem,
    placements: list[Placement],
    settings: Settings | None = None,
) -> list[Violation]:
    """Return every broken hard rule, in rule order.

    H11 is missing from the list on purpose: a lock tells the next generation
    what to leave alone, so it is not something a finished routine can break.

    `settings` says which switchable rules are on; it defaults to the settings
    that came with the problem.
    """
    rules = problem.settings if settings is None else settings
    cards = {card.id: card for card in problem.cards}
    placed = [item for item in placements if item.card_id in cards]

    found: list[Violation] = []
    found += _check_h1(problem, placed)
    found += _check_h2(problem, placed, cards)
    found += _check_h3(problem, placed, cards)
    found += _check_h4(problem, placed, cards)
    found += _check_h5(problem, placed, cards)
    found += _check_h6(problem, placed, cards)
    found += _check_h7(problem, placed, cards)
    if rules.h8:
        found += _check_h8(problem, placed, cards)
    if rules.h9:
        found += _check_h9(problem, placed, cards)
    if rules.h10:
        found += _check_h10(problem, placed, cards)
    if rules.h12:
        found += _check_h12(problem, placed, cards)
    return sorted(found, key=lambda item: (item.rule, item.card_ids))


def _check_h1(problem: Problem, placed: list[Placement]) -> list[Violation]:
    """H1: every card is placed exactly once."""
    counts: dict[str, int] = defaultdict(int)
    for item in placed:
        counts[item.card_id] += 1

    found: list[Violation] = []
    for card in problem.cards:
        times = counts[card.id]
        if times == 1:
            continue
        audience = _audience_label(problem, card)
        if times == 0:
            text = f"{card.course} for {audience} is not placed."
        else:
            text = f"{card.course} for {audience} is placed more than once."
        found.append(Violation("H1", (card.id,), None, None, text))
    return found


def _check_h2(
    problem: Problem,
    placed: list[Placement],
    cards: dict[str, Card],
) -> list[Violation]:
    """H2: a long lesson starts a block and never runs across a break."""
    grid = _read_grid(problem)

    found: list[Violation] = []
    for item in placed:
        card = cards[item.card_id]
        if not _slot_is_impossible(grid, card, item):
            continue
        audience = _audience_label(problem, card)
        found.append(
            Violation(
                "H2",
                (card.id,),
                item.day,
                item.start_period,
                f"{card.course} for {audience} cannot start at period {item.start_period}.",
            )
        )
    return found


def _slot_is_impossible(grid: _Grid, card: Card, placement: Placement) -> bool:
    """No lesson of this length may start here, whatever else is placed."""
    if placement.day not in grid.active_days:
        return True
    covered = _covered_periods(card, placement)
    if any(period not in grid.periods for period in covered):
        return True
    if card.length_periods > 1 and placement.start_period not in grid.block_starts:
        return True
    # The last period of a lesson may be followed by a break; an earlier one may not.
    return any(period in grid.break_after for period in covered[:-1])


def _read_grid(problem: Problem) -> _Grid:
    """Read the days and periods once, so the checks do not walk them again."""
    return _Grid(
        active_days=frozenset(day.id for day in problem.days if day.active),
        periods=frozenset(period.id for period in problem.periods),
        block_starts=frozenset(period.id for period in problem.periods if period.starts_block),
        break_after=frozenset(period.id for period in problem.periods if period.break_after),
    )


def _covered_periods(card: Card, placement: Placement) -> tuple[int, ...]:
    """The periods a card sits in: its start period and the ones after it."""
    start = placement.start_period
    return tuple(range(start, start + card.length_periods))


def _check_h3(
    problem: Problem,
    placed: list[Placement],
    cards: dict[str, Card],
) -> list[Violation]:
    """H3: a teacher takes one lesson at a time."""
    busy: dict[tuple[str, str, str, int], list[Placement]] = defaultdict(list)
    for item in placed:
        card = cards[item.card_id]
        for teacher in card.teachers:
            for week in _weeks_of(card, item):
                for period in _covered_periods(card, item):
                    busy[(teacher, week, item.day, period)].append(item)

    found: list[Violation] = []
    for (teacher, _week, day, period), items in busy.items():
        for one, two in _card_pairs(cards, items):
            found.append(
                Violation(
                    "H3",
                    (one.id, two.id),
                    day,
                    period,
                    f"{_teacher_label(problem, teacher)} teaches {one.course} and "
                    f"{two.course} at the same time ({day}, period {period}).",
                )
            )
    return _earliest_per_pair(problem, found)


def _weeks_of(card: Card, placement: Placement) -> tuple[str, ...]:
    """The weeks a placement runs in. An alternate-week card runs in one week."""
    if placement.week is None:
        return card.weeks
    return tuple(week for week in card.weeks if week == placement.week)


def _card_pairs(cards: dict[str, Card], items: list[Placement]) -> list[tuple[Card, Card]]:
    """Every pair of different cards sharing one slot, in a fixed order."""
    unique = sorted({item.card_id for item in items})
    return [(cards[first], cards[second]) for first, second in combinations(unique, 2)]


def _earliest_per_pair(problem: Problem, found: list[Violation]) -> list[Violation]:
    """Keep one sentence per pair of cards: the earliest slot they share."""
    day_order = {day.id: index for index, day in enumerate(problem.days)}
    best: dict[tuple[str, tuple[str, ...]], Violation] = {}
    for item in found:
        key = (item.rule, item.card_ids)
        current = best.get(key)
        if current is None or _slot_order(day_order, item) < _slot_order(day_order, current):
            best[key] = item
    return list(best.values())


def _slot_order(day_order: dict[str, int], item: Violation) -> tuple[int, int]:
    """How early in the week a violation sits, so one pair gives one sentence."""
    return (day_order.get(item.day, len(day_order)), item.period or 0)


def _check_h4(
    problem: Problem,
    placed: list[Placement],
    cards: dict[str, Card],
) -> list[Violation]:
    """H4: a room holds one lesson at a time."""
    busy: dict[tuple[str, str, str, int], list[Placement]] = defaultdict(list)
    for item in placed:
        if item.room is None:
            continue
        card = cards[item.card_id]
        for week in _weeks_of(card, item):
            for period in _covered_periods(card, item):
                busy[(item.room, week, item.day, period)].append(item)

    found: list[Violation] = []
    for (room, _week, day, period), items in busy.items():
        for one, two in _card_pairs(cards, items):
            found.append(
                Violation(
                    "H4",
                    (one.id, two.id),
                    day,
                    period,
                    f"{room} holds {one.course} and {two.course} at the same time "
                    f"({day}, period {period}).",
                )
            )
    return _earliest_per_pair(problem, found)


def _check_h5(
    problem: Problem,
    placed: list[Placement],
    cards: dict[str, Card],
) -> list[Violation]:
    """H5: a student group attends one lesson at a time."""
    division_of = _division_of_group(problem)
    busy: dict[tuple[str, str, str, int], list[_Seat]] = defaultdict(list)
    for item in placed:
        card = cards[item.card_id]
        for audience in card.audiences:
            for week in _weeks_of(card, item):
                for period in _covered_periods(card, item):
                    key = (audience.class_id, week, item.day, period)
                    busy[key].append((item.card_id, audience.group_id))

    found: list[Violation] = []
    for (class_id, _week, day, period), seats in busy.items():
        for first, second in _seat_pairs(seats):
            if not _seats_clash(division_of, class_id, first[1], second[1]):
                continue
            one, two = cards[first[0]], cards[second[0]]
            found.append(
                Violation(
                    "H5",
                    (one.id, two.id),
                    day,
                    period,
                    f"{_class_label(problem, class_id)} has {one.course} and "
                    f"{two.course} at the same time ({day}, period {period}).",
                )
            )
    return _earliest_per_pair(problem, found)


def _seat_pairs(seats: list[_Seat]) -> list[tuple[_Seat, _Seat]]:
    """Every pair of seats of one class in one slot that belongs to two cards."""
    unique = sorted(set(seats), key=lambda seat: (seat[0], seat[1] or ""))
    return [(one, two) for one, two in combinations(unique, 2) if one[0] != two[0]]


def _seats_clash(
    division_of: dict[tuple[str, str], str],
    class_id: str,
    first_group: str | None,
    second_group: str | None,
) -> bool:
    """Two lessons of one class clash unless they are two groups of one division."""
    if first_group is None or second_group is None:
        return True
    if first_group == second_group:
        return True
    first = division_of.get((class_id, first_group))
    second = division_of.get((class_id, second_group))
    if first is None or second is None:
        return True
    return first != second


def _division_of_group(problem: Problem) -> dict[tuple[str, str], str]:
    """Which division each group belongs to, for every class."""
    return {
        (student_class.id, group.id): division.id
        for student_class in problem.classes
        for division in student_class.divisions
        for group in division.groups
    }


def _check_h6(
    problem: Problem,
    placed: list[Placement],
    cards: dict[str, Card],
) -> list[Violation]:
    """H6: a lesson keeps its exact room, or uses a room of its room group."""
    group_rooms = {group.id: set(group.rooms) for group in problem.room_groups}
    active_rooms = {room.id for room in problem.rooms if room.active}

    found: list[Violation] = []
    for item in placed:
        card = cards[item.card_id]
        if item.room in _allowed_rooms(card, group_rooms, active_rooms):
            continue
        audience = _audience_label(problem, card)
        where = "no room" if item.room is None else item.room
        text = f"{card.course} for {audience} is in {where}, which is not allowed for it."
        found.append(Violation("H6", (card.id,), item.day, item.start_period, text))
    return found


def _allowed_rooms(
    card: Card,
    group_rooms: dict[str, set[str]],
    active_rooms: set[str],
) -> set[str | None]:
    """The rooms a card may use. A card that needs no room may only have none."""
    if card.exact_room is not None:
        return {card.exact_room}
    if card.room_group is not None:
        return set(group_rooms.get(card.room_group, set()) & active_rooms)
    return {None}


def _check_h7(
    problem: Problem,
    placed: list[Placement],
    cards: dict[str, Card],
) -> list[Violation]:
    """H7: a fixed card keeps the slot the department gave it."""
    found: list[Violation] = []
    for item in placed:
        card = cards[item.card_id]
        if card.fixed_day is None and card.fixed_period is None:
            continue
        if card.fixed_day == item.day and card.fixed_period == item.start_period:
            continue
        audience = _audience_label(problem, card)
        found.append(
            Violation(
                "H7",
                (card.id,),
                card.fixed_day,
                card.fixed_period,
                f"{card.course} for {audience} is fixed on {card.fixed_day}, "
                f"period {card.fixed_period}, but is placed elsewhere.",
            )
        )
    return found


def _check_h8(
    problem: Problem,
    placed: list[Placement],
    cards: dict[str, Card],
) -> list[Violation]:
    """H8: a teacher teaches only in the periods they are available."""
    away = _time_off_by_entity(problem, "teacher")

    found: list[Violation] = []
    for item in placed:
        card = cards[item.card_id]
        for teacher in card.teachers:
            period = _first_blocked_period(away.get(teacher, ()), card, item)
            if period is None:
                continue
            found.append(
                Violation(
                    "H8",
                    (card.id,),
                    item.day,
                    period,
                    f"{_teacher_label(problem, teacher)} is not available on "
                    f"{item.day}, period {period}, but teaches {card.course}.",
                )
            )
    return found


def _time_off_by_entity(problem: Problem, entity_type: str) -> dict[str, tuple[TimeOff, ...]]:
    """The time off of each teacher, room or class. A preferred slot is not time off."""
    collected: dict[str, list[TimeOff]] = defaultdict(list)
    for entry in problem.time_off:
        if entry.entity_type == entity_type and not entry.preferred:
            collected[entry.entity_id].append(entry)
    return {key: tuple(value) for key, value in collected.items()}


def _first_blocked_period(
    entries: tuple[TimeOff, ...],
    card: Card,
    placement: Placement,
) -> int | None:
    """The first period of a placement that the time off of the entity blocks."""
    weeks = _weeks_of(card, placement)
    for period in _covered_periods(card, placement):
        if any(_blocks_slot(entry, placement.day, period, weeks) for entry in entries):
            return period
    return None


def _blocks_slot(entry: TimeOff, day: str, period: int, weeks: tuple[str, ...]) -> bool:
    """Does a time-off entry cover this slot? An entry with no period covers the day."""
    if entry.day != day:
        return False
    if entry.period is not None and entry.period != period:
        return False
    return entry.week is None or entry.week in weeks


def _check_h9(
    problem: Problem,
    placed: list[Placement],
    cards: dict[str, Card],
) -> list[Violation]:
    """H9: the same course is not held twice on one day for the same audience."""
    on_day: dict[tuple[str, tuple[tuple[str, str], ...], str], list[str]] = defaultdict(list)
    for item in placed:
        card = cards[item.card_id]
        if card.allow_same_day:
            continue
        on_day[(card.course, _audience_key(card), item.day)].append(card.id)

    found: list[Violation] = []
    for (course, _audience, day), card_ids in on_day.items():
        unique = tuple(sorted(set(card_ids)))
        if len(unique) < 2:
            continue
        audience = _audience_label(problem, cards[unique[0]])
        text = f"{course} for {audience} is held twice on {day}."
        found.append(Violation("H9", unique, day, None, text))
    return found


def _check_h10(
    problem: Problem,
    placed: list[Placement],
    cards: dict[str, Card],
) -> list[Violation]:
    """H10: a room or a class is not used during its time off."""
    rooms = _time_off_by_entity(problem, "room")
    classes = _time_off_by_entity(problem, "class")

    found: list[Violation] = []
    for item in placed:
        card = cards[item.card_id]
        if item.room is not None:
            period = _first_blocked_period(rooms.get(item.room, ()), card, item)
            if period is not None:
                found.append(
                    Violation(
                        "H10",
                        (card.id,),
                        item.day,
                        period,
                        f"{item.room} is reserved on {item.day}, period {period}, "
                        f"but holds {card.course}.",
                    )
                )
        for audience in card.audiences:
            period = _first_blocked_period(classes.get(audience.class_id, ()), card, item)
            if period is None:
                continue
            found.append(
                Violation(
                    "H10",
                    (card.id,),
                    item.day,
                    period,
                    f"{_class_label(problem, audience.class_id)} has time off on "
                    f"{item.day}, period {period}, but has {card.course}.",
                )
            )
    return found


# H11 has no check here on purpose. A lock says what the next generation must
# leave alone, which is an instruction to the solver rather than something one
# can read off a finished routine. `domains.py` enforces it with filter D6.


def _check_h12(
    problem: Problem,
    placed: list[Placement],
    cards: dict[str, Card],
) -> list[Violation]:
    """H12: the room a lesson sits in has a seat for every student."""
    seats = {room.id: room.capacity for room in problem.rooms if room.capacity is not None}

    found: list[Violation] = []
    for item in placed:
        card = cards[item.card_id]
        if item.room is None:
            continue
        holds = seats.get(item.room)
        students = _students_of_card(problem, card)
        # An unknown capacity or class size is not a violation; nobody has
        # given us the number, so there is nothing to compare.
        if holds is None or students is None or holds >= students:
            continue
        found.append(
            Violation(
                "H12",
                (card.id,),
                item.day,
                item.start_period,
                f"{item.room} has {holds} seats but {card.course} for "
                f"{_audience_label(problem, card)} has {students} students.",
            )
        )
    return found


def _students_of_card(problem: Problem, card: Card) -> int | None:
    """How many students sit in one card, or None when a size is missing."""
    if not card.audiences:
        return None
    classes = {item.id: item for item in problem.classes}

    total = 0
    for audience in card.audiences:
        student_class = classes.get(audience.class_id)
        if student_class is None:
            return None
        if audience.group_id is None:
            size = student_class.size
        else:
            size = next(
                (
                    group.size
                    for division in student_class.divisions
                    for group in division.groups
                    if group.id == audience.group_id
                ),
                None,
            )
        if size is None:
            return None
        total += size
    return total


def _audience_key(card: Card) -> tuple[tuple[str, str], ...]:
    """The audiences of a card in a fixed order, so two cards can be compared."""
    return tuple(
        sorted((audience.class_id, audience.group_id or "") for audience in card.audiences)
    )


def _teacher_label(problem: Problem, teacher_id: str) -> str:
    """The short code a routine prints for a teacher, for example `KH`."""
    for teacher in problem.teachers:
        if teacher.id == teacher_id:
            return teacher.printed_as or teacher.name
    return teacher_id


def _class_label(problem: Problem, class_id: str) -> str:
    """The name a routine prints for a class."""
    for student_class in problem.classes:
        if student_class.id == class_id:
            return student_class.name
    return class_id


def _audience_label(problem: Problem, card: Card) -> str:
    """Who sits in a lesson: the classes, with the group when there is one."""
    if not card.audiences:
        return "no class"
    parts = []
    for audience in card.audiences:
        name = _class_label(problem, audience.class_id)
        parts.append(f"{name} {audience.group_id}" if audience.group_id else name)
    return ", ".join(parts)


# --- the preferences, counted again without the solver ---------------------
#
# `score` repeats the four penalties of Part 5.5 with plain loops. The solver
# works out the same numbers from its own model, and `solve.py` refuses a
# routine where the two disagree, so a mistake in the model cannot reach the
# database unnoticed.


@dataclass(frozen=True)
class Score:
    """How many preference points a routine costs, and where they came from."""

    total: int
    detail: dict[str, dict[str, int]]

    def penalty(self, code: str) -> int:
        """How many times one preference was broken, whatever its weight."""
        return self.detail.get(code, {}).get("penalty", 0)


def score(
    problem: Problem,
    placements: list[Placement],
    settings: Settings | None = None,
) -> Score:
    """Count the four preferences and add them up with their weights.

    A preference whose weight is zero is switched off: it is left out of the
    breakdown entirely, exactly as the model leaves it out.
    """
    rules = problem.settings if settings is None else settings
    cards = {card.id: card for card in problem.cards}
    placed = [item for item in placements if item.card_id in cards]

    weights = {
        "S1": rules.s1_weight,
        "S2": rules.s2_weight,
        "S3": rules.s3_weight,
        "S4": rules.s4_weight,
    }
    counters = {
        "S1": lambda: _count_idle_gaps(problem, placed, cards),
        "S2": lambda: _count_unwanted_times(problem, placed, cards),
        "S3": lambda: _count_uneven_days(problem, placed, cards),
        "S4": lambda: _count_long_runs(problem, placed, cards, rules.max_consecutive),
    }

    detail: dict[str, dict[str, int]] = {}
    total = 0
    for code, weight in weights.items():
        if not weight:
            continue
        penalty = counters[code]()
        detail[code] = {"penalty": penalty, "weight": weight}
        total += penalty * weight
    return Score(total=total, detail=detail)


def _count_idle_gaps(
    problem: Problem,
    placed: list[Placement],
    cards: dict[str, Card],
) -> int:
    """S1: free periods with a lesson both before and after them, same day."""
    busy = _class_busy_periods(problem, placed, cards)
    order = _periods_in_order(problem)

    gaps = 0
    for periods in busy.values():
        if len(periods) < 2:
            continue
        first, last = min(periods), max(periods)
        # Only the periods between the first and the last lesson of the day
        # can be holes; a free period before or after them is not a gap.
        gaps += sum(1 for period in order if period not in periods and first < period < last)
    return gaps


def _class_busy_periods(
    problem: Problem,
    placed: list[Placement],
    cards: dict[str, Card],
) -> dict[tuple[str, str, str], set[int]]:
    """The periods each regular class is in a lesson, by class, week and day."""
    regular = {item.id for item in problem.classes if item.kind == "regular"}

    busy: dict[tuple[str, str, str], set[int]] = defaultdict(set)
    for item in placed:
        card = cards[item.card_id]
        classes = {audience.class_id for audience in card.audiences} & regular
        for class_id in classes:
            for week in _weeks_of(card, item):
                for period in _covered_periods(card, item):
                    busy[(class_id, week, item.day)].add(period)
    return busy


def _count_unwanted_times(
    problem: Problem,
    placed: list[Placement],
    cards: dict[str, Card],
) -> int:
    """S2: periods taught outside the slots a teacher asked for."""
    wanted = _preferred_by_entity(problem, "teacher")
    if not wanted:
        return 0

    cost = 0
    for item in placed:
        card = cards[item.card_id]
        weeks = _weeks_of(card, item)
        for teacher in card.teachers:
            entries = wanted.get(teacher)
            if not entries:
                continue
            for period in _covered_periods(card, item):
                if not any(_blocks_slot(entry, item.day, period, weeks) for entry in entries):
                    cost += 1
    return cost


def _preferred_by_entity(problem: Problem, entity_type: str) -> dict[str, tuple[TimeOff, ...]]:
    """The slots each teacher asked for, by teacher id."""
    collected: dict[str, list[TimeOff]] = defaultdict(list)
    for entry in problem.time_off:
        if entry.entity_type == entity_type and entry.preferred:
            collected[entry.entity_id].append(entry)
    return {key: tuple(value) for key, value in collected.items()}


def _count_uneven_days(
    problem: Problem,
    placed: list[Placement],
    cards: dict[str, Card],
) -> int:
    """S3: the busiest day of a class minus its quietest, added over classes."""
    days = tuple(day.id for day in problem.days if day.active)
    if len(days) < 2:
        return 0

    busy = _class_busy_periods(problem, placed, cards)
    spread = 0
    for class_id in (item.id for item in problem.classes if item.kind == "regular"):
        # A period taught in week A only still fills that period of the day.
        loads = [
            len(set().union(*(busy.get((class_id, week, day), set()) for week in problem.weeks)))
            for day in days
        ]
        spread += max(loads) - min(loads)
    return spread


def _count_long_runs(
    problem: Problem,
    placed: list[Placement],
    cards: dict[str, Card],
    max_consecutive: int,
) -> int:
    """S4: runs of periods a teacher teaches straight through without a break."""
    windows = _consecutive_windows(problem, max_consecutive)
    if not windows:
        return 0

    busy: dict[tuple[str, str, str], set[int]] = defaultdict(set)
    for item in placed:
        card = cards[item.card_id]
        for teacher in card.teachers:
            for week in _weeks_of(card, item):
                for period in _covered_periods(card, item):
                    busy[(teacher, week, item.day)].add(period)

    return sum(
        1
        for periods in busy.values()
        for window in windows
        if all(period in periods for period in window)
    )


def _consecutive_windows(problem: Problem, max_consecutive: int) -> tuple[tuple[int, ...], ...]:
    """Every run of one more period than the limit that no break interrupts."""
    if max_consecutive < 1:
        return ()
    length = max_consecutive + 1
    order = _periods_in_order(problem)
    breaks = {period.id for period in problem.periods if period.break_after}

    windows = []
    for index in range(len(order) - length + 1):
        window = order[index : index + length]
        # A break after the last period does not interrupt the run; the
        # teacher has already taught all of it by then.
        if any(period in breaks for period in window[:-1]):
            continue
        windows.append(window)
    return tuple(windows)


def _periods_in_order(problem: Problem) -> tuple[int, ...]:
    """The period numbers in the order the grid lists them."""
    return tuple(period.id for period in problem.periods)


# --- what the editor needs to know about one card --------------------------


@dataclass(frozen=True)
class SlotOption:
    """What would happen if one card were moved to one slot.

    `state` is `free` when nothing would break, `clash` when the card would
    collide with another one, and `blocked` when no lesson of this shape may
    sit here at all, whatever else is placed. `reasons` carries one entry per
    rule the move would break, and `free_room_ids` the rooms that are empty
    there, so the editor can offer them.
    """

    day: str
    period: int
    state: str
    reasons: tuple[dict, ...] = ()
    free_room_ids: tuple[str, ...] = ()


def move_options(
    problem: Problem,
    placements: list[Placement],
    card_id: str,
    settings: Settings | None = None,
) -> list[SlotOption]:
    """Label every slot of the grid for one card: free, clash or blocked.

    The card's own placement is ignored while the others are checked, so a
    card never reports a clash with itself. The answer is what the editor
    paints green and red, and the same rules decide it as everywhere else.
    """
    rules = problem.settings if settings is None else settings
    cards = {card.id: card for card in problem.cards}
    card = cards.get(card_id)
    if card is None:
        raise KeyError(f"There is no card {card_id} in this problem.")

    others = [item for item in placements if item.card_id != card_id]
    allowed = _allowed_rooms(
        card,
        {group.id: set(group.rooms) for group in problem.room_groups},
        {room.id for room in problem.rooms if room.active},
    )
    grid = _read_grid(problem)

    found: list[SlotOption] = []
    for day in (item.id for item in problem.days if item.active):
        for period in _periods_in_order(problem):
            found.append(_one_slot(problem, cards, card, others, allowed, grid, rules, day, period))
    return found


def _one_slot(
    problem: Problem,
    cards: dict[str, Card],
    card: Card,
    others: list[Placement],
    allowed: set[str | None],
    grid: _Grid,
    rules: Settings,
    day: str,
    period: int,
) -> SlotOption:
    """Work out the state of one slot for one card."""
    trial = Placement(card_id=card.id, day=day, start_period=period, room=None)

    # A slot no lesson of this shape may use is blocked whatever else happens,
    # so the editor greys it out instead of warning about it.
    if _slot_is_impossible(grid, card, trial):
        return SlotOption(day, period, "blocked")
    if card.fixed_day is not None and (card.fixed_day, card.fixed_period) != (day, period):
        return SlotOption(day, period, "blocked")

    free_rooms = _rooms_free_here(problem, cards, others, card, allowed, day, period)
    reasons = _reasons_against(problem, cards, others, card, rules, day, period)

    if reasons:
        return SlotOption(day, period, "clash", tuple(reasons), tuple(free_rooms))
    # Needing a room and having none left is a clash with whoever holds them.
    if allowed != {None} and not free_rooms:
        full = {
            "rule": "H4",
            "text": f"Every room this lesson may use is taken on {day}, period {period}.",
            "other_card_id": None,
        }
        return SlotOption(day, period, "clash", (full,), ())
    return SlotOption(day, period, "free", (), tuple(free_rooms))


def _reasons_against(
    problem: Problem,
    cards: dict[str, Card],
    others: list[Placement],
    card: Card,
    rules: Settings,
    day: str,
    period: int,
) -> list[dict]:
    """The rules a move to this slot would break, as sentences with a card id.

    The card is put in the slot without a room and the whole routine is run
    past the validator again. Anything it reports about this card is a reason,
    except the room rules, which depend on the room the editor has not chosen
    yet.
    """
    trial = [*others, Placement(card_id=card.id, day=day, start_period=period, room=None)]
    about_room = {"H4", "H6", "H12"}

    reasons: list[dict] = []
    for broken in validate(problem, trial, rules):
        if broken.rule in about_room or card.id not in broken.card_ids:
            continue
        other = next((one for one in broken.card_ids if one != card.id), None)
        reasons.append({"rule": broken.rule, "text": broken.text, "other_card_id": other})
    return reasons


def _rooms_free_here(
    problem: Problem,
    cards: dict[str, Card],
    others: list[Placement],
    card: Card,
    allowed: set[str | None],
    day: str,
    period: int,
) -> list[str]:
    """The rooms this card may use that nothing else is sitting in."""
    if allowed == {None}:
        return []

    trial = Placement(card_id=card.id, day=day, start_period=period, room=None)
    wanted = set(_covered_periods(card, trial))
    weeks = set(card.weeks)

    taken: set[str] = set()
    for item in others:
        if item.room is None or item.day != day:
            continue
        other = cards[item.card_id]
        if not weeks & set(_weeks_of(other, item)):
            continue
        if set(_covered_periods(other, item)) & wanted:
            taken.add(item.room)

    reserved = _time_off_by_entity(problem, "room") if problem.settings.h10 else {}

    free = []
    for room in sorted(one for one in allowed if one is not None):
        if room in taken:
            continue
        # A reserved room is not free either, when that rule is switched on.
        if _first_blocked_period(reserved.get(room, ()), card, trial) is not None:
            continue
        free.append(room)
    return free
