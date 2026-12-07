"""Reading a spreadsheet of department data, row by row (Part 6.7, SCR-18).

Nothing here is clever. Every cell is read as text and trimmed, every row is
checked with the same rules the forms use, and the answer says what would
happen to each row: new, update, error or skipped.

Preview and real import are the same function. A preview simply runs inside a
savepoint that is rolled back, so what the committee sees is exactly what
saving would do, and not a second piece of code that might disagree.
"""

import csv
import io
from dataclasses import dataclass, field
from typing import Any

import pandas
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import errors
from app.models import (
    Card,
    Course,
    Day,
    Division,
    Group,
    Klass,
    Lesson,
    LessonAudience,
    LessonTeacher,
    Period,
    Room,
    RoomGroup,
    Teacher,
)

# Part 6.7: a department's data is a few hundred rows, never megabytes.
MAX_FILE_BYTES = 5 * 1024 * 1024

# The sheets, in the order they have to be processed: a lesson may name a
# class that the same file creates, so classes are saved first.
SHEET_ORDER = ("Teachers", "Rooms", "Classes", "Groups", "Courses", "Lessons")

# Every column of each sheet, and which of them may not be empty.
COLUMNS: dict[str, tuple[str, ...]] = {
    "Teachers": ("code", "name", "tag", "external", "email"),
    "Rooms": ("name", "kind", "room_group", "capacity"),
    "Classes": ("code", "name", "kind", "size"),
    "Groups": ("class_code", "division", "group", "size"),
    "Courses": ("code", "title", "kind"),
    "Lessons": (
        "course_code",
        "audience",
        "teachers",
        "length",
        "per_week",
        "weeks",
        "room",
        "fixed_slots",
    ),
}

REQUIRED: dict[str, tuple[str, ...]] = {
    "Teachers": ("code", "name"),
    "Rooms": ("name", "kind"),
    "Classes": ("code", "name"),
    "Groups": ("class_code", "division", "group"),
    "Courses": ("code",),
    "Lessons": ("course_code", "audience", "length", "per_week", "room"),
}

# What a CSV file is called, by the entity the caller names.
CSV_SHEET = {
    "teachers": "Teachers",
    "rooms": "Rooms",
    "classes": "Classes",
    "groups": "Groups",
    "courses": "Courses",
    "lessons": "Lessons",
}

NEW = "new"
UPDATE = "update"
ERROR = "error"
SKIP = "skip"

# The first data row of a sheet, counting the header as row 1. The numbers in
# the report are the ones a member sees in Excel.
FIRST_DATA_ROW = 2

ALLOWED_ROOM_KINDS = ("classroom", "lab", "other")
ALLOWED_CLASS_KINDS = ("regular", "service", "project")
ALLOWED_COURSE_KINDS = ("theory", "lab", "other")
ALLOWED_WEEKS = ("all", "A", "B")
ALLOWED_LENGTHS = (1, 2, 3)


@dataclass
class RowResult:
    """What would happen to one row of the file."""

    row: int
    status: str
    values: dict[str, Any]
    errors: list[dict[str, str]] = field(default_factory=list)


def read_workbook(data: bytes) -> dict[str, list[dict[str, str]]]:
    """Every sheet of an .xlsx file as lists of text cells."""
    if len(data) > MAX_FILE_BYTES:
        raise errors.AppError(422, "unreadable_file", "The file is larger than 5 MB.")

    try:
        book = pandas.read_excel(io.BytesIO(data), sheet_name=None, dtype=str, engine="openpyxl")
    except Exception:
        raise errors.AppError(
            422,
            "unreadable_file",
            "This file could not be read. Is it a real .xlsx file?",
        ) from None

    sheets: dict[str, list[dict[str, str]]] = {}
    for name, frame in book.items():
        if name == "Read me":
            continue
        if name not in COLUMNS:
            raise errors.AppError(
                422,
                "unknown_sheet",
                f"The sheet '{name}' is not in the template.",
            )
        sheets[name] = _rows_of(frame, name)
    return sheets


