"""Puts the rows an empty database needs before anyone can sign in.
Run as: python -m app.services.seed --bootstrap, or --dataset demo|iut
"""

import argparse
import json
import logging
from collections import defaultdict
from dataclasses import dataclass
from datetime import time
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.audit import log_activity
from app.config import settings
from app.database import SessionLocal
from app.models import (
    SETTINGS_ID,
    AppSettings,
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
    Placement,
    Room,
    RoomGroup,
    RoutineVersion,
    Teacher,
    TimeOff,
    User,
)
from app.security import hash_password

logger = logging.getLogger(__name__)

# Where demo.json and iut_cse.json live.
SEED_DATA_DIR = Path(__file__).parents[1] / "seed_data"

# The data files spell a class kind the way the aSc export does; the table
# allows only the three short names of Part 4.2.
CLASS_KINDS_IN_DATA = {
    "regular": "regular",
    "service_other_dept": "service",
    "project_slots": "project",
}

# What the routine a file arrives with is called, unless the file says.
DEFAULT_CURRENT_ROUTINE_NAME = "Current routine (from aSc)"

# The data sets SEED_DATA may name, and the file each one reads.
DATASETS = {"demo": "demo.json", "iut": "iut_cse.json"}

# The default week: Monday to Friday are taught, the weekend is switched off
# but kept, so a department that later teaches on Saturday only ticks it on.
DEFAULT_DAYS = (
    ("Monday", "Mon", True),
    ("Tuesday", "Tue", True),
    ("Wednesday", "Wed", True),
    ("Thursday", "Thu", True),
    ("Friday", "Fri", True),
    ("Saturday", "Sat", False),
    ("Sunday", "Sun", False),
)

# The IUT grid: six periods with lunch after the fourth. A lesson of two or
# three periods may begin at period 1, 3 or 5.
DEFAULT_PERIODS = (
    (time(8, 0), time(9, 15), True, False),
    (time(9, 15), time(10, 30), False, False),
    (time(10, 30), time(11, 45), True, False),
    (time(11, 45), time(13, 0), False, True),
    (time(14, 30), time(15, 45), True, False),
    (time(15, 45), time(17, 0), False, False),
)


def ensure_settings_row(db: Session) -> AppSettings:
    """Make sure the one settings row exists, and return it."""
    existing = db.get(AppSettings, SETTINGS_ID)
    if existing is not None:
        return existing

    row = AppSettings(id=SETTINGS_ID)
    db.add(row)
    logger.info("Created the settings row.")
    return row


def ensure_first_committee_account(db: Session) -> User | None:
    """Create the first committee account from .env, unless one already exists.

    Returns the new account, or None when a committee account was already
    there. The password comes from FIRST_ADMIN_PASSWORD and must be replaced
    at the first sign-in, so the value in .env stops working immediately.
    """
    already_there = db.scalars(select(User).where(User.role == "committee")).first()
    if already_there is not None:
        return None

    email = settings.first_admin_email.strip().lower()
    taken = db.scalars(select(User).where(func.lower(User.email) == email)).first()
    if taken is not None:
        return None

    account = User(
        email=email,
        full_name=settings.first_admin_name,
        role="committee",
        password_hash=hash_password(settings.first_admin_password),
        must_change_password=True,
    )
    db.add(account)
    db.flush()
    log_activity(
        db,
        None,
        "user.created",
        f"The first committee account {email} was created at first start.",
        "user",
        account.id,
    )
    # The address is useful in the log; the password never is.
    logger.info("Created the first committee account %s.", email)
    return account


def ensure_default_grid(db: Session) -> bool:
    """Write the default week and day when the grid is still empty.

    Returns True when it wrote the grid. A grid the committee has already
    changed is never touched, so this is safe to run at every start.
    """
    if db.scalars(select(Day)).first() is not None:
        return False

    for position, (name, short_name, is_active) in enumerate(DEFAULT_DAYS, start=1):
        db.add(Day(name=name, short_name=short_name, sort_order=position, is_active=is_active))

    for number, (start, end, starts_block, break_after) in enumerate(DEFAULT_PERIODS, start=1):
        db.add(
            Period(
                number=number,
                start_time=start,
                end_time=end,
                starts_block=starts_block,
                break_after=break_after,
            )
        )

    # Flushed here, because the data-set loader looks the days and periods up
    # again straight afterwards and needs them to have ids.
    db.flush()
    logger.info("Created the default period grid.")
    return True


