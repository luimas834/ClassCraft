"""Build the model, let CP-SAT search for a routine, and check what comes back.

Whatever the solver returns is handed to the independent validator before it
leaves this module, so a mistake in the model cannot travel into the database.
"""

import threading
from collections.abc import Callable
from dataclasses import dataclass

from ortools.sat.python import cp_model

from solver.domains import build_domains
from solver.hard import add_hard_rules
from solver.model import Variables, build_variables
from solver.problem import Placement, Problem, Settings
from solver.validator import validate

# How often the watcher thread asks whether the search should stop.
STOP_CHECK_SECONDS = 2.0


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


class _Progress(cp_model.CpSolverSolutionCallback):
    """Reports every better routine while the search is still running."""

    def __init__(self, report: Callable[[dict], None]) -> None:
        super().__init__()
        self._report = report
        self.solutions = 0

    def on_solution_callback(self) -> None:
        self.solutions += 1
        self._report(
            {
                "phase": "searching",
                "solutions": self.solutions,
                "elapsed": round(self.wall_time, 1),
            }
        )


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
) -> SolveResult:
    """Search for a routine that keeps every hard rule that is switched on.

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

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_workers = workers
    # A fixed seed makes the same problem give the same answer every run.
    solver.parameters.random_seed = 1
    solver.parameters.log_search_progress = False

    watcher = _StopWatcher(solver, should_stop)
    with watcher:
        if on_progress is None:
            status = solver.solve(model)
        else:
            status = solver.solve(model, _Progress(on_progress))

    # Read after the block, because leaving it waits for the watcher thread to
    # finish, so the answer cannot change underneath us.
    stopped_by = watcher.mode

    outcome = _OUTCOMES.get(status, "no_solution")
    if outcome in _NOTHING_FOUND:
        return SolveResult(outcome, (), solver.wall_time, stopped_by)

    placements = _read_placements(solver, variables, problem)
    _refuse_a_broken_routine(problem, placements, rules)
    return SolveResult(outcome, placements, solver.wall_time, stopped_by)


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
