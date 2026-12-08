# The aSc XML export

What we know about the file the aSc importer (IT-60) will have to read, and what we do not.

> ## The real export has not arrived
>
> **No export of the department's timetable has been given to us.** Question Q-12 asked the
> committee for one (File → Export → "aSc Timetables 2012 XML"); nothing has come back yet.
>
> So this document is **not** a description of a real file. It is the hypothesis we will test the
> moment one arrives, plus the tool that will test it. Nothing here should be treated as confirmed,
> and `ASSUMPTION A-02` in Part 2.3 of the roadmap is still an assumption.
>
> **The deadline that matters:** if no export arrives by the end of week 13, IT-60 is dropped under
> the cut-list rule in Part 14, and the department loads its data through the Excel/CSV import
> (already built) or the JSON loader. Nothing else in ClassCraft depends on this file, so the loss
> is one convenience, not a feature anybody is waiting on.

## What to do when the file arrives

1. Put it somewhere outside the repository. It holds real names, and it is never committed:

   ```bash
   cp ~/Downloads/export.xml /tmp/asc_export.xml
   ```

2. Run the inspection script. It uses only the standard library, so it needs no container:

   ```bash
   python3 -I scripts/inspect_asc_xml.py /tmp/asc_export.xml
   ```

3. Read its output and rewrite the two tables below with what was actually found. Where the real
   file disagrees with the hypothesis, say so in "What the real file did differently" and correct
   Part 2.3 of the roadmap.

4. Replace `code/backend/tests/fixtures/asc_sample.xml` with a cut-down copy of the real export:
   two classes, about twenty lessons, their cards, and **every personal name replaced**. Keep the
   structure and the codes exactly as they are; those are what the parser is tested against.

The script prints, for every element: how many rows it has, each attribute with how many different
values it takes and how many rows have it filled in, one whole row as an example, and a separate
section for the nine fields the importer actually depends on — including which separator a list of
ids uses, which is the single most common reason an importer of this kind breaks.

## The hypothesis: what we expect to find

One root element with one wrapper element per table, and one row element inside each wrapper. From
Part 2.3 and the format aSc documents:

| Wrapper | Row | Fields we expect |
|---|---|---|
| `periods` | `period` | `period` (the number), `starttime`, `endtime`, `name`, `short` |
| `daysdefs` | `daysdef` | `id`, `name`, `short`, `days` as a bit string such as `010000` |
| `weeksdefs` | `weeksdef` | `id`, `name`, `short`, `weeks` as a bit string such as `10` |
| `subjects` | `subject` | `id`, `name`, `short` |
| `teachers` | `teacher` | `id`, `name`, `short`, `email` |
| `classrooms` | `classroom` | `id`, `name`, `short`, `capacity` |
| `classes` | `class` | `id`, `name`, `short` |
| `groups` | `group` | `id`, `classid`, `name`, `entireclass`, `divisiontag` |
| `lessons` | `lesson` | `id`, `subjectid`, `teacherids`, `classids`, `groupids`, `periodspercard`, `periodsperweek`, `classroomids`, `weeksdefid` |
| `cards` | `card` | `lessonid`, `period`, `day`, `classroomids`, `locked` |

### How each piece would become ClassCraft data

| aSc | ClassCraft | The rule, and where it is not obvious |
|---|---|---|
| `period` | `periods` | Number, start and end time carry over. **`starts_block` and `break_after` have no equivalent in aSc**, so the import wizard has to ask for them on a step of its own |
| `daysdef` | `days` | Name and short name. The `days` bit string is a position, not a name: `010000` is the second day of the week aSc is set up with, so the order of the rows is what matters |
| `weeksdef` | the week pattern of a lesson | `11` is every week, `10` is week A, `01` is week B |
| `subject` | `courses` | `short` becomes the course code, `name` the title. Course kind (theory, lab, sessional) is **not in the file** and is guessed from the code, then corrected by hand |
| `teacher` | `teachers` | `short` becomes the code. Nothing in the file says whether a teacher is external or a placeholder |
| `classroom` | `rooms` | All come in as fixed rooms. **Room groups do not exist in aSc**, so the wizard asks which rooms form each group; until then every lesson is tied to one exact room |
| `class` | `classes` | Kind is set to `regular` and corrected afterwards |
| `group` | `divisions`, `groups` | Groups of one class sharing a `divisiontag` form one division. The `entireclass="1"` group is **not** stored: in ClassCraft a whole-class lesson simply has no group |
| `lesson` | `lessons`, `lesson_teachers`, `lesson_audiences`, `cards` | Cards per week = `periodsperweek` ÷ `periodspercard`. One id in `classroomids` → an exact room; several → the room group whose rooms match exactly, or "needs review" if none does |
| `card` | one draft routine version | Day, period and room, so the routine the department uses today arrives as version 1 and can be compared with a generated one |

Everything that cannot be mapped becomes a row-level warning on the preview step. Nothing is ever
dropped silently — a lesson quietly missing from an imported routine is far worse than a warning
nobody reads.

### The three things most likely to be wrong

1. **The separator inside a list of ids.** `teacherids="T1,T2"` is the guess. A space or a
   semicolon is just as likely, and a registered export may use a different one again. The script
   reports the separators it finds for exactly this reason.
2. **Whether `cards` is there at all.** The export may hold only the lessons, with no placement. If
   so, importing gives data but no routine, and version 1 has to be generated instead.
3. **The ten-row limit.** aSc's help says an unregistered export stops at ten cards or lessons. If
   the counts the script prints look suspiciously round, the committee has to request the free
   registration code before the export is usable.

## What the real file did differently

_Nothing written here yet, because no real file has been inspected._

When one is: list every place the hypothesis above was wrong, with the real attribute name and an
example value. That list is what IT-60 is built from, and it is also the answer to "why did the
importer take longer than planned".

## The sample in the repository

`code/backend/tests/fixtures/asc_sample.xml` is **hand-made**, written from the table above. It
exists so the inspection script can be run and so IT-60 has something to parse while we wait. Its
header says the same thing, because a fixture that looks like real data is a trap for whoever reads
it next.

Running the script against it reports exactly what it was built to contain — six periods, five
days, two classes, five lessons, eight cards, comma-separated id lists — which tests the script and
tells us nothing whatsoever about aSc.