def read_csv_file(data: bytes, entity: str) -> dict[str, list[dict[str, str]]]:
    """One CSV file, read as the sheet the caller named."""
    if len(data) > MAX_FILE_BYTES:
        raise errors.AppError(422, "unreadable_file", "The file is larger than 5 MB.")

    sheet = CSV_SHEET.get(entity)
    if sheet is None:
        raise errors.AppError(422, "unknown_sheet", f"The sheet '{entity}' is not in the template.")

    try:
        text = data.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
        rows = [{key: value for key, value in row.items() if key} for row in reader]
    except Exception:
        raise errors.AppError(
            422,
            "unreadable_file",
            "This file could not be read. Is it a real .csv file?",
        ) from None

    return {sheet: [_clean_row(row, sheet) for row in rows]}


def _rows_of(frame: pandas.DataFrame, sheet: str) -> list[dict[str, str]]:
    """A sheet as plain dictionaries, with every value trimmed text."""
    frame = frame.where(frame.notna(), None)
    return [_clean_row(record, sheet) for record in frame.to_dict(orient="records")]


def _clean_row(record: dict, sheet: str) -> dict[str, str]:
    """Only the columns of the template, each as trimmed text."""
    cleaned: dict[str, str] = {}
    for column in COLUMNS[sheet]:
        value = record.get(column)
        cleaned[column] = "" if value is None else str(value).strip()
    return cleaned


def build_report(
    db: Session,
    sheets: dict[str, list[dict[str, str]]],
    dry_run: bool,
) -> dict[str, Any]:
    """Check every row, save the good ones, and report what happened.

    A dry run does exactly the same work inside a savepoint that is undone at
    the end, so the preview can never differ from the real import.
    """
    savepoint = db.begin_nested()
    try:
        results = _process(db, sheets)
        saved = _count_saved(results) if not dry_run else None
        if dry_run:
            savepoint.rollback()
        else:
            savepoint.commit()
    except Exception:
        savepoint.rollback()
        raise

    totals = {
        NEW: sum(1 for sheet in results.values() for row in sheet if row.status == NEW),
        UPDATE: sum(1 for sheet in results.values() for row in sheet if row.status == UPDATE),
        ERROR: sum(1 for sheet in results.values() for row in sheet if row.status == ERROR),
        SKIP: sum(1 for sheet in results.values() for row in sheet if row.status == SKIP),
    }

    return {
        "can_commit": totals[NEW] + totals[UPDATE] > 0,
        "totals": totals,
        "sheets": [
            {
                "name": name,
                "rows": [
                    {
                        "row": row.row,
                        "status": row.status,
                        "values": row.values,
                        "errors": row.errors,
                    }
                    for row in rows
                ],
            }
            for name, rows in results.items()
        ],
        "saved": saved,
    }


def _count_saved(results: dict[str, list[RowResult]]) -> dict[str, int]:
    """How many rows of each sheet were written."""
    return {
        name: sum(1 for row in rows if row.status in (NEW, UPDATE))
        for name, rows in results.items()
    }


def _process(db: Session, sheets: dict[str, list[dict[str, str]]]) -> dict[str, list[RowResult]]:
    """Walk the sheets in the order later ones depend on earlier ones."""
    handlers = {
        "Teachers": _teacher_row,
        "Rooms": _room_row,
        "Classes": _class_row,
        "Groups": _group_row,
        "Courses": _course_row,
        "Lessons": _lesson_row,
    }

    results: dict[str, list[RowResult]] = {}
    for name in SHEET_ORDER:
        if name not in sheets:
            continue
        handler = handlers[name]
        seen: dict[str, int] = {}
        rows: list[RowResult] = []

        for offset, values in enumerate(sheets[name]):
            number = FIRST_DATA_ROW + offset
            if not any(values.values()):
                # A blank line at the end of a sheet is not a mistake.
                rows.append(RowResult(number, SKIP, values))
                continue

            missing = _missing_required(values, name)
            if missing:
                rows.append(RowResult(number, ERROR, values, missing))
                continue

            key = _identity(values, name)
            if key in seen:
                rows.append(
                    RowResult(
                        number,
                        ERROR,
                        values,
                        [{"field": "", "message": f"Duplicate of row {seen[key]}"}],
                    )
                )
                continue
            seen[key] = number

            rows.append(handler(db, number, values))
            db.flush()

        results[name] = rows
    return results


def _missing_required(values: dict[str, str], sheet: str) -> list[dict[str, str]]:
    """One message per required column that was left empty."""
    return [
        {"field": column, "message": f"Required value missing: {column}"}
        for column in REQUIRED[sheet]
        if not values.get(column)
    ]


