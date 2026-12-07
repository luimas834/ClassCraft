"""The preferences a routine may break, and what each break costs.

A hard rule decides whether a routine is allowed at all. A preference only
decides how pleasant it is: every break costs penalty points, the points are
multiplied by the weight the committee gave that preference, and the solver
looks for the allowed routine with the fewest points in total.

A preference whose weight is zero is left out of the model altogether, which
is what "switched off" means here. Preferences are counted for classes of kind
`regular` only; a class that stands for an elective or a service course has no
timetable of its own to keep tidy.

`validator.score` counts the same four penalties again with plain loops. The
two numbers must agree, and `solve.py` refuses a routine where they do not.
"""

from collections import defaultdict
from dataclasses import dataclass, field

from ortools.sat.python import cp_model

from solver.domains import covered_periods
from solver.model import Variables
from solver.problem import Period, Problem, Settings, TimeOff

# The four preferences, in the order the Rules screen lists them.
CODES = ("S1", "S2", "S3", "S4")


@dataclass(frozen=True)
class Preferences:
    """The penalty of each preference that is switched on, as an expression.

    `penalties` holds one expression per code; its value after the search is
    how many times that preference was broken. `weights` holds the weight each
    one was given, so the caller can report the breakdown the screen shows.
    """

    penalties: dict[str, cp_model.LinearExpr] = field(default_factory=dict)
    weights: dict[str, int] = field(default_factory=dict)

    def total(self) -> cp_model.LinearExpr:
        """The weighted sum the solver minimises."""
        if not self.penalties:
            return cp_model.LinearExpr.sum([])
        return cp_model.LinearExpr.sum(
            [self.weights[code] * self.penalties[code] for code in self.penalties]
        )

    def is_empty(self) -> bool:
        """True when no preference is switched on, so there is nothing to improve."""
        return not self.penalties


def weights_of(settings: Settings) -> dict[str, int]:
    """The weight of each preference, by code. Zero means switched off."""
    return {
        "S1": settings.s1_weight,
        "S2": settings.s2_weight,
        "S3": settings.s3_weight,
        "S4": settings.s4_weight,
    }


def add_preferences(
    model: cp_model.CpModel,
    variables: Variables,
    problem: Problem,
    settings: Settings | None = None,
) -> Preferences:
    """Add the variables of every preference with a weight above zero."""
    rules = problem.settings if settings is None else settings
    weights = weights_of(rules)

    penalties: dict[str, cp_model.LinearExpr] = {}
    kept: dict[str, int] = {}

    # S1 and S3 both read "is this class busy in this period?", so the
    # booleans that answer it are built once and shared.
    busy = _busy_by_class(model, variables, problem) if weights["S1"] or weights["S3"] else {}

    if weights["S1"]:
        penalties["S1"] = _idle_gaps(model, problem, busy)
        kept["S1"] = weights["S1"]
    if weights["S2"]:
        penalties["S2"] = _away_from_preferred_times(variables, problem)
        kept["S2"] = weights["S2"]
    if weights["S3"]:
        penalties["S3"] = _uneven_days(model, problem, busy)
        kept["S3"] = weights["S3"]
    if weights["S4"]:
        penalties["S4"] = _too_long_in_a_row(model, variables, problem, rules.max_consecutive)
        kept["S4"] = weights["S4"]

    return Preferences(penalties=penalties, weights=kept)


# --- S1 and S3: what a class is doing in each period -----------------------


def _busy_by_class(
    model: cp_model.CpModel,
    variables: Variables,
    problem: Problem,
) -> dict[tuple[str, str, str, int], cp_model.IntVar]:
    """One Boolean per class, week, day and period: is the class in a lesson?

    A class counts as busy when any of its cards covers the period, whether
    that card is for the whole class or for one of its groups.
    """
    covering = _covering_literals(variables, problem)

    busy: dict[tuple[str, str, str, int], cp_model.IntVar] = {}
    for key, literals in covering.items():
        class_id, week, day, period = key
        flag = model.new_bool_var(f"busy[{class_id},{week},{day},{period}]")
        # Busy as soon as one card covers the period, and not busy when none
        # does. Together these pin the flag to the routine.
        for literal in literals:
            model.add(flag >= literal)
        model.add(flag <= sum(literals))
        busy[key] = flag
    return busy


def _covering_literals(
    variables: Variables,
    problem: Problem,
) -> dict[tuple[str, str, str, int], list[cp_model.IntVar]]:
    """The starts that would put a regular class in a lesson in a given period."""
    regular = {item.id for item in problem.classes if item.kind == "regular"}

    covering: dict[tuple[str, str, str, int], list[cp_model.IntVar]] = defaultdict(list)
    for card in problem.cards:
        classes = {audience.class_id for audience in card.audiences} & regular
        if not classes:
            continue
        for day, start in variables.starts[card.id]:
            slot = variables.y[(card.id, day, start)]
            for week in card.weeks:
                for period in covered_periods(card, start):
                    for class_id in classes:
                        covering[(class_id, week, day, period)].append(slot)
    return covering


