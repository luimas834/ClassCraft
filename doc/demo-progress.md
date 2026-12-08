# Demo script — progress presentation

Seven minutes, strictly timed. Slides 1–9 take 3:00, the live demo 3:30, slides 11–12 the last
0:30. The slide text is in `doc/progress-slides.md`.

**One laptop. One person clicks; the owner of each step speaks.** Nobody types a long string on
stage, and nobody debugs on stage. If a step will not work, take its fallback and keep going — the
clock does not stop for us.

## Before you start

Twenty minutes before, not five.

- [ ] The staging site runs the current tag with the IUT data (`SEED_DATA=iut`): 58 teachers,
      31 rooms, 307 weekly cards.
- [ ] A draft generated during rehearsal is kept, named **Routine v2 (rehearsal)**. This is the
      fallback for the two demo steps most likely to go wrong.
- [ ] **Check data** has been run once and shows 0 errors. The "needs confirmation" lessons are
      warnings and that is fine — say so if anyone asks.
- [ ] Browser window 1: signed in as committee, on the Dashboard, zoom 110 %.
- [ ] Browser window 2: a private window, narrowed to phone width, on the site's address `/`.
      Already loaded, so it only has to be reloaded on stage.
- [ ] `import_errors.xlsx` is on the desktop.
- [ ] The screen recording of a full rehearsal run is open in a third window, paused at 0:00.
- [ ] Phone hotspot ready, in case the hall wifi is bad.
- [ ] If the network is gone altogether: `make prod-up` on the laptop with the IUT data, and the
      demo runs against `http://localhost`.

## The seven steps

| # | Time | Who speaks | Click | Say | If it fails |
|---|---|---|---|---|---|
| 1 | 0:00–0:20 | Member C | Dashboard | "This checklist leads the committee through data, rules, generate, publish. It shows our real department: 58 teachers, 31 rooms, 307 weekly cards." | Show the slide screenshot |
| 2 | 0:20–0:50 | Member B | **Lessons** → filter Class = CSE1-S1 → open one lab lesson → **Cancel**. Then **Time off** → choose a part-time teacher | "A lesson says who teaches what to whom. This lab is for group 1A in week A, in any CSE lab. This part-time teacher comes on two days only." | Skip the lesson dialog; the Time off grid alone makes the point |
| 3 | 0:50–1:15 | Member A | **Import** → Excel workbook → **Next** → choose `import_errors.xlsx` → **Check file** | "Import checks every row before saving. Row 14 has an unknown teacher code and is refused; the valid rows could still be imported." **Do not press Import.** | Skip the step. It saves 25 seconds, which is the buffer for step 5 |
| 4 | 1:15–1:30 | Member C | **Rules** | "The nine hard rules of our feasibility study are built in and eight of them can never be switched off. Four are real choices, and the committee makes them here." | — |
| 5 | 1:30–2:30 | Member A | **Generate** → **Check data** (0 errors) → time limit **30 s** → **Generate** → watch → **Open routine** | "The solver runs in its own worker process. It writes about 49,500 yes-or-no variables, throws away the impossible options first, and finds a clash-free routine for the whole department in about ten seconds. The rest of the time it spends making it nicer." | Press **Stop**, then open **Routine v2 (rehearsal)** from Routines |
| 6 | 2:30–3:05 | Member C | View **Classes**, pick CSE5-S1 → week **A**, then **B** → view **Teachers**, pick one → view **Rooms**, pick L-2 | "One grid, three views. Half-height cards are the alternate weeks, exactly as the printed routine shows them. The chip says: no problems." | Use the rehearsal draft |
| 7 | 3:05–3:30 | Member B | **‹ Routines** → **Publish…** on the new draft → **Publish** → switch to window 2 and reload | "Publishing freezes a copy. Students open this page on a phone with no account at all." | Show the public page with the routine published during rehearsal |

## The two numbers to have ready

Somebody will ask whether it is actually any good. These are measured, and they are in
`doc/benchmarks.md`:

- **The routine the department uses today scores 241.** Ours scores **34** after thirty seconds.
  Both break zero hard rules. Lower is better — the score is the total preference penalty.
- **Ten seconds** to place all 307 cards with the hard rules, against a budget of sixty.

Say it as one sentence: *"The hand-made routine breaks the preferences 241 points' worth. Ours
breaks 34 points' worth, and it took ten seconds to find."*

## What each member must be able to explain

If a question lands on your track, it is yours.

- **Member A — the solver.** Why hard and soft rules are different things. Why we remove options
  before solving (49,500 variables instead of about 285,000). Why there are two phases: the
  committee gets a valid routine quickly, and the time left over only improves it.
- **Member B — the backend.** Why the solver runs in a worker and not in the API. What publishing
  freezes and why a snapshot rather than a live read. How a teacher account can only ever reach its
  own data.
- **Member C — the frontend.** Why one grid component serves the public page, the editor and the
  teacher's own routine. Why Check data comes before Generate.

## Questions we expect, with the honest answer

**"Is this not just aSc?"** aSc is a desktop program one person licenses and runs. This is a web
application the whole committee uses, the teachers submit their own availability to, and the
students read on a phone without an account. The solver is ours.

**"What is not finished?"** All the Must features are. Preferences now have scores, and
drag-and-drop editing, the conflict explanation, repair and the exports come in weeks 12 to 15.
Say it plainly; the timeline slide says the same thing.

**"What if the solver finds nothing?"** Check data catches most bad data in under a second and
names the teacher or class at fault. The explanation screen that names the smallest set of rules
that cannot all hold is week 13.

**"Why did you not use a genetic algorithm?"** Because a constraint solver proves its answer. CP-SAT
can tell us a routine is the best possible for these rules, or that none exists at all, and a
heuristic can only ever say it did not happen to find one.

## Rules for the day

1. One laptop. Charger plugged in. Notifications off, phone silent.
2. The person clicking is not the person speaking.
3. No typing of long text on stage. Everything that needs typing is prepared.
4. If something does not work in three seconds, take the fallback and move on.
5. Never open a terminal, never open the browser console, never say "that's strange".
6. Do not deploy anything in the two hours before the presentation.
