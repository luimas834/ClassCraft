# Benchmarks

How long the solver takes, and how good the routines it produces are. Every number below was
measured with `scripts/benchmark.py`, which prints one line per thing it measures:

```bash
make benchmark
```

Two workers and a fixed random seed, so the same machine gives the same answer twice.

## How to read this

- **Cards** is the number of lessons-in-a-slot the solver has to place. One lesson that meets twice
  a week is two cards.
- **Variables** counts both families together: one `y` for every slot a card could still start in,
  and one `x` for every slot-and-room pair. The domain filters of Part 5.3 throw away the options
  that can never be valid, which is why the full data needs about 49,500 variables instead of about
  285,000.
- **Build** is the time to write the puzzle down. **Solve** is the time CP-SAT spends on it.
- **Outcome** `OPTIMAL` means the solver proved its answer; with the hard rules alone that means it
  proved a valid routine exists. `FEASIBLE` means it found a routine and ran out of time before it
  could prove that nothing better exists.
- **Violations** is what the independent validator found in the answer. It must always be zero: the
  validator checks the routine with plain loops and never imports OR-Tools, so a zero here is real
  evidence and not the solver agreeing with itself.
- **Score** is the total preference penalty, so **lower is better**. A score of 0 would mean no
  preference is broken anywhere.

## Machine

| | |
|---|---|
| Processor | Intel Core i5-8365U, 4 cores / 8 threads, 1.60 GHz |
| Memory | 7.1 GiB |
| Operating system | Ubuntu 26.04.1 LTS |
| Docker image | `code/backend/Dockerfile`, Python 3.12, OR-Tools 9.15 |
| Workers given to CP-SAT | 2 |
| Measured on | 2026-12-07 |

## Hard rules only

The time the committee waits before it has a usable routine. The preferences are switched off here,
because this is about whether a valid routine exists and how fast it is found.

| Instance | Cards | Variables | Constraints | Build | Solve | Outcome | Violations | Budget |
|---|---|---|---|---|---|---|---|---|
| `tiny.json` | 5 | 20 | 31 | 0.00 s | 0.01 s | OPTIMAL | 0 | 1 s |
| `medium.json` | 114 | 19,500 | 7,590 | 0.39 s | 3.84 s | OPTIMAL | 0 | 10 s |
| `iut_cse.json` | 307 | 49,547 | 21,547 | 0.88 s | 9.98 s | OPTIMAL | 0 | 60 s |

Every instance is inside the budget Part 5.10 gives it, with the full department data using about a
sixth of the minute it is allowed.

### Five seeds on the full data

One run could be lucky. Five runs with different random seeds, hard rules only:

| | Time |
|---|---|
| Fastest | 10.00 s |
| Median | 10.13 s |
| Slowest | 10.22 s |

The spread is about two per cent, which is small because the work is dominated by CP-SAT's presolve
rather than by the random part of the search.

## With the preferences

Thirty seconds on the full department data, all four preferences at their default weights
(S1 idle gaps 3, S2 preferred times 2, S3 even spread 1, S4 periods in a row 2).

| | Value |
|---|---|
| Score after 30 s | **34** |
| Outcome | FEASIBLE |
| Violations | 0 |
| S1 — idle gaps for students | 0 broken × weight 3 = 0 |
| S2 — teachers' preferred times | 0 broken × weight 2 = 0 |
| S3 — even spread over the week | 28 broken × weight 1 = 28 |
| S4 — too many periods in a row | 3 broken × weight 2 = 6 |

**The routine the department uses today scores 241.** Generating reaches 34 in thirty seconds, so
the generated routine breaks the preferences about seven times less than the hand-made one, with
both breaking no hard rule at all. The two numbers are measured by the same function
(`validator.score`) on the same data, so they can be compared directly.

Where the remaining 34 points sit is worth saying plainly: idle gaps for students and teachers'
preferred times are both down to zero, and what is left is the even spread over the week (S3), which
fights with the fixed service lessons — eighteen cards cannot move at all, so some days are always
busier than others.

`FEASIBLE` rather than `OPTIMAL` means thirty seconds was not enough to prove that no better routine
exists. That is expected and not a problem: the committee gets a valid, much improved routine, and a
longer run would only shave points off S3.

## Through the application

`scripts/benchmark.py` also measures the path the application really takes — reading the tables with
`build_problem`, running the job with `run_job`, and writing the routine back — but it needs a
database with data in it:

```bash
make seed-iut
```

On a database that holds no cards the script prints `database: skipped, this database holds no cards`
and the rest of the run is unaffected. The same path is covered by the tests in
`tests/services/test_job_runner.py`, which run it on the demo data on every push.

## What the tests hold us to

`tests/solver/test_regression.py` keeps these numbers honest. It fails if the full data stops being
solvable inside sixty seconds, if any of the 307 cards is left unplaced, if one of the 18 fixed cards
moves, if the validator finds anything broken, or if a thirty-second run with the preferences scores
worse than 34 plus a tenth. The allowance is there because a different machine or a new version of
OR-Tools will not land on exactly the same routine.

The next measurements are taken in IT-66, after the solver tuning.
