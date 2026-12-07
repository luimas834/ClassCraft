"""Quick arithmetic tests on the data, run before the solver is asked anything.

Most "impossible" routines come from a simple mistake: a teacher who has more
periods to teach than free periods, a lesson longer than any block, two fixed
cards in one slot. Those can be found by counting, in well under a second, and
said in one sentence with a button that opens the place to fix them. The codes
PC-01 to PC-13 and the sentences are fixed by Part 5.9.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from itertools import combinations

from solver.domains import build_domains, covered_periods
from solver.problem import Card, Problem, TimeOff

# The routes of Part 7.3 a Fix button opens.
GRID_ROUTE = "/app/data/grid"
LESSONS_ROUTE = "/app/data/lessons"
TIME_OFF_ROUTE = "/app/data/time-off"
ROOMS_ROUTE = "/app/data/rooms"
RULES_ROUTE = "/app/rules"

# Generation is refused while an item of this level exists.
ERROR = "error"
WARNING = "warning"
INFO = "info"


@dataclass(frozen=True)
class CheckItem:
    """One finding: what it is, how bad, and where to go to put it right."""

    code: str
    level: str
    sentence: str
    fix: dict[str, str] | None = None


@dataclass(frozen=True)
class _Grid:
    """The parts of the period grid every counting check needs."""

    days: tuple[str, ...]
    periods: tuple[int, ...]
    block_starts: frozenset[int]
    break_after: frozenset[int]
    day_names: dict[str, str] = field(default_factory=dict)

    @property
    def cells(self) -> int:
        """How many day-and-period slots the week has at all."""
        return len(self.days) * len(self.periods)


def run_checks(problem: Problem) -> list[CheckItem]:
    """Every finding, errors first, in the order of the codes."""
    grid = _read_grid(problem)

    # Without a grid nothing else can be counted, so that one answer is all
    # the committee gets; the other sentences would only repeat it.
    empty_grid = _pc01(grid)
    if empty_grid:
        return empty_grid

    found: list[CheckItem] = []
    found += _pc02(problem)
    found += _pc03(problem, grid)
    found += _pc04(problem, grid)
    found += _pc05(problem, grid)
    found += _pc06(problem, grid)
    found += _pc07(problem, grid)
    found += _pc08(problem, grid)
    found += _pc09(problem, grid)
    found += _pc10(problem, grid)
    found += _pc11(problem)
    found += _pc12(problem)
    found += _pc13(problem)

    order = {ERROR: 0, WARNING: 1, INFO: 2}
    return sorted(found, key=lambda item: (order[item.level], item.code))


def count_levels(items: list[CheckItem]) -> dict[str, int]:
    """How many of each level, for the summary line of the Generate screen."""
    return {
        "errors": sum(1 for item in items if item.level == ERROR),
        "warnings": sum(1 for item in items if item.level == WARNING),
        "infos": sum(1 for item in items if item.level == INFO),
    }


# --- the thirteen tests -------------------------------------------------


def _pc01(grid: _Grid) -> list[CheckItem]:
    """PC-01: there is no week to place anything in."""
    if grid.days and grid.periods:
        return []
    return [
        CheckItem(
            "PC-01",
            ERROR,
            "The period grid is empty. Add days and periods.",
            {"label": "Open the period grid", "route": GRID_ROUTE},
        )
    ]


def _pc02(problem: Problem) -> list[CheckItem]:
    """PC-02: a lesson nobody attends."""
    return [
        CheckItem(
            "PC-02",
            ERROR,
            f"{_course(card)} has no class. Open the lesson and choose a class.",
            _lesson_fix(card),
        )
        for card in _one_card_per_lesson(problem)
        if not card.audiences
    ]


def _pc03(problem: Problem, grid: _Grid) -> list[CheckItem]:
    """PC-03: a lesson longer than the longest block of periods."""
    longest = _longest_block(grid)
    return [
        CheckItem(
            "PC-03",
            ERROR,
            f"{_course(card)} lasts {card.length_periods} periods but no block "
            f"in the grid is that long.",
            {"label": "Open the period grid", "route": GRID_ROUTE},
        )
        for card in _one_card_per_lesson(problem)
        if card.length_periods > longest
    ]


def _pc04(problem: Problem, grid: _Grid) -> list[CheckItem]:
    """PC-04: a card the filters leave with no slot at all, and why."""
    options = build_domains(problem)
    found: list[CheckItem] = []

    for card in problem.cards:
        if options.get(card.id):
            continue
        # PC-02 and PC-03 already explain their own cards better than this.
        if not card.audiences or card.length_periods > _longest_block(grid):
            continue
        found.append(
            CheckItem(
                "PC-04",
                ERROR,
                f"{_course(card)} for {_audience(problem, card)} has no possible "
                f"slot: {_why_no_slot(problem, card, grid)}.",
                _lesson_fix(card),
            )
        )
    return found


def _pc05(problem: Problem, grid: _Grid) -> list[CheckItem]:
    """PC-05: a teacher with more to teach than free time."""
    away = _time_off_by_owner(problem, "teacher")
    found: list[CheckItem] = []

    for teacher in problem.teachers:
        have = grid.cells - _blocked_cells(away.get(teacher.id, ()), grid)
        need = max(
            _periods_needed(
                card for card in problem.cards if teacher.id in card.teachers and week in card.weeks
            )
            for week in problem.weeks
        )
        if need > have:
            found.append(
                CheckItem(
                    "PC-05",
                    ERROR,
                    f"{_teacher_name(teacher)} must teach {need} periods but is "
                    f"available for {have}.",
                    {
                        "label": "Open this teacher's time off",
                        "route": f"{TIME_OFF_ROUTE}?teacher={teacher.id}",
                    },
                )
            )
    return found


def _pc06(problem: Problem, grid: _Grid) -> list[CheckItem]:
    """PC-06: a class with more lesson periods than free periods."""
    away = _time_off_by_owner(problem, "class")
    found: list[CheckItem] = []

    for klass in problem.classes:
        have = grid.cells - _blocked_cells(away.get(klass.id, ()), grid)
        need = max(_class_periods_needed(problem, klass.id, week) for week in problem.weeks)
        if need > have:
            found.append(
                CheckItem(
                    "PC-06",
                    ERROR,
                    f"{klass.name} has {need} periods of lessons but only " f"{have} free periods.",
                    {"label": "Open the lessons", "route": f"{LESSONS_ROUTE}?class={klass.id}"},
                )
            )
    return found


def _pc07(problem: Problem, grid: _Grid) -> list[CheckItem]:
    """PC-07: a room group asked for more room-periods than it has."""
    away = _time_off_by_owner(problem, "room")
    active = {room.id for room in problem.rooms if room.active}
    found: list[CheckItem] = []

    for group in problem.room_groups:
        rooms = [room for room in group.rooms if room in active]
        have = sum(grid.cells - _blocked_cells(away.get(room, ()), grid) for room in rooms)
        need = max(
            _periods_needed(
                card for card in problem.cards if card.room_group == group.id and week in card.weeks
            )
            for week in problem.weeks
        )
        if need > have:
            found.append(
                CheckItem(
                    "PC-07",
                    ERROR,
                    f"{_group_name(group)} rooms are needed for {need} periods; "
                    f"{have} are available.",
                    {"label": "Open the rooms", "route": ROOMS_ROUTE},
                )
            )
    return found


def _pc08(problem: Problem, grid: _Grid) -> list[CheckItem]:
    """PC-08: one named room asked for more periods than the week holds."""
    away = _time_off_by_owner(problem, "room")
    found: list[CheckItem] = []

    for room in problem.rooms:
        have = grid.cells - _blocked_cells(away.get(room.id, ()), grid) if room.active else 0
        need = max(
            _periods_needed(
                card for card in problem.cards if card.exact_room == room.id and week in card.weeks
            )
            for week in problem.weeks
        )
        if need > have:
            found.append(
                CheckItem(
                    "PC-08",
                    ERROR,
                    f"{_room_name(room)} is needed for {need} periods; {have} are available.",
                    {"label": "Open the rooms", "route": ROOMS_ROUTE},
                )
            )
    return found


def _pc09(problem: Problem, grid: _Grid) -> list[CheckItem]:
    """PC-09: two cards fixed into the same slot that cannot share it."""
    fixed = [
        card
        for card in problem.cards
        if card.fixed_day is not None and card.fixed_period is not None
    ]
    found: list[CheckItem] = []

    for one, two in combinations(fixed, 2):
        if one.fixed_day != two.fixed_day:
            continue
        if not set(covered_periods(one, one.fixed_period)) & set(
            covered_periods(two, two.fixed_period)
        ):
            continue
        # Alternate-week partners never meet, so they may share a slot.
        if not set(one.weeks) & set(two.weeks):
            continue
        if not _share_someone(one, two):
            continue

        day = grid.day_names.get(one.fixed_day, one.fixed_day)
        found.append(
            CheckItem(
                "PC-09",
                ERROR,
                f"{_card_label(problem, one)} and {_card_label(problem, two)} are both "
                f"fixed on {day}, period {one.fixed_period}.",
                _lesson_fix(one),
            )
        )
    return found


def _pc10(problem: Problem, grid: _Grid) -> list[CheckItem]:
    """PC-10: with H9 on, a course needs more different days than exist."""
    if not problem.settings.h9:
        return []

    by_course: dict[tuple[str, tuple, bool], list[Card]] = defaultdict(list)
    for card in problem.cards:
        by_course[(card.course, _audience_key(card), card.allow_same_day)].append(card)

    possible = len(grid.days)
    found: list[CheckItem] = []
    for (_course_id, _key, allow_same_day), cards in by_course.items():
        if allow_same_day or len(cards) <= possible:
            continue
        found.append(
            CheckItem(
                "PC-10",
                ERROR,
                f"{_course(cards[0])} for {_audience(problem, cards[0])} needs "
                f"{len(cards)} different days but only {possible} are possible.",
                {"label": "Open this rule", "route": RULES_ROUTE},
            )
        )
    return found


def _pc11(problem: Problem) -> list[CheckItem]:
    """PC-11: lessons the import was not sure about."""
    unsure = {card.lesson for card in problem.cards if "needs_confirmation" in card.notes}
    if not unsure:
        return []
    return [
        CheckItem(
            "PC-11",
            WARNING,
            f"{len(unsure)} lessons need confirmation.",
            {"label": "Review", "route": f"{LESSONS_ROUTE}?needs_confirmation=true"},
        )
    ]


def _pc12(problem: Problem) -> list[CheckItem]:
    """PC-12: the room-size rule is on but sizes are missing."""
    if not problem.settings.h12:
        return []

    sized = {klass.id for klass in problem.classes if klass.size is not None}
    unknown = {
        card.lesson
        for card in problem.cards
        if any(audience.class_id not in sized for audience in card.audiences)
    }
    if not unknown:
        return []
    return [
        CheckItem(
            "PC-12",
            WARNING,
            f"Room size is not checked for {len(unknown)} lessons because a size is missing.",
            {"label": "Open the classes", "route": "/app/data/classes"},
        )
    ]


def _pc13(problem: Problem) -> list[CheckItem]:
    """PC-13: lessons with nobody to teach them."""
    without = {card.lesson for card in problem.cards if not card.teachers}
    if not without:
        return []
    return [
        CheckItem(
            "PC-13",
            INFO,
            f"{len(without)} lessons have no teacher.",
            {"label": "Open the lessons", "route": LESSONS_ROUTE},
        )
    ]


# --- counting and naming helpers ---------------------------------------


def _read_grid(problem: Problem) -> _Grid:
    """The grid in the shape the checks read it, names included."""
    return _Grid(
        days=tuple(day.id for day in problem.days if day.active),
        periods=tuple(period.id for period in problem.periods),
        block_starts=frozenset(period.id for period in problem.periods if period.starts_block),
        break_after=frozenset(period.id for period in problem.periods if period.break_after),
        day_names={day.id: (day.name or day.id) for day in problem.days},
    )


def _longest_block(grid: _Grid) -> int:
    """How many periods the longest unbroken run of the grid holds."""
    if not grid.periods:
        return 0

    longest = 1
    for start in grid.block_starts:
        length = 0
        period = start
        while period in grid.periods:
            length += 1
            if period in grid.break_after:
                break
            period += 1
        longest = max(longest, length)
    return longest


def _periods_needed(cards) -> int:
    """How many periods a set of cards takes up altogether."""
    return sum(card.length_periods for card in cards)


def _class_periods_needed(problem: Problem, class_id: str, week: str) -> int:
    """The periods one class is busy for, counted so groups run in parallel.

    Groups of the same division sit in different rooms at the same time, so
    their cards must not be added up. The whole-class cards are added, and
    each division contributes only its busiest group.
    """
    whole_class = 0
    by_group: dict[str, int] = defaultdict(int)
    group_division: dict[str, str] = {}

    for division in next(
        (klass.divisions for klass in problem.classes if klass.id == class_id), ()
    ):
        for group in division.groups:
            group_division[group.id] = division.id

    for card in problem.cards:
        if week not in card.weeks:
            continue
        for audience in card.audiences:
            if audience.class_id != class_id:
                continue
            if audience.group_id is None:
                whole_class += card.length_periods
            else:
                by_group[audience.group_id] += card.length_periods

    busiest_per_division: dict[str, int] = defaultdict(int)
    for group_id, periods in by_group.items():
        division = group_division.get(group_id, group_id)
        busiest_per_division[division] = max(busiest_per_division[division], periods)

    return whole_class + sum(busiest_per_division.values())


def _time_off_by_owner(problem: Problem, owner: str) -> dict[str, tuple[TimeOff, ...]]:
    """The unavailable cells of each teacher, room or class."""
    collected: dict[str, list[TimeOff]] = defaultdict(list)
    for entry in problem.time_off:
        if entry.entity_type == owner and not entry.preferred:
            collected[entry.entity_id].append(entry)
    return {key: tuple(value) for key, value in collected.items()}


def _blocked_cells(entries: tuple[TimeOff, ...], grid: _Grid) -> int:
    """How many of the week's cells these time-off entries cover."""
    blocked: set[tuple[str, int]] = set()
    for entry in entries:
        if entry.day not in grid.days:
            continue
        # An entry with no period blocks the whole day.
        periods = grid.periods if entry.period is None else (entry.period,)
        blocked.update((entry.day, period) for period in periods if period in grid.periods)
    return len(blocked)