def _idle_gaps(
    model: cp_model.CpModel,
    problem: Problem,
    busy: dict[tuple[str, str, str, int], cp_model.IntVar],
) -> cp_model.LinearExpr:
    """S1: a free period with a lesson before it and a lesson after it, same day."""
    order = _period_order(problem)

    gaps: list[cp_model.IntVar] = []
    for class_id in _regular_class_ids(problem):
        for week in problem.weeks:
            for day in _active_day_ids(problem):
                gaps += _gaps_of_one_day(model, busy, order, class_id, week, day)
    return cp_model.LinearExpr.sum(gaps)


def _gaps_of_one_day(
    model: cp_model.CpModel,
    busy: dict[tuple[str, str, str, int], cp_model.IntVar],
    order: tuple[int, ...],
    class_id: str,
    week: str,
    day: str,
) -> list[cp_model.IntVar]:
    """One gap variable per period that could be an idle hole in this day."""
    flags = [busy.get((class_id, week, day, period)) for period in order]

    found: list[cp_model.IntVar] = []
    for index, period in enumerate(order):
        earlier = [flag for flag in flags[:index] if flag is not None]
        later = [flag for flag in flags[index + 1 :] if flag is not None]
        # With no lesson possible on one side there can be no hole here.
        if not earlier or not later:
            continue

        before = _any_of(model, earlier, f"before[{class_id},{week},{day},{period}]")
        after = _any_of(model, later, f"after[{class_id},{week},{day},{period}]")
        here = flags[index]

        gap = model.new_bool_var(f"gap[{class_id},{week},{day},{period}]")
        # One short of the three conditions "busy before", "busy after" and
        # "free here" means no gap; all three together force the variable up.
        if here is None:
            model.add(gap >= before + after - 1)
        else:
            model.add(gap >= before + after - here - 1)
        found.append(gap)
    return found


def _any_of(
    model: cp_model.CpModel,
    flags: list[cp_model.IntVar],
    name: str,
) -> cp_model.IntVar:
    """A Boolean that is true when at least one of the given Booleans is."""
    if len(flags) == 1:
        return flags[0]
    combined = model.new_bool_var(name)
    model.add_max_equality(combined, flags)
    return combined


def _uneven_days(
    model: cp_model.CpModel,
    problem: Problem,
    busy: dict[tuple[str, str, str, int], cp_model.IntVar],
) -> cp_model.LinearExpr:
    """S3: the busiest day of a class minus its quietest day, added up."""
    order = _period_order(problem)
    days = _active_day_ids(problem)
    if len(days) < 2:
        return cp_model.LinearExpr.sum([])

    spreads: list[cp_model.IntVar] = []
    for class_id in _regular_class_ids(problem):
        loads = [_load_of_one_day(model, busy, order, problem.weeks, class_id, day) for day in days]
        ceiling = len(order)
        most = model.new_int_var(0, ceiling, f"busiest[{class_id}]")
        fewest = model.new_int_var(0, ceiling, f"quietest[{class_id}]")
        model.add_max_equality(most, loads)
        model.add_min_equality(fewest, loads)

        spread = model.new_int_var(0, ceiling, f"spread[{class_id}]")
        model.add(spread == most - fewest)
        spreads.append(spread)
    return cp_model.LinearExpr.sum(spreads)


def _load_of_one_day(
    model: cp_model.CpModel,
    busy: dict[tuple[str, str, str, int], cp_model.IntVar],
    order: tuple[int, ...],
    weeks: tuple[str, ...],
    class_id: str,
    day: str,
) -> cp_model.LinearExpr:
    """How many periods of this day the class is in a lesson, in either week."""
    counted: list[cp_model.IntVar] = []
    for period in order:
        flags = [
            busy[(class_id, week, day, period)]
            for week in weeks
            if (class_id, week, day, period) in busy
        ]
        if not flags:
            continue
        # A period taught in week A only still fills that period of the day.
        counted.append(_any_of(model, flags, f"used[{class_id},{day},{period}]"))
    return cp_model.LinearExpr.sum(counted)


# --- S2: teachers and the times they asked for -----------------------------


def _away_from_preferred_times(
    variables: Variables,
    problem: Problem,
) -> cp_model.LinearExpr:
    """S2: every period taught outside a teacher's preferred slots costs one."""
    wanted = _preferred_slots(problem)
    if not wanted:
        return cp_model.LinearExpr.sum([])

    terms: list[cp_model.LinearExpr] = []
    for card in problem.cards:
        asked = [teacher for teacher in card.teachers if teacher in wanted]
        if not asked:
            continue
        for day, start in variables.starts[card.id]:
            cost = _cost_of_one_start(wanted, asked, card, day, start)
            if cost:
                terms.append(cost * variables.y[(card.id, day, start)])
    return cp_model.LinearExpr.sum(terms)