def _identity(values: dict[str, str], sheet: str) -> str:
    """What makes two rows of a sheet the same row."""
    if sheet == "Teachers":
        return values["code"].upper()
    if sheet in ("Rooms",):
        return values["name"].lower()
    if sheet in ("Classes", "Courses"):
        return values["code"].lower()
    if sheet == "Groups":
        return f"{values['class_code'].lower()}:{values['group'].lower()}"
    return "|".join(
        (
            values["course_code"].lower(),
            values["audience"].lower(),
            values["teachers"].lower(),
            values["length"],
            values["weeks"],
        )
    )


# --- one handler per sheet ----------------------------------------------


def _teacher_row(db: Session, number: int, values: dict[str, str]) -> RowResult:
    code = values["code"].upper()
    if len(code) > 8 or not code.isalnum():
        return RowResult(
            number, ERROR, values, [{"field": "code", "message": "Use 1 to 8 letters or digits."}]
        )

    existing = db.scalars(select(Teacher).where(Teacher.code == code)).first()
    teacher = existing or Teacher(code=code)
    teacher.name = values["name"]
    teacher.tag = values["tag"] or None
    teacher.email = values["email"] or None
    teacher.is_external = _is_yes(values["external"])

    if existing is None:
        db.add(teacher)
    return RowResult(number, UPDATE if existing else NEW, values)


def _room_row(db: Session, number: int, values: dict[str, str]) -> RowResult:
    kind = values["kind"].lower()
    if kind not in ALLOWED_ROOM_KINDS:
        return RowResult(
            number,
            ERROR,
            values,
            [{"field": "kind", "message": 'kind must be "classroom", "lab" or "other"'}],
        )

    group = None
    if values["room_group"]:
        group = db.scalars(select(RoomGroup).where(RoomGroup.name == values["room_group"])).first()
        if group is None:
            group = RoomGroup(name=values["room_group"], kind=kind)
            db.add(group)
            db.flush()

    capacity, bad = _as_number(values["capacity"], "capacity")
    if bad:
        return RowResult(number, ERROR, values, [bad])

    existing = db.scalars(select(Room).where(Room.name == values["name"])).first()
    room = existing or Room(name=values["name"])
    room.kind = kind
    room.room_group_id = group.id if group else None
    room.capacity = capacity

    if existing is None:
        db.add(room)
    return RowResult(number, UPDATE if existing else NEW, values)


def _class_row(db: Session, number: int, values: dict[str, str]) -> RowResult:
    kind = (values["kind"] or "regular").lower()
    if kind not in ALLOWED_CLASS_KINDS:
        return RowResult(
            number,
            ERROR,
            values,
            [{"field": "kind", "message": 'kind must be "regular", "service" or "project"'}],
        )

    size, bad = _as_number(values["size"], "size")
    if bad:
        return RowResult(number, ERROR, values, [bad])

    existing = db.scalars(select(Klass).where(Klass.code == values["code"])).first()
    klass = existing or Klass(code=values["code"], sort_order=_next_sort_order(db))
    klass.name = values["name"]
    klass.kind = kind
    klass.size = size

    if existing is None:
        db.add(klass)
    return RowResult(number, UPDATE if existing else NEW, values)


def _group_row(db: Session, number: int, values: dict[str, str]) -> RowResult:
    klass = db.scalars(select(Klass).where(Klass.code == values["class_code"])).first()
    if klass is None:
        return RowResult(
            number,
            ERROR,
            values,
            [{"field": "class_code", "message": f'Unknown class "{values["class_code"]}"'}],
        )

    order, bad = _as_number(values["division"], "division")
    if bad or order is None:
        return RowResult(
            number,
            ERROR,
            values,
            [bad or {"field": "division", "message": "division must be a number"}],
        )

    division = db.scalars(
        select(Division).where(Division.class_id == klass.id, Division.sort_order == order)
    ).first()
    if division is None:
        division = Division(class_id=klass.id, name=f"Division {order}", sort_order=order)
        db.add(division)
        db.flush()

    size, bad = _as_number(values["size"], "size")
    if bad:
        return RowResult(number, ERROR, values, [bad])

    existing = db.scalars(
        select(Group).where(Group.division_id == division.id, Group.name == values["group"])
    ).first()
    group = existing or Group(division_id=division.id, name=values["group"])
    group.size = size

    if existing is None:
        db.add(group)
    return RowResult(number, UPDATE if existing else NEW, values)


