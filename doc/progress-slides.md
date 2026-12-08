# Progress presentation — slide text

Twelve slides, seven minutes. The text below goes into `doc/progress-presentation.pptx` as it
stands: **short lines, never a paragraph.** A slide is a prompt for the speaker, not a document
for the audience to read.

Two rules from the guideline: **no supervisor information on any slide**, and the demo is live
(slide 10), with the recording as a fallback.

The numbers here are the measured ones from `doc/benchmarks.md`. Do not round them up.

---

## Slide 1 — Title

**ClassCraft — an automated class routine generator**

- SWE 4506 Design Project-I · Progress presentation
- S.M. Samiul Hossain — 230042110
- Maliha Tasnim Khan — 230042127
- Arafat Hosen — 230042151
- Department of CSE, Islamic University of Technology

---

## Slide 2 — The problem, in one picture

*Picture: a photo or scan of the current routine spreadsheet, with three clashes circled in red.*

- The CSE routine is built by hand in a spreadsheet, every semester
- 58 teachers · 31 rooms · 307 lesson-slots a week
- One change moves a dozen other lessons
- A clash is found by a teacher, not by the spreadsheet
- It takes the committee weeks

---

## Slide 3 — What we built

- The committee enters teachers, rooms, classes, courses and lessons
- A constraint solver places every lesson with no clashes
- The committee adjusts and publishes
- Students read it on a phone, with **no account**
- Two decisions we made and kept:
  - Students have no accounts — the published routine is a public page
  - The committee creates every account; nobody signs themselves up

---

## Slide 4 — Use cases

- UC-01 Manage academic data
- UC-02 Import data from Excel or CSV
- UC-03 Teachers submit their own availability
- UC-04 Define constraints
- UC-05 Generate a routine
- UC-06 Explain why a routine is impossible
- UC-07 Edit a routine by hand
- UC-08 Repair a published routine
- UC-09 Publish, view and export

---

## Slide 5 — Features: done, in progress, planned

**Done**

- Data screens, Excel and CSV import, time-off grids
- Twelve hard rules, four of them switchable
- Check data before generating
- Generation as a background job, with live progress
- Routine grid in class, teacher and room views
- Publishing, and the public page on a phone

- Accounts and the Rules screen
- Preferences with weights and a score the validator checks
- The server side of editing: move, unplace, lock, clash warnings per slot
- Teachers read their own routine and submit their own availability
- Production stack behind Caddy

**In progress (weeks 12–13)**

- Drag-and-drop in the browser · conflict explanation · PDF and Excel export

**Planned (weeks 14–15)**

- Minimal-change repair · aSc import · teacher screens

---

## Slide 6 — Tools

- **Solver:** Python 3.12, Google OR-Tools CP-SAT 9.15
- **Backend:** FastAPI, PostgreSQL 17, Alembic
- **Frontend:** React, Vite, Tailwind CSS, TanStack Query
- **Everything runs with:** Docker Compose, Caddy in production
- **Checks on every push:** ruff, ESLint, pytest, Vitest — 4 jobs on GitHub

---

## Slide 7 — The plan from the proposal

| Weeks | What |
|---|---|
| 5–6 | Foundations, solver model, data API |
| 7–8 | Lessons, generation end to end |
| 10 | All Must features, staging online |
| **11** | **This presentation** |
| 12–13 | Preferences, editing, explanation, exports |
| 14–15 | Repair, deployment, user test with the committee |
| 16 | Report and final presentation |

---

## Slide 8 — Database design

*Picture: the ER diagram exported from `doc/er-diagram.md`.*

- 21 tables, 5 migrations, all of them built
- The rules the database enforces itself:
  - One published routine at a time
  - One generation job at a time
  - A teacher account cannot exist without a teacher

---

## Slide 9 — Where we are against the plan

- **Ahead of plan.** Every Must feature of weeks 5–10 is built and tested,
  and six of week 12's iterations are done early
- 46 of 73 iterations done
- 724 automated tests, all green: 449 backend and solver, 275 frontend
- **The solver on our real department data:**
  - All 307 cards placed in **10 seconds** — the budget was 60
  - **0** broken rules, checked by a validator that never imports the solver
  - Preference score **34**, against **241** for the routine in use today
- Not finished, and not due yet: editing, explanation, repair, exports
- One thing we are waiting on: the department's aSc export, for the importer

---

## Slide 10 — Demonstration

*Live. The script is in `doc/demo-progress.md`.*

- Dashboard → Lessons → Import → Rules
- Check data → Generate 30 s → open the routine
- Three views, alternate weeks
- Publish → the public page on a phone

---

## Slide 11 — What comes next

- **Weeks 12–13:** drag-and-drop editing on top of the API we already have,
  "Why is it impossible?", PDF and Excel export, the teacher's own screens
- **Week 14:** minimal-change repair, aSc import, production deployment with backups
- **Week 15:** user acceptance test with the routine committee
- **Week 16:** report and final presentation

---

## Slide 12 — Questions

**ClassCraft**

- github.com/luimas834/ClassCraft
- *(staging address, written in on the day)*

---

## Must scope not yet ticked

IT-40 asks for this list explicitly. Checked against Part 15 and the code:

**Weeks 5–10 (milestones M0 to M3): nothing is missing.** Every iteration from IT-01 to IT-39 is
built, and this iteration, IT-40, is the last of them.

The Must iterations still ahead are all in weeks 14 to 16 and none is due yet:

| ID | Title | Week |
|---|---|---|
| IT-62 | Production deployment, backups and updates | 14 |
| IT-70 | User acceptance test with the committee | 15 |
| IT-71 | README and user guide | 15 |
| IT-72 | Project report | 16 |
| IT-73 | Final presentation pack and submission | 16 |

Two things to say out loud rather than hide:

- **The progress tracker in Part 15 of the roadmap is out of date.** About twenty rows still say
  "to do" for work that is merged. The code and the tests are what we showed above; the tracker
  needs a pass before the report.
- **No aSc export has arrived.** IT-44 inspected nothing, because there was nothing to inspect. If
  one does not arrive by the end of week 13, the aSc importer is dropped under the cut list in
  Part 14 and the Excel import covers it. Nothing else depends on it.