def _why_no_slot(problem: Problem, card: Card, grid: _Grid) -> str:
    """The filter that took away this card's last option, in plain words."""
    if card.length_periods > 1 and not grid.block_starts:
        return f"no block of {card.length_periods} periods"

    # A lock is named first, because it is the one reason the committee can
    # undo with a single click on the card.
    if card.lock_day is not None:
        return "the card is locked in a slot that is not allowed"

    if card.fixed_day is not None:
        away = _time_off_by_owner(problem, "teacher")
        for teacher in problem.teachers:
            if teacher.id not in card.teachers:
                continue
            entries = away.get(teacher.id, ())
            for period in covered_periods(card, card.fixed_period or 0):
                if any(
                    entry.day == card.fixed_day and (entry.period is None or entry.period == period)
                    for entry in entries
                ):
                    return f"the fixed slot is during {_teacher_name(teacher)}'s time off"
        return "the fixed slot is not a slot this lesson may use"

    if card.room_group is not None:
        group = next(
            (one for one in problem.room_groups if one.id == card.room_group),
            None,
        )
        return f"no room of {_group_name(group)} is free of time off"

    if card.exact_room is not None:
        room = next((one for one in problem.rooms if one.id == card.exact_room), None)
        return f"{_room_name(room)} is not free of time off"

    return "its teachers are never available at the same time"


