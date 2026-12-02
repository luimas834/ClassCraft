"""Build the model, let CP-SAT search for a routine, and check what comes back.

Whatever the solver returns is handed to the independent validator before it
leaves this module, so a mistake in the model cannot travel into the database.
"""

from dataclasses import dataclass, replace

from ortools.sat.python import cp_model

from solver.domains import build_domains
from solver.hard import add_hard_rules
from solver.model import Variables, build_variables
from solver.problem import Placement, Problem, Settings
from solver.validator import validate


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


# How CP-SAT ended the search, in the words of Part 5.5 of the roadmap.
_OUTCOMES = {
    cp_model.OPTIMAL: "optimal",
    cp_model.FEASIBLE: "feasible",
    cp_model.INFEASIBLE: "infeasible",
}

# Nothing was found: either the rules fight each other or the time ran out.
_NOTHING_FOUND = ("infeasible", "no_solution")


def solve(problem: Problem, time_limit: float = 60.0, workers: int = 4) -> SolveResult:
    """Search for a routine that keeps every hard rule."""
    domains = build_domains(problem)
    if any(not options for options in domains.values()):
        # A card with nothing left in its domain can never be placed, so there
        # is nothing for the solver to try.
        return SolveResult("infeasible", (), 0.0)

    model = cp_model.CpModel()
    variables = build_variables(model, domains)
    add_hard_rules(model, variables, problem)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_workers = workers
    # A fixed seed makes the same problem give the same answer every run.
    solver.parameters.random_seed = 1
    solver.parameters.log_search_progress = False
    status = solver.solve(model)

    outcome = _OUTCOMES.get(status, "no_solution")
    if outcome in _NOTHING_FOUND:
        return SolveResult(outcome, (), solver.wall_time)

    placements = _read_placements(solver, variables, problem)
    _refuse_a_broken_routine(problem, placements)
    return SolveResult(outcome, placements, solver.wall_time)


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


def _refuse_a_broken_routine(problem: Problem, placements: tuple[Placement, ...]) -> None:
    """Ask the independent validator whether the routine keeps every rule."""
    broken = validate(problem, list(placements), _rules_in_the_model(problem.settings))
    if not broken:
        return
    raise SolverBug(
        f"The solver returned a routine with {len(broken)} broken rules. "
        f"The first one is {broken[0].rule}: {broken[0].text}"
    )


def _rules_in_the_model(settings: Settings) -> Settings:
    """The switchable rules the model keeps today.

    H8 (teacher availability) and H9 (one course a day) arrive with IT-11. Until
    then the model does not promise them, so the validator must not look for
    them either.
    """
    return replace(settings, h8=False, h9=False)