def _course_row(db: Session, number: int, values: dict[str, str]) -> RowResult:
    kind = (values["kind"] or "theory").lower()
    if kind not in ALLOWED_COURSE_KINDS:
        return RowResult(
            number,
            ERROR,
            values,
            [{"field": "kind", "message": 'kind must be "theory", "lab" or "other"'}],
        )

    existing = db.scalars(select(Course).where(Course.code == values["code"])).first()
    course = existing or Course(code=values["code"])
    course.title = values["title"] or None
    course.kind = kind

    if existing is None:
        db.add(course)
    return RowResult(number, UPDATE if existing else NEW, values)


def _lesson_row(db: Session, number: int, values: dict[str, str]) -> RowResult:
    problems: list[dict[str, str]] = []

    course = db.scalars(select(Course).where(Course.code == values["course_code"])).first()
    if course is None:
        problems.append(
            {"field": "course_code", "message": f'Unknown course "{values["course_code"]}"'}
        )

    teachers, teacher_problems = _find_teachers(db, values["teachers"])
    problems += teacher_problems

    audiences, audience_problems = _find_audiences(db, values["audience"])
    problems += audience_problems

    length, bad = _as_number(values["length"], "length")
    if bad or length not in ALLOWED_LENGTHS:
        problems.append({"field": "length", "message": "length must be 1, 2 or 3"})

    per_week, bad = _as_number(values["per_week"], "per_week")
    if bad or per_week is None or per_week < 1:
        problems.append({"field": "per_week", "message": "per_week must be 1 or more"})

    weeks = values["weeks"] or "all"
    if weeks not in ALLOWED_WEEKS:
        problems.append({"field": "weeks", "message": 'weeks must be "all", "A" or "B"'})

    room_mode, room_group_id, fixed_room_id, room_problem = _find_room(db, values["room"])
    if room_problem:
        problems.append(room_problem)

    if problems:
        return RowResult(number, ERROR, values, problems)

    existing = _matching_lesson(db, course.id, teachers, audiences, length, weeks)
    lesson = existing or Lesson(course_id=course.id)
    lesson.length_periods = length
    lesson.per_week = per_week
    lesson.week_pattern = weeks
    lesson.room_mode = room_mode
    lesson.room_group_id = room_group_id
    lesson.fixed_room_id = fixed_room_id

    if existing is None:
        db.add(lesson)
    db.flush()

    _replace_links(db, lesson, teachers, audiences)
    _match_card_count(db, lesson, per_week)
    db.flush()

    slot_problem = _apply_fixed_slots(db, lesson, values["fixed_slots"])
    if slot_problem:
        return RowResult(number, ERROR, values, [slot_problem])

    return RowResult(number, UPDATE if existing else NEW, values)


# --- lesson helpers -----------------------------------------------------


def _find_teachers(db: Session, text: str) -> tuple[list[int], list[dict[str, str]]]:
    """Turn "AA; SAZ" into teacher ids, naming any code that is not known."""
    found: list[int] = []
    problems: list[dict[str, str]] = []

    for code in _split_list(text):
        teacher = db.scalars(select(Teacher).where(Teacher.code == code.upper())).first()
        if teacher is None:
            problems.append({"field": "teachers", "message": f'Unknown teacher code "{code}"'})
        else:
            found.append(teacher.id)
    return found, problems


def _find_audiences(db: Session, text: str) -> tuple[list[tuple[int, int | None]], list[dict]]:
    """Turn "CSE1-S1:1A; CSE1-S2" into class and group ids."""
    found: list[tuple[int, int | None]] = []
    problems: list[dict[str, str]] = []

    for part in _split_list(text):
        class_code, _, group_name = part.partition(":")
        klass = db.scalars(select(Klass).where(Klass.code == class_code.strip())).first()
        if klass is None:
            problems.append({"field": "audience", "message": f'Unknown class "{class_code}"'})
            continue

        if not group_name.strip():
            found.append((klass.id, None))
            continue

        group = db.scalars(
            select(Group)
            .join(Division, Group.division_id == Division.id)
            .where(Division.class_id == klass.id, Group.name == group_name.strip())
        ).first()
        if group is None:
            problems.append(
                {
                    "field": "audience",
                    "message": f'Group "{group_name.strip()}" is not in class {klass.code}',
                }
            )
            continue
        found.append((klass.id, group.id))

    return found, problems