def _cost_of_one_start(
    wanted: dict[str, tuple[TimeOff, ...]],
    asked: list[str],
    card,
    day: str,
    start: int,
) -> int:
    """How many teacher-and-period pairs of this start sit outside a wish."""
    cost = 0
    for teacher in asked:
        entries = wanted[teacher]
        for period in covered_periods(card, start):
            if not any(_covers_slot(entry, day, period, card.weeks) for entry in entries):
                cost += 1
    return cost


def _preferred_slots(problem: Problem) -> dict[str, tuple[TimeOff, ...]]:
    """The slots each teacher asked for. A teacher who asked for none is left out."""
    collected: dict[str, list[TimeOff]] = defaultdict(list)
    for entry in problem.time_off:
        if entry.entity_type == "teacher" and entry.preferred:
            collected[entry.entity_id].append(entry)
    return {key: tuple(value) for key, value in collected.items()}


def _covers_slot(entry: TimeOff, day: str, period: int, weeks: tuple[str, ...]) -> bool:
    """Does an entry speak about this slot? One with no period means the whole day."""
    if entry.day != day:
        return False
    if entry.period is not None and entry.period != period:
        return False
    return entry.week is None or entry.week in weeks


# --- S4: teaching for too long without a break -----------------------------


def _too_long_in_a_row(
    model: cp_model.CpModel,
    variables: Variables,
    problem: Problem,
    max_consecutive: int,
) -> cp_model.LinearExpr:
    """S4: teaching every period of a run longer than the limit costs one."""
    windows = consecutive_windows(problem.periods, max_consecutive)
    if not windows:
        return cp_model.LinearExpr.sum([])

    teaching = _teaching_literals(variables, problem)

    found: list[cp_model.IntVar] = []
    for teacher in sorted({key[0] for key in teaching}):
        for week in problem.weeks:
            for day in _active_day_ids(problem):
                for window in windows:
                    by_period = [
                        teaching.get((teacher, week, day, period), ()) for period in window
                    ]
                    # A period this teacher could never be busy in makes the
                    # whole run impossible to teach, so it costs nothing.
                    if any(not literals for literals in by_period):
                        continue
                    # H3 keeps each period's sum at zero or one, so the run is
                    # "all taught" exactly when they add up to its length.
                    busy_here = [literal for literals in by_period for literal in literals]
                    over = model.new_int_var(
                        0, len(window), f"run[{teacher},{week},{day},{window[0]}]"
                    )
                    model.add(over >= sum(busy_here) - max_consecutive)
                    found.append(over)
    return cp_model.LinearExpr.sum(found)


def _teaching_literals(
    variables: Variables,
    problem: Problem,
) -> dict[tuple[str, str, str, int], list[cp_model.IntVar]]:
    """The starts that would have a teacher in a lesson in a given period."""
    teaching: dict[tuple[str, str, str, int], list[cp_model.IntVar]] = defaultdict(list)
    for card in problem.cards:
        for day, start in variables.starts[card.id]:
            slot = variables.y[(card.id, day, start)]
            for week in card.weeks:
                for period in covered_periods(card, start):
                    for teacher in card.teachers:
                        teaching[(teacher, week, day, period)].append(slot)
    return teaching


def consecutive_windows(
    periods: tuple[Period, ...],
    max_consecutive: int,
) -> tuple[tuple[int, ...], ...]:
    """Every run of `max_consecutive + 1` periods that no break interrupts.

    A break after the last period of a run does not interrupt it: the teacher
    has already taught the whole run by then. A break anywhere earlier does,
    and such a run is not counted at all.
    """
    if max_consecutive < 1:
        return ()
    length = max_consecutive + 1
    order = tuple(period.id for period in periods)
    breaks = {period.id for period in periods if period.break_after}

    windows: list[tuple[int, ...]] = []
    for index in range(len(order) - length + 1):
        window = order[index : index + length]
        if any(period in breaks for period in window[:-1]):
            continue
        windows.append(window)
    return tuple(windows)


# --- small shared readings of the problem ----------------------------------


def _period_order(problem: Problem) -> tuple[int, ...]:
    """The period numbers in the order the grid lists them."""
    return tuple(period.id for period in problem.periods)


def _active_day_ids(problem: Problem) -> tuple[str, ...]:
    """The days lessons may be placed on, in order."""
    return tuple(day.id for day in problem.days if day.active)


def _regular_class_ids(problem: Problem) -> tuple[str, ...]:
    """The classes whose comfort the preferences speak about."""
    return tuple(item.id for item in problem.classes if item.kind == "regular")
