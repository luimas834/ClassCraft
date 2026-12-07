"""Build the model, let CP-SAT search for a routine, and check what comes back.

Whatever the solver returns is handed to the independent validator before it
leaves this module, so a mistake in the model cannot travel into the database.
"""

import threading
from collections.abc import Callable
from dataclasses import dataclass, field

from ortools.sat.python import cp_model

from solver.domains import build_domains
from solver.hard import add_hard_rules
from solver.model import Variables, build_variables
from solver.problem import Placement, Problem, Settings
from solver.soft import Preferences, add_preferences
from solver.validator import Score, score, validate

# How often the watcher thread asks whether the search should stop.
STOP_CHECK_SECONDS = 2.0

# Improving a routine is only worth starting when this much time is left.
# Below it the search would end before it found anything better.
MIN_IMPROVE_SECONDS = 2.0


class SolverBug(Exception):
    """The solver returned a routine that breaks a hard rule.

    This cannot happen while the model and the validator agree. When it does,
    the model is wrong, and the routine must not be saved or shown to anybody.
    """


@dataclass(frozen=True)
class SolveResult:
    """What one run produced: how it ended, the routine, and how long it took."""

    outcome: str
    placements: tuple[Placement, ...]
    wall_time: float
    # "keep" or "discard" when somebody asked the search to stop early, so the
    # caller knows the time limit was not what ended it.
    stopped_by: str | None = None
    # The weighted preference penalty of the routine, and where it came from.
    # Both stay empty when no preference was switched on.
    score: int | None = None
    score_detail: dict[str, dict[str, int]] = field(default_factory=dict)


class _Progress(cp_model.CpSolverSolutionCallback):
    """Reports every better routine while the search is still running.

    In the improving phase the routine already works, so the number worth
    showing is the score: it falls as the search finds nicer arrangements.
    """

    def __init__(self, report: Callable[[dict], None], phase: str = "searching") -> None:
        super().__init__()
        self._report = report
        self._phase = phase
        self.solutions = 0

    def on_solution_callback(self) -> None:
        self.solutions += 1
        update = {
            "phase": self._phase,
            "solutions": self.solutions,
            "elapsed": round(self.wall_time, 1),
        }
        if self._phase == "improving":
            update["score"] = int(self.objective_value)
        self._report(update)


class _StopWatcher:
    """Asks from its own thread whether the search should stop, and stops it.

    CP-SAT has no way of noticing a request that arrives while it is busy, so
    somebody has to ask on the side and call `stop_search`, which is the one
    solver method that may be used from another thread.
    """

    def __init__(
        self,
        solver: cp_model.CpSolver,
        should_stop: Callable[[], str | None] | None,
        interval: float = STOP_CHECK_SECONDS,
    ) -> None:
        self._solver = solver
        self._should_stop = should_stop
        self._interval = interval
        self._finished = threading.Event()
        self._thread = threading.Thread(target=self._watch, daemon=True)
        self.mode: str | None = None

    def __enter__(self) -> "_StopWatcher":
        if self._should_stop is not None:
            self._thread.start()
        return self

    def __exit__(self, *_details: object) -> None:
        self._finished.set()
        if self._thread.is_alive():
            self._thread.join(timeout=self._interval + 1.0)

    def _watch(self) -> None:
        while True:
            mode = self._should_stop()
            if mode is not None:
                self.mode = mode
                self._solver.stop_search()
                return
            # Returns True as soon as the search is over, so the thread does
            # not keep the process alive for another two seconds.
            if self._finished.wait(self._interval):
                return


# How CP-SAT ended the search, in the words of Part 5.5 of the roadmap.
_OUTCOMES = {
    cp_model.OPTIMAL: "optimal",
    cp_model.FEASIBLE: "feasible",
    cp_model.INFEASIBLE: "infeasible",
}

# Nothing was found: either the rules fight each other or the time ran out.
_NOTHING_FOUND = ("infeasible", "no_solution")


def solve(
    problem: Problem,
    time_limit: float = 60.0,
    workers: int = 4,
    settings: Settings | None = None,
    on_progress: Callable[[dict], None] | None = None,
    should_stop: Callable[[], str | None] | None = None,
    use_preferences: bool = True,
    seed: int = 1,
) -> SolveResult:
    """Search for a routine that keeps every hard rule that is switched on.

    The search runs in two phases. The first ignores the preferences and looks
    only for a routine that breaks no hard rule, so the committee always gets
    something usable quickly. The second spends whatever time is left making
    that routine nicer, and can be left out entirely with `use_preferences`.

    `on_progress` is called with a small dictionary every time a better
    routine is found. `should_stop` is asked every two seconds and returns
    "keep", "discard" or None; the first two end the search.
    """
    rules = problem.settings if settings is None else settings
    domains = build_domains(problem, rules)
    if any(not options for options in domains.values()):
        # A card with nothing left in its domain can never be placed, so there
        # is nothing for the solver to try.
        return SolveResult("infeasible", (), 0.0)

    model = cp_model.CpModel()
    variables = build_variables(model, domains)
    add_hard_rules(model, variables, problem, rules)

    first, _ = _search(
        model,
        variables,
        problem,
        rules,
        time_limit=time_limit,
        workers=workers,
        seed=seed,
        phase="searching",
        on_progress=on_progress,
        should_stop=should_stop,
    )
    if first.outcome in _NOTHING_FOUND:
        return first

    preferences = (
        add_preferences(model, variables, problem, rules) if use_preferences else Preferences()
    )
    if preferences.is_empty():
        # Nothing to improve, so the routine found above is the answer and the
        # feasibility phase's own verdict stands.
        return first

    improved = _improve(
        model,
        variables,
        problem,
        rules,
        preferences,
        first,
        time_limit=time_limit,
        workers=workers,
        seed=seed,
        on_progress=on_progress,
        should_stop=should_stop,
    )
    return improved


