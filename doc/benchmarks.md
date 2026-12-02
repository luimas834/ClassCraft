# Benchmarks

How long the solver takes on the three test instances, with the hard rules only (H1–H9, no
preferences). The numbers come from `scripts/benchmark.py`, which prints one line per instance:

```
make benchmark
```

Every run uses two workers and `random_seed = 1`, so the same machine gives the same answer twice.
`doc/benchmarks.md` is updated again after IT-38 (preferences) and IT-66 (the final measurements).

## Machine

| | |
|---|---|
| Processor | _not recorded yet_ |
| Memory | _not recorded yet_ |
| Operating system | _not recorded yet_ |
| Docker image | `code/backend/Dockerfile`, Python 3.12, OR-Tools 9.15 |
| Workers given to CP-SAT | 2 |

## Hard rules only

| Instance | Cards | Variables | Build time | Solve time | Outcome | Violations |
|---|---|---|---|---|---|---|
| `tiny.json` | 5 | 20 | — | — | — | — |
| `medium.json` | 114 | 19,500 | — | — | — | — |
| `iut_cse.json` | 307 | 49,547 | — | — | — | — |

"Variables" counts both families together: one `y` per remaining slot and one `x` per remaining
slot-and-room pair. For the IUT data that is 5,892 `y` and 43,655 `x`. Without the domain filters
the same data would need about 285,000 `x` variables, so the filters remove about six out of
every seven.

> **Gap.** A dash means the number was **not measured yet**. The machine this iteration was
> written on has neither Docker nor OR-Tools installed, so the build time, the solve time, the
> outcome and the violation count could not be taken, and a number nobody measured must not be
> written here.
>
> To fill the table: run `make benchmark`, copy each printed line into the row of its instance, and
> write the processor, memory and operating system of the machine into the table above. The expected
> shape of the IUT line is
> `IUT: 307 cards, 49547 variables, build 0.?? s, solve ?.?? s, OPTIMAL, 0 violations`.