def _find_room(db: Session, text: str) -> tuple[str, int | None, int | None, dict | None]:
    """Work out whether the cell names a room group, one room, or no room."""
    if text.lower() == "none":
        return "none", None, None, None

    group = db.scalars(select(RoomGroup).where(RoomGroup.name == text)).first()
    if group is not None:
        return "group", group.id, None, None

    room = db.scalars(select(Room).where(Room.name == text)).first()
    if room is not None:
        return "fixed", None, room.id, None

    return "none", None, None, {"field": "room", "message": f'Unknown room "{text}"'}


def _matching_lesson(
    db: Session,
    course_id: int,
    teachers: list[int],
    audiences: list[tuple[int, int | None]],
    length: int,
    weeks: str,
) -> Lesson | None:
    """The lesson this row is a second copy of, if the file was imported before."""
    candidates = db.scalars(
        select(Lesson).where(
            Lesson.course_id == course_id,
            Lesson.length_periods == length,
            Lesson.week_pattern == weeks,
        )
    ).all()

    wanted_teachers = sorted(teachers)
    wanted_audiences = sorted(audiences)

    for lesson in candidates:
        has_teachers = sorted(link.teacher_id for link in lesson.teachers)
        has_audiences = sorted((one.class_id, one.group_id) for one in lesson.audiences)
        if has_teachers == wanted_teachers and has_audiences == wanted_audiences:
            return lesson
    return None


def _replace_links(
    db: Session,
    lesson: Lesson,
    teachers: list[int],
    audiences: list[tuple[int, int | None]],
) -> None:
    """Write who teaches the lesson and who attends it."""
    lesson.teachers.clear()
    lesson.audiences.clear()
    db.flush()

    lesson.teachers.extend(LessonTeacher(teacher_id=teacher_id) for teacher_id in teachers)
    lesson.audiences.extend(
        LessonAudience(class_id=class_id, group_id=group_id) for class_id, group_id in audiences
    )


def _match_card_count(db: Session, lesson: Lesson, per_week: int) -> None:
    """Add or remove cards so the lesson has one per time it is held."""
    cards = list(lesson.cards)
    if per_week < len(cards):
        del lesson.cards[per_week:]
    for ordinal in range(len(cards) + 1, per_week + 1):
        lesson.cards.append(Card(ordinal=ordinal))


def _apply_fixed_slots(db: Session, lesson: Lesson, text: str) -> dict[str, str] | None:
    """Pin the lesson's cards to the slots "Mon-1; Wed-3" names."""
    if not text:
        return None

    days = {day.short_name.lower(): day for day in db.scalars(select(Day)).all()}
    periods = {period.number: period for period in db.scalars(select(Period)).all()}

    for index, part in enumerate(_split_list(text)):
        short, _, number = part.partition("-")
        day = days.get(short.strip().lower())
        if day is None or not number.strip().isdigit():
            return {"field": "fixed_slots", "message": f'Could not read the slot "{part}"'}

        period = periods.get(int(number))
        if period is None:
            return {"field": "fixed_slots", "message": f"There is no period {number.strip()}"}

        if index < len(lesson.cards):
            card = lesson.cards[index]
            card.fixed_day_id = day.id
            card.fixed_period_id = period.id
            card.fixed_reason = "external"
    return None


# --- small shared helpers -----------------------------------------------


def _split_list(text: str) -> list[str]:
    """ "AA; SAZ" becomes ["AA", "SAZ"]. An empty cell becomes an empty list."""
    return [part.strip() for part in text.split(";") if part.strip()]


def _is_yes(text: str) -> bool:
    return text.strip().lower() in ("yes", "y", "true", "1")


def _as_number(text: str, field_name: str) -> tuple[int | None, dict[str, str] | None]:
    """A whole number, or the message that says it was not one."""
    if not text:
        return None, None
    try:
        # "3.0" is what a spreadsheet often puts in a number column.
        return int(float(text)), None
    except ValueError:
        return None, {"field": field_name, "message": f"{field_name} must be a number"}


def _next_sort_order(db: Session) -> int:
    """Put a new class at the end of the list."""
    return len(db.scalars(select(Klass)).all()) + 1