def _search(
    model: cp_model.CpModel,
    variables: Variables,
    problem: Problem,
    rules: Settings,
    time_limit: float,
    workers: int,
    seed: int,
    phase: str,
    on_progress: Callable[[dict], None] | None,
    should_stop: Callable[[], str | None] | None,
) -> tuple[SolveResult, float | None]:
    """Run CP-SAT once on the model as it stands and read what came back.

    The second item is the value the model put on its objective, or None when
    the model had none. The caller compares it with the validator's own count.
    """
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_workers = workers
    # A fixed seed makes the same problem give the same answer every run.
    solver.parameters.random_seed = seed
    solver.parameters.log_search_progress = False

    watcher = _StopWatcher(solver, should_stop)
    with watcher:
        if on_progress is None:
            status = solver.solve(model)
        else:
            status = solver.solve(model, _Progress(on_progress, phase))

    # Read after the block, because leaving it waits for the watcher thread to
    # finish, so the answer cannot change underneath us.
    stopped_by = watcher.mode

    outcome = _OUTCOMES.get(status, "no_solution")
    if outcome in _NOTHING_FOUND:
        return SolveResult(outcome, (), solver.wall_time, stopped_by), None

    placements = _read_placements(solver, variables, problem)
    _refuse_a_broken_routine(problem, placements, rules)
    objective = solver.objective_value if phase == "improving" else None
    return SolveResult(outcome, placements, solver.wall_time, stopped_by), objective


def _improve(
    model: cp_model.CpModel,
    variables: Variables,
    problem: Problem,
    rules: Settings,
    preferences: Preferences,
    first: SolveResult,
    time_limit: float,
    workers: int,
    seed: int,
    on_progress: Callable[[dict], None] | None,
    should_stop: Callable[[], str | None] | None,
) -> SolveResult:
    """Spend the remaining time looking for a nicer version of one routine."""
    measured = score(problem, list(first.placements), rules)
    # Whatever happens below, the routine already found is the floor: it is
    # valid, and its score is known.
    fallback = SolveResult(
        "feasible",
        first.placements,
        first.wall_time,
        first.stopped_by,
        measured.total,
        measured.detail,
    )

    remaining = time_limit - first.wall_time
    if first.stopped_by is not None or remaining < MIN_IMPROVE_SECONDS:
        return fallback

    _hint(model, variables, first.placements)
    model.minimize(preferences.total())

    second, objective = _search(
        model,
        variables,
        problem,
        rules,
        time_limit=remaining,
        workers=workers,
        seed=seed,
        phase="improving",
        on_progress=on_progress,
        should_stop=should_stop,
    )
    if second.outcome in _NOTHING_FOUND:
        return fallback

    better = score(problem, list(second.placements), rules)
    _refuse_a_disputed_score(better, objective)
    return SolveResult(
        second.outcome,
        second.placements,
        first.wall_time + second.wall_time,
        second.stopped_by,
        better.total,
        better.detail,
    )


def _hint(
    model: cp_model.CpModel,
    variables: Variables,
    placements: tuple[Placement, ...],
) -> None:
    """Tell the solver where the cards already sit, so it starts from there.

    A hint is only a suggestion; CP-SAT is free to ignore it. Giving it the
    routine of the first phase means the improving phase almost always has a
    valid answer in hand from its first moment.
    """
    for placement in placements:
        if placement.room is None:
            continue
        key = (placement.card_id, placement.day, placement.start_period, placement.room)
        variable = variables.x.get(key)
        if variable is not None:
            model.add_hint(variable, 1)


def _read_placements(
    solver: cp_model.CpSolver,
    variables: Variables,
    problem: Problem,
) -> tuple[Placement, ...]:
    """Turn the answers of the solver into one placement per card."""
    rooms = {
        (card_id, day, period): room
        for (card_id, day, period, room), variable in variables.x.items()
        if solver.boolean_value(variable)
    }

    placements: list[Placement] = []
    for card in problem.cards:
        for day, period in variables.starts[card.id]:
            if not solver.boolean_value(variables.y[(card.id, day, period)]):
                continue
            placements.append(
                Placement(
                    card_id=card.id,
                    day=day,
                    start_period=period,
                    room=rooms.get((card.id, day, period)),
                )
            )
            break
    return tuple(placements)


def _refuse_a_broken_routine(
    problem: Problem,
    placements: tuple[Placement, ...],
    settings: Settings,
) -> None:
    """Ask the independent validator whether the routine keeps every rule."""
    broken = validate(problem, list(placements), settings)
    if not broken:
        return
    raise SolverBug(
        f"The solver returned a routine with {len(broken)} broken rules. "
        f"The first one is {broken[0].rule}: {broken[0].text}"
    )


def _refuse_a_disputed_score(measured: Score, objective: float | None) -> None:
    """The model and the validator must put the same price on one routine.

    They count the preferences in completely different ways: the model with
    CP-SAT variables, the validator with plain loops. Agreement is the only
    evidence that either of them is right, so a difference is treated as a
    mistake in the model and stops the routine from being saved.
    """
    if objective is None:
        return
    if round(objective) == measured.total:
        return
    raise SolverBug(
        f"The model scored the routine {round(objective)} but the validator "
        f"scored it {measured.total}. The breakdown was {measured.detail}."
    )
