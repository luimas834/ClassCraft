
"""Explain why a timetable cannot be generated.

Domain-filtered restrictions are diagnosed separately. The remaining hard
rules are tracked with CP-SAT assumptions so conflicting rules can be found.
"""

from dataclasses import dataclass

from ortools.sat.python import cp_model

from solver.domains import build_domains
from solver.hard import add_hard_rules
from solver.model import build_variables
from solver.problem import Problem, Settings

RULE_DESCRIPTIONS = {
    "H1": "Every lesson must be scheduled exactly once.",
    "H3": "A teacher cannot teach two lessons at the same time.",
    "H4": "A room cannot host two lessons at the same time.",
    "H5": "A student group cannot attend two lessons at the same time.",
    "H9": "The same course cannot be held twice on the same day for the same audience.",
}


@dataclass(frozen=True)
class ExplanationResult:
    """A structured explanation of an infeasible scheduling problem."""

    status: str
    conflict_rules: tuple[str, ...] = ()
    domain_empty_cards: tuple[str, ...] = ()
    message: str = ""
    is_minimal: bool = False


def explain_infeasibility(
    problem: Problem,
    settings: Settings | None = None,
    time_limit: float = 10.0,
    minimize: bool = True,
) -> ExplanationResult:
    """Find a sufficient conflict set among the tracked hard rules."""
    rules = problem.settings if settings is None else settings
    domains = build_domains(problem, rules)

    empty_cards = tuple(
        card.id for card in problem.cards if not domains.get(card.id)
    )

    if empty_cards:
        return ExplanationResult(
            status="domain_infeasible",
            domain_empty_cards=empty_cards,
            message=(
                "Some lessons have no legal placement after applying "
                "the scheduling restrictions."
            ),
        )

    active_rules = ["H1", "H3", "H4", "H5"]
    if rules.h9:
        active_rules.append("H9")

    model, assumptions = _build_assumption_model(
        problem,
        rules,
        domains,
        active_rules,
    )

    solver = _new_solver(time_limit)
    status = solver.solve(model)

    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return ExplanationResult(
            status="feasible",
            message="The tracked hard rules do not make this problem infeasible.",
        )

    if status != cp_model.INFEASIBLE:
        return ExplanationResult(
            status="unknown",
            message=(
                "The solver could not determine whether the problem "
                "is infeasible within the time limit."
            ),
        )

    index_to_rule = {
        literal.index: name for name, literal in assumptions.items()
    }

    core = []
    for literal_index in solver.sufficient_assumptions_for_infeasibility():
        variable_index = (
            literal_index if literal_index >= 0 else -literal_index - 1
        )
        rule = index_to_rule.get(variable_index)
        if rule is not None and rule not in core:
            core.append(rule)

    if not core:
        return ExplanationResult(
            status="infeasible",
            message=(
                "The model is infeasible, but CP-SAT did not identify "
                "a conflict among the tracked hard rules."
            ),
        )

    is_minimal = False
    if minimize:
        core, is_minimal = _minimize_core(
            problem,
            rules,
            domains,
            core,
            time_limit,
        )

    descriptions = [
        RULE_DESCRIPTIONS[rule]
        for rule in core
        if rule in RULE_DESCRIPTIONS
    ]
    message = "The following hard rules conflict: " + " ".join(descriptions)

    return ExplanationResult(
        status="infeasible",
        conflict_rules=tuple(core),
        message=message,
        is_minimal=is_minimal,
    )


def _build_assumption_model(
    problem: Problem,
    settings: Settings,
    domains: dict,
    selected_rules: list[str],
):
    """Build a fresh model with only the selected rules enabled."""
    model = cp_model.CpModel()
    variables = build_variables(model, domains)

    assumptions = {
        rule: model.new_bool_var(f"assume_{rule.lower()}")
        for rule in selected_rules
    }

    add_hard_rules(
        model,
        variables,
        problem,
        settings,
        assumptions=assumptions,
    )
    model.add_assumptions(list(assumptions.values()))

    return model, assumptions


def _new_solver(time_limit: float) -> cp_model.CpSolver:
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = max(0.1, time_limit)
    solver.parameters.num_workers = 1
    solver.parameters.random_seed = 1
    return solver


def _is_infeasible(
    problem: Problem,
    settings: Settings,
    domains: dict,
    selected_rules: list[str],
    time_limit: float,
) -> bool | None:
    """Return True/False, or None when the solver cannot decide."""
    model, _ = _build_assumption_model(
        problem,
        settings,
        domains,
        selected_rules,
    )
    status = _new_solver(time_limit).solve(model)

    if status == cp_model.INFEASIBLE:
        return True
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return False
    return None


def _minimize_core(
    problem: Problem,
    settings: Settings,
    domains: dict,
    core: list[str],
    time_limit: float,
) -> tuple[list[str], bool]:
    """Remove rules while infeasibility is still proven.

    The result is deletion-minimal only if every removal attempt was decided.
    It is not necessarily the globally smallest possible conflict set.
    """
    result = list(core)
    all_attempts_decided = True

    for rule in list(result):
        candidate = [item for item in result if item != rule]
        if not candidate:
            continue

        still_infeasible = _is_infeasible(
            problem,
            settings,
            domains,
            candidate,
            time_limit,
        )

        if still_infeasible is True:
            result = candidate
        elif still_infeasible is None:
            all_attempts_decided = False

    return result, all_attempts_decided