def _one_card_per_lesson(problem: Problem) -> list[Card]:
    """One card of each lesson, so a lesson is reported once, not per card."""
    seen: set[str] = set()
    chosen: list[Card] = []
    for card in problem.cards:
        key = card.lesson or card.id
        if key in seen:
            continue
        seen.add(key)
        chosen.append(card)
    return chosen


def _share_someone(one: Card, two: Card) -> bool:
    """Do two cards need the same teacher, class or exact room?"""
    if set(one.teachers) & set(two.teachers):
        return True
    if one.exact_room is not None and one.exact_room == two.exact_room:
        return True
    return bool(
        {audience.class_id for audience in one.audiences}
        & {audience.class_id for audience in two.audiences}
    )


def _audience_key(card: Card) -> tuple:
    """The classes and groups of a card, in a shape that can be a dict key."""
    return tuple(sorted((one.class_id, one.group_id or "") for one in card.audiences))


def _course(card: Card) -> str:
    return card.course_code or card.course


def _teacher_name(teacher) -> str:
    return teacher.name or teacher.printed_as or teacher.id


def _room_name(room) -> str:
    if room is None:
        return "The room"
    return room.name or room.id


def _group_name(group) -> str:
    if group is None:
        return "These"
    return group.name or group.id


def _audience(problem: Problem, card: Card) -> str:
    """ "CSE1-S1 1A", or several of those joined with a comma."""
    names = {klass.id: klass.name for klass in problem.classes}
    group_names = {
        group.id: group.name
        for klass in problem.classes
        for division in klass.divisions
        for group in division.groups
    }

    parts = []
    for audience in card.audiences:
        label = names.get(audience.class_id, audience.class_id)
        if audience.group_id:
            label = f"{label} {group_names.get(audience.group_id, audience.group_id)}"
        parts.append(label)
    return ", ".join(parts) if parts else "no class"


def _card_label(problem: Problem, card: Card) -> str:
    return f"{_course(card)} for {_audience(problem, card)}"


def _lesson_fix(card: Card) -> dict[str, str]:
    """A Fix button that opens the lesson this card belongs to."""
    if card.lesson is None:
        return {"label": "Open the lessons", "route": LESSONS_ROUTE}
    return {"label": "Open the lesson", "route": f"{LESSONS_ROUTE}?lesson={card.lesson}"}