class DatasetRefused(Exception):
    """Nothing was loaded, and the message says why."""


@dataclass(frozen=True)
class _Lookups:
    """The rows already written, found by the names the data file uses."""

    days: dict[str, Day]
    periods: dict[int, Period]
    teachers: dict[str, Teacher]
    room_groups: dict[str, RoomGroup]
    rooms: dict[str, Room]
    classes: dict[str, Klass]
    class_groups: dict[tuple[str, str], Group]
    courses: dict[str, Course]


def _check_grid(data: dict[str, Any], days: dict[str, Day], periods: dict[int, Period]) -> None:
    """Stop early when the file needs a day or a period the grid has not got."""
    missing_days = [name for name in data["time"]["days"] if name not in days]
    missing_periods = [item["id"] for item in data["time"]["periods"] if item["id"] not in periods]
    if missing_days or missing_periods:
        raise DatasetRefused(
            "The period grid does not match this data set. "
            f"Missing days: {missing_days or 'none'}. "
            f"Missing periods: {missing_periods or 'none'}."
        )


def _insert_teachers(db: Session, data: dict[str, Any]) -> dict[str, Teacher]:
    """Write every teacher of the file and return them by their code."""
    rows: dict[str, Teacher] = {}
    for item in data["teachers"]:
        teacher = Teacher(
            code=item["code"].upper(),
            name=item["name"],
            tag=item.get("tag"),
            is_external=item.get("external", False),
            is_placeholder=item.get("placeholder", False),
        )
        db.add(teacher)
        rows[item["code"]] = teacher
    db.flush()
    return rows


def _insert_rooms(
    db: Session, data: dict[str, Any]
) -> tuple[dict[str, RoomGroup], dict[str, Room]]:
    """Write the room groups and the rooms, and return both by name."""
    kinds = {room["name"]: room["type"] for room in data["rooms"]}

    groups: dict[str, RoomGroup] = {}
    for name, members in data["room_pools"].items():
        # A group holding nothing but labs is a lab group; any other mixture
        # is treated as classrooms, which is what the department calls them.
        kind = "lab" if all(kinds.get(member) == "lab" for member in members) else "classroom"
        group = RoomGroup(name=name, kind=kind)
        db.add(group)
        groups[name] = group
    db.flush()

    rooms: dict[str, Room] = {}
    for item in data["rooms"]:
        pool = item.get("pool")
        room = Room(
            name=item["name"],
            kind=item["type"],
            # A room outside every group is a fixed room: lessons there stay.
            room_group_id=groups[pool].id if pool in groups else None,
            capacity=item.get("capacity"),
        )
        db.add(room)
        rooms[item["name"]] = room
    db.flush()
    return groups, rooms


def _insert_classes(
    db: Session, data: dict[str, Any]
) -> tuple[dict[str, Klass], dict[tuple[str, str], Group]]:
    """Write the classes with their divisions and groups."""
    classes: dict[str, Klass] = {}
    groups: dict[tuple[str, str], Group] = {}

    for position, item in enumerate(data["classes"], start=1):
        klass = Klass(
            code=item["id"],
            name=item["name"],
            kind=CLASS_KINDS_IN_DATA.get(item["kind"], item["kind"]),
            size=item.get("size"),
            sort_order=position,
        )
        db.add(klass)
        db.flush()
        classes[item["id"]] = klass

        for index, names in enumerate(item.get("divisions", []), start=1):
            # The files do not name their divisions, and the screens do not
            # need a name, so the position is all we keep.
            division = Division(class_id=klass.id, name=None, sort_order=index)
            db.add(division)
            db.flush()
            for name in names:
                group = Group(division_id=division.id, name=name, size=None)
                db.add(group)
                groups[(item["id"], name)] = group
        db.flush()

    return classes, groups


