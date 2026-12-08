"""Measure the solver and print one line per thing measured.

Run it with `make benchmark` from the repository root. The lines it prints
belong in `doc/benchmarks.md`, together with a description of the machine they
were measured on.

Four kinds of line come out:

* one per test instance with the hard rules only, which is the time the
  committee waits before it has a routine at all;
* one for the full data with the preferences switched on, which is the score
  a thirty-second run reaches;
* one for five runs of the full data with different random seeds, so a single
  lucky or unlucky run cannot be mistaken for the normal case;
* one for the whole path the application really takes, from the database
  through the job runner and back into it.
"""

import os
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter

# Two workers, so the numbers can be compared with the checks on GitHub.
WORKERS = 2

# Part 5.10 gives the preferences the whole of a run; thirty seconds is what
# the Generate screen offers by default.
PREFERENCE_SECONDS = 30.0

# How many times the full data is solved with a different seed.
SEED_RUNS = 5


@dataclass(frozen=True)
class Measurement:
    """What one run of one instance tells us."""

    name: str
    cards: int
    variables: int
    constraints: int
    build_time: float
    solve_time: float
    outcome: str
    violations: int

    def line(self) -> str:
        """The one line this instance prints."""
        return (
            f"{self.name}: {self.cards} cards, {self.variables} variables, "
            f"{self.constraints} constraints, build {self.build_time:.2f} s, "
            f"solve {self.solve_time:.2f} s, {self.outcome}, "
            f"{self.violations} violations"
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
        ("IUT", _iut_data(backend), 60.0),
    )


def _iut_data(backend: Path) -> Path:
    """The full data of the department."""
    return backend / "app" / "seed_data" / "iut_cse.json"


def _model_size(problem) -> tuple[int, int, float]:
    """How big the model is, and how long it took to write it down.

    The model is built here only to measure it; `solve` builds its own.
    """
    from ortools.sat.python import cp_model

    from solver.domains import build_domains
    from solver.hard import add_hard_rules
    from solver.model import build_variables

    started = perf_counter()
    model = cp_model.CpModel()
    variables = build_variables(model, build_domains(problem))
    add_hard_rules(model, variables, problem)
    build_time = perf_counter() - started

    return (
        len(variables.x) + len(variables.y),
        len(model.proto.constraints),
        build_time,
    )


def _measure(name: str, path: Path, time_limit: float) -> Measurement:
    """Time the building of the model, then solve the instance and check it."""
    from solver.loader_json import load_problem
    from solver.solve import solve
    from solver.validator import validate

    problem, _ = load_problem(path)
    variables, constraints, build_time = _model_size(problem)

    # The preferences are left out: this line is about how long the committee
    # waits for a routine, not about how nice the routine is.
    result = solve(problem, time_limit=time_limit, workers=WORKERS, use_preferences=False)
    broken = validate(problem, list(result.placements), problem.settings)

    return Measurement(
        name=name,
        cards=len(problem.cards),
        variables=variables,
        constraints=constraints,
        build_time=build_time,
        solve_time=result.wall_time,
        outcome=result.outcome.upper(),
        violations=len(broken),
    )


def _measure_preferences(backend: Path) -> str:
    """Solve the full data with the preferences on and report the score."""
    from solver.loader_json import load_problem
    from solver.solve import solve
    from solver.validator import score, validate

    problem, current = load_problem(_iut_data(backend))
    before = score(problem, current, problem.settings)

    result = solve(problem, time_limit=PREFERENCE_SECONDS, workers=WORKERS)
    broken = validate(problem, list(result.placements), problem.settings)

    parts = " ".join(
        f"{code}={detail['penalty']}x{detail['weight']}"
        for code, detail in sorted((result.score_detail or {}).items())
    )
    return (
        f"IUT preferences: score {result.score} after {PREFERENCE_SECONDS:.0f} s "
        f"({parts}), {result.outcome.upper()}, {len(broken)} violations, "
        f"current routine scores {before.total}"
    )


def _measure_seeds(backend: Path) -> str:
    """Solve the full data five times with different seeds, hard rules only."""
    from solver.loader_json import load_problem
    from solver.solve import solve

    problem, _ = load_problem(_iut_data(backend))

    times = []
    for seed in range(1, SEED_RUNS + 1):
        result = solve(
            problem,
            time_limit=60.0,
            workers=WORKERS,
            use_preferences=False,
            seed=seed,
        )
        times.append(result.wall_time)

    return (
        f"IUT seeds: min {min(times):.2f} s, median {statistics.median(times):.2f} s, "
        f"max {max(times):.2f} s ({SEED_RUNS} runs, hard rules only)"
    )


def _measure_through_the_database() -> str:
    """Walk the path the application takes: database, job runner, database.

    Skipped when no database is reachable, so the script still runs with
    `--no-deps` on a laptop.
    """
    from sqlalchemy import select

    from app.database import SessionLocal
    from app.models import GenerationJob, Placement, RoutineVersion, User
    from app.services.job_runner import run_job
    from app.services.problem_builder import build_problem

    db = SessionLocal()
    try:
        asked_by = db.scalars(select(User).where(User.role == "committee")).first()
        if asked_by is None:
            return "database: skipped, no committee account in this database"

        started = perf_counter()
        problem = build_problem(db)
        build_time = perf_counter() - started
        if not problem.cards:
            return "database: skipped, this database holds no cards"

        job = GenerationJob(
            kind="generate",
            status="queued",
            time_limit_seconds=int(PREFERENCE_SECONDS),
            params={"use_preferences": True},
            progress={},
            requested_by=asked_by.id,
        )
        db.add(job)
        db.commit()
        job_id = job.id
    finally:
        db.close()

    started = perf_counter()
    run_job(SessionLocal, job_id)
    ran_for = perf_counter() - started

    db = SessionLocal()
    try:
        finished = db.get(GenerationJob, job_id)
        version = (
            db.get(RoutineVersion, finished.result_version_id)
            if finished.result_version_id
            else None
        )
        count = 0
        if version is not None:
            count = len(
                db.scalars(select(Placement).where(Placement.version_id == version.id)).all()
            )
        return (
            f"database: {len(problem.cards)} cards, build_problem {build_time:.2f} s, "
            f"run_job {ran_for:.2f} s, {finished.status}/{finished.outcome}, "
            f"{count} placed, score {version.score if version else None}"
        )
    finally:
        db.close()


def main() -> int:
    """Measure everything in turn and print the lines."""
    backend = _backend_dir()
    sys.path.insert(0, str(backend))

    for name, path, time_limit in _instances(backend):
        print(_measure(name, path, time_limit).line(), flush=True)

    print(_measure_preferences(backend), flush=True)
    print(_measure_seeds(backend), flush=True)

    if os.environ.get("SKIP_DATABASE") == "1":
        print("database: skipped by SKIP_DATABASE=1", flush=True)
        return 0
    try:
        print(_measure_through_the_database(), flush=True)
    except Exception as trouble:  # noqa: BLE001 - a missing database must not fail the run
        print(f"database: skipped, {type(trouble).__name__}: {trouble}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
