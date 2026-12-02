"""Measure the solver on the test instances and print one line per instance.

Run it with `make benchmark` from the repository root. The numbers it prints
belong in `doc/benchmarks.md`, together with a description of the machine they
were measured on.
"""

import sys
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter

# Two workers, so the numbers can be compared with the checks on GitHub.
WORKERS = 2


@dataclass(frozen=True)
class Measurement:
    """What one run of one instance tells us."""

    name: str
    cards: int
    variables: int
    build_time: float
    solve_time: float
    outcome: str
    violations: int

    def line(self) -> str:
        """The one line this instance prints."""
        return (
            f"{self.name}: {self.cards} cards, {self.variables} variables, "
            f"build {self.build_time:.2f} s, solve {self.solve_time:.2f} s, "
            f"{self.outcome}, {self.violations} violations"
        )


def _backend_dir() -> Path:
    """Where the `solver` package lives: in the repository, or in the container."""
    here = Path(__file__).resolve().parent
    for candidate in (here.parent / "code" / "backend", Path("/app")):
        if (candidate / "solver").is_dir():
            return candidate
    raise SystemExit("Could not find the backend folder that holds the solver package.")


def _instances(backend: Path) -> tuple[tuple[str, Path, float], ...]:
    """Each test instance with the time limit Part 5.10 of the roadmap gives it."""
    fixtures = backend / "tests" / "fixtures"
    return (
        ("tiny", fixtures / "tiny.json", 5.0),
        ("medium", fixtures / "medium.json", 10.0),
        ("IUT", backend / "app" / "seed_data" / "iut_cse.json", 60.0),
    )


def _measure(name: str, path: Path, time_limit: float) -> Measurement:
    """Time the building of the model, then solve the instance and check it."""
    from ortools.sat.python import cp_model
    from solver.domains import build_domains
    from solver.hard import add_hard_rules
    from solver.loader_json import load_problem
    from solver.model import build_variables
    from solver.solve import solve
    from solver.validator import validate

    problem, _ = load_problem(path)

    # The model is built here only to time it; `solve` builds its own.
    started = perf_counter()
    model = cp_model.CpModel()
    variables = build_variables(model, build_domains(problem))
    add_hard_rules(model, variables, problem)
    build_time = perf_counter() - started

    result = solve(problem, time_limit=time_limit, workers=WORKERS)
    broken = validate(problem, list(result.placements), problem.settings)

    return Measurement(
        name=name,
        cards=len(problem.cards),
        variables=len(variables.x) + len(variables.y),
        build_time=build_time,
        solve_time=result.wall_time,
        outcome=result.outcome.upper(),
        violations=len(broken),
    )


def main() -> int:
    """Measure every instance in turn and print the lines."""
    backend = _backend_dir()
    sys.path.insert(0, str(backend))

    for name, path, time_limit in _instances(backend):
        print(_measure(name, path, time_limit).line(), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