def _lab_course_codes(data: dict[str, Any]) -> set[str]:
    """The courses taught in a lab, which decides the kind written down."""
    lab_rooms = {room["name"] for room in data["rooms"] if room["type"] == "lab"}
    lab_pools = {
        name
        for name, members in data["room_pools"].items()
        if all(member in lab_rooms for member in members)
    }

    codes: set[str] = set()
    for item in data["lessons"]:
        exact_room = (item.get("current") or {}).get("room")
        if item["room_pool"] in lab_pools or exact_room in lab_rooms:
            codes.add(item["course"])
    return codes


def _insert_courses(db: Session, data: dict[str, Any]) -> dict[str, Course]:
    """Write one course per distinct course name used by a card."""
    titles = {item["code"]: item.get("title") for item in data.get("courses", [])}
    lab_codes = _lab_course_codes(data)

    rows: dict[str, Course] = {}
    # dict.fromkeys keeps the order the courses first appear in the file.
    for code in dict.fromkeys(item["course"] for item in data["lessons"]):
        course = Course(
            code=code,
            title=titles.get(code),
            kind="lab" if code in lab_codes else "theory",
            # Left empty on purpose: the screens work the colour out from the
            # code, so nobody has to choose 96 colours by hand.
            colour=None,
        )
        db.add(course)
        rows[code] = course
    db.flush()
    return rows


def _week_pattern(value: str | list[str]) -> str:
    """Which weeks a card happens in, as the one letter the table stores."""
    if isinstance(value, list):
        return value[0] if len(value) == 1 else "all"
    return value


def _room_need(item: dict[str, Any], pools: set[str]) -> tuple[str, str | None]:
    """What room a card needs: any of a group, one exact room, or nothing."""
    pool = item["room_pool"]
    if pool in pools:
        return ("group", pool)
    if pool == "FIXED":
        room = (item.get("current") or {}).get("room")
        if room is not None:
            return ("fixed", room)
    return ("none", None)


def _lesson_buckets(data: dict[str, Any]) -> list[list[dict[str, Any]]]:
    """Group the cards of the file into lessons.

    Cards of one series that agree on length, teachers, weeks and room need
    are the same lesson meeting several times a week, so they become one
    lesson with `per_week` set to how many there are. A series whose cards
    disagree is split into one lesson per variant.
    """
    pools = set(data["room_pools"])
    buckets: dict[tuple, list[dict[str, Any]]] = defaultdict(list)

    for item in data["lessons"]:
        key = (
            item["series"],
            item["length_periods"],
            tuple(sorted(item.get("teachers", []))),
            _week_pattern(item["weeks"]),
            _room_need(item, pools),
        )
        buckets[key].append(item)

    return list(buckets.values())


def _note(bucket: list[dict[str, Any]]) -> str | None:
    """The short printed notes of the cards, joined once and without repeats."""
    notes = dict.fromkeys(note for item in bucket for note in item.get("notes", []))
    return ", ".join(notes)[:300] or None


def _confirmation(bucket: list[dict[str, Any]]) -> str | None:
    """The reason a person still has to check this lesson, if there is one."""
    for item in bucket:
        if item.get("assumption"):
            return item["assumption"]
    return None


def _new_card(
    db: Session, lesson: Lesson, ordinal: int, item: dict[str, Any], look: _Lookups
) -> Card:
    """One weekly meeting of a lesson, pinned when the file fixes its time."""
    current = item.get("current") or {}
    fixed = bool(item.get("fixed_time")) and "day" in current

    card = Card(
        lesson_id=lesson.id,
        ordinal=ordinal,
        fixed_day_id=look.days[current["day"]].id if fixed else None,
        fixed_period_id=look.periods[current["start_period"]].id if fixed else None,
        # Every fixed card in our data is fixed because another department
        # decides when it happens.
        fixed_reason="external" if fixed else None,
    )
    db.add(card)
    return card


def _insert_lessons(db: Session, data: dict[str, Any], look: _Lookups) -> dict[str, Card]:
    """Write one lesson per bucket and return the cards by their file id."""
    pools = set(data["room_pools"])
    cards: dict[str, Card] = {}

    for bucket in _lesson_buckets(data):
        first = bucket[0]
        mode, target = _room_need(first, pools)

        lesson = Lesson(
            course_id=look.courses[first["course"]].id,
            length_periods=first["length_periods"],
            per_week=len(bucket),
            week_pattern=_week_pattern(first["weeks"]),
            room_mode=mode,
            room_group_id=look.room_groups[target].id if mode == "group" else None,
            fixed_room_id=look.rooms[target].id if mode == "fixed" else None,
            allow_same_day=bool(first.get("is_project_slot")),
            note=_note(bucket),
            needs_confirmation=_confirmation(bucket),
        )
        db.add(lesson)
        db.flush()

        for code in first.get("teachers", []):
            db.add(LessonTeacher(lesson_id=lesson.id, teacher_id=look.teachers[code].id))

        for audience in first.get("audience", []):
            group = look.class_groups.get((audience["class"], audience.get("group")))
            db.add(
                LessonAudience(
                    lesson_id=lesson.id,
                    class_id=look.classes[audience["class"]].id,
                    group_id=group.id if group is not None else None,
                )
            )

        for ordinal, item in enumerate(bucket, start=1):
            cards[item["id"]] = _new_card(db, lesson, ordinal, item, look)
        db.flush()

    return cards


def _external_days_off(data: dict[str, Any], day_names: list[str]) -> list[tuple]:
    """A part-time teacher is away on the days they do not teach today.

    This is an assumption, not something the department told us; it is written
    down in the data file next to the days themselves.
    """
    allowed = (
        data.get("assumed_constraints", {}).get("external_teacher_allowed_days", {}).get("days", {})
    )
    return [
        (code, day, None, "unavailable", "Not in the department on this day")
        for code, days in allowed.items()
        for day in day_names
        if day not in days
    ]


def _listed_time_off(data: dict[str, Any]) -> list[tuple]:
    """The cells a file states outright in its "time_off" list."""
    return [
        (
            item["entity_id"],
            item["day"],
            period,
            item.get("status", "unavailable"),
            item.get("reason"),
        )
        for item in data.get("time_off", [])
        if item.get("entity_type") == "teacher"
        for period in (item.get("periods") or [None])
    ]


def _insert_time_off(db: Session, data: dict[str, Any], look: _Lookups) -> int:
    """Write the unavailable and preferred cells, one row per day and period."""
    day_names = [day.short_name for day in look.days.values() if day.is_active]
    wanted = _external_days_off(data, day_names) + _listed_time_off(data)

    written: set[tuple[int, int, int]] = set()
    for code, day_name, number, status, reason in wanted:
        teacher = look.teachers.get(code)
        day = look.days.get(day_name)
        if teacher is None or day is None:
            continue

        # No period means the whole day is off, so every period gets a row.
        numbers = [number] if number is not None else sorted(look.periods)
        for one in numbers:
            period = look.periods[one]
            key = (teacher.id, day.id, period.id)
            if key in written:
                continue
            written.add(key)
            db.add(
                TimeOff(
                    teacher_id=teacher.id,
                    day_id=day.id,
                    period_id=period.id,
                    status=status,
                    reason=reason,
                )
            )

    db.flush()
    return len(written)


def _insert_current_routine(
    db: Session, data: dict[str, Any], cards: dict[str, Card], look: _Lookups
) -> RoutineVersion | None:
    """Store the routine the file arrives with as the first draft version."""
    placed = [item for item in data["lessons"] if (item.get("current") or {}).get("day")]
    if not placed:
        return None

    version = RoutineVersion(
        name=data.get("current_routine_name", DEFAULT_CURRENT_ROUTINE_NAME),
        status="draft",
        source="import",
    )
    db.add(version)
    db.flush()

    for item in placed:
        current = item["current"]
        room = look.rooms.get(current.get("room"))
        db.add(
            Placement(
                version_id=version.id,
                card_id=cards[item["id"]].id,
                day_id=look.days[current["day"]].id,
                period_id=look.periods[current["start_period"]].id,
                room_id=room.id if room is not None else None,
            )
        )

    db.flush()
    return version


def _insert_accounts(db: Session, data: dict[str, Any], look: _Lookups) -> int:
    """Create the teacher accounts a file asks for, for demonstrations.

    The password is the one from FIRST_ADMIN_PASSWORD and has to be replaced
    at the first sign-in, so no second secret is introduced anywhere.
    """
    made = 0
    for item in data.get("accounts", []):
        teacher = look.teachers.get(item["teacher"])
        if teacher is None:
            continue
        db.add(
            User(
                email=item["email"].strip().lower(),
                full_name=item.get("full_name") or teacher.name,
                role="teacher",
                teacher_id=teacher.id,
                password_hash=hash_password(settings.first_admin_password),
                must_change_password=True,
            )
        )
        made += 1
    db.flush()
    return made


def load_dataset(db: Session, path: str | Path) -> dict[str, int]:
    """Fill an empty database from one data file and report what was written.

    A database that already holds teachers is refused, so a real routine can
    never be mixed with demo data, and running this twice changes nothing.
    """
    if db.scalars(select(Teacher)).first() is not None:
        raise DatasetRefused("This database already holds teachers, so nothing was loaded.")

    with Path(path).open(encoding="utf-8") as file:
        data: dict[str, Any] = json.load(file)

    days = {day.short_name: day for day in db.scalars(select(Day)).all()}
    periods = {period.number: period for period in db.scalars(select(Period)).all()}
    _check_grid(data, days, periods)

    teachers = _insert_teachers(db, data)
    room_groups, rooms = _insert_rooms(db, data)
    classes, class_groups = _insert_classes(db, data)
    courses = _insert_courses(db, data)
    look = _Lookups(
        days=days,
        periods=periods,
        teachers=teachers,
        room_groups=room_groups,
        rooms=rooms,
        classes=classes,
        class_groups=class_groups,
        courses=courses,
    )

    cards = _insert_lessons(db, data, look)
    cells = _insert_time_off(db, data, look)
    version = _insert_current_routine(db, data, cards, look)
    accounts = _insert_accounts(db, data, look)

    counts = {
        "teachers": len(teachers),
        "room_groups": len(room_groups),
        "rooms": len(rooms),
        "classes": len(classes),
        "courses": len(courses),
        "lessons": len(_lesson_buckets(data)),
        "cards": len(cards),
        "time_off": cells,
        "accounts": accounts,
        "placements": len(cards) if version is not None else 0,
    }
    log_activity(
        db,
        None,
        "data.seeded",
        f"Loaded a data set with {counts['cards']} cards into an empty database.",
        "routine",
        version.id if version is not None else None,
        detail=counts,
    )
    return counts


def load_configured_dataset(db: Session) -> None:
    """Load whatever SEED_DATA names, and say in the log what happened."""
    choice = settings.seed_data.strip().lower()
    if choice == "none":
        return

    if choice not in DATASETS:
        logger.warning("SEED_DATA=%s names no data set, so nothing was loaded.", choice)
        return

    try:
        counts = load_dataset(db, SEED_DATA_DIR / DATASETS[choice])
    except DatasetRefused as refusal:
        logger.info("%s", refusal)
        return

    db.commit()
    logger.info("Loaded the %s data set: %s.", choice, counts)


def bootstrap() -> None:
    """Prepare an empty database: the settings row, the account and the grid."""
    db = SessionLocal()
    try:
        ensure_settings_row(db)
        ensure_first_committee_account(db)
        ensure_default_grid(db)
        db.commit()
        load_configured_dataset(db)
    finally:
        db.close()


def load_named_dataset(name: str) -> None:
    """Load one data set by name, whatever SEED_DATA happens to say."""
    db = SessionLocal()
    try:
        counts = load_dataset(db, SEED_DATA_DIR / DATASETS[name])
        db.commit()
        logger.info("Loaded the %s data set: %s.", name, counts)
    except DatasetRefused as refusal:
        # Not an error: asking twice is how a member finds out the database is
        # already full, so say it plainly and leave every row alone.
        db.rollback()
        logger.info("%s", refusal)
    finally:
        db.close()


def main() -> None:
    """Read the command line and do what it asks."""
    parser = argparse.ArgumentParser(description="Load the rows a new database needs.")
    parser.add_argument(
        "--bootstrap",
        action="store_true",
        help="create the settings row, the first committee account and the grid",
    )
    parser.add_argument(
        "--dataset",
        choices=sorted(DATASETS),
        help="load this data set into an empty database",
    )
    arguments = parser.parse_args()

    logging.basicConfig(level=settings.log_level.upper())
    if arguments.bootstrap:
        bootstrap()
    if arguments.dataset:
        load_named_dataset(arguments.dataset)


if __name__ == "__main__":
    main()
