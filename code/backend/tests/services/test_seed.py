"""Tests for the two seed data sets and the loader that reads them."""

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    Card,
    Course,
    Group,
    Klass,
    Lesson,
    Placement,
    Room,
    RoomGroup,
    RoutineVersion,
    Teacher,
    TimeOff,
    User,
)
from app.services.seed import (
    DATASETS,
    SEED_DATA_DIR,
    DatasetRefused,
    ensure_default_grid,
    load_dataset,
)
from solver.loader_json import load_problem
from solver.solve import solve
from solver.validator import validate

DEMO = SEED_DATA_DIR / DATASETS["demo"]
IUT = SEED_DATA_DIR / DATASETS["iut"]


def count(db: Session, model) -> int:
    """How many rows of one table are there."""
    return db.scalar(select(func.count()).select_from(model)) or 0


def test_the_demo_set_solves_on_its_own() -> None:
    """The demo data must be solvable, or no demo can ever be shown."""
    problem, _ = load_problem(DEMO)
    result = solve(problem, time_limit=20.0, workers=2)

    assert result.outcome in ("optimal", "feasible")
    assert len(result.placements) == len(problem.cards)


def test_the_routine_the_demo_set_arrives_with_breaks_no_rule() -> None:
    """The stored demo routine is a valid routine, not just any arrangement."""
    problem, placements = load_problem(DEMO)

    assert len(placements) == 30
    assert validate(problem, placements, problem.settings) == []


def test_the_demo_set_loads_with_the_content_part_4_4_describes(db: Session) -> None:
    ensure_default_grid(db)
    counts = load_dataset(db, DEMO)

    assert counts["teachers"] == 6
    assert counts["rooms"] == 5
    assert counts["classes"] == 3
    assert counts["courses"] == 8
    assert counts["lessons"] == 20
    assert counts["cards"] == 30


def test_the_demo_set_brings_a_teacher_account(db: Session) -> None:
    ensure_default_grid(db)
    load_dataset(db, DEMO)

    account = db.scalars(select(User).where(User.role == "teacher")).one()
    assert account.email == "teacher@example.edu"
    assert account.teacher_id is not None
    # A demo password is still a password: it has to be replaced at once.
    assert account.must_change_password is True


def test_the_demo_set_has_one_class_split_into_two_groups(db: Session) -> None:
    ensure_default_grid(db)
    load_dataset(db, DEMO)

    split = db.scalars(select(Klass).where(Klass.code == "D1")).one()
    divisions = split.divisions
    assert len(divisions) == 1
    assert sorted(group.name for group in divisions[0].groups) == ["A", "B"]


def test_the_demo_set_has_an_alternate_week_lab_pair(db: Session) -> None:
    ensure_default_grid(db)
    load_dataset(db, DEMO)

    patterns = db.scalars(
        select(Lesson.week_pattern).where(Lesson.week_pattern != "all").order_by(Lesson.id)
    ).all()
    assert sorted(patterns) == ["A", "B"]


def test_the_demo_set_marks_time_off_for_two_teachers(db: Session) -> None:
    """Part 4.4 asks for two teachers who are away for part of the week."""
    ensure_default_grid(db)
    load_dataset(db, DEMO)

    away = db.scalars(
        select(TimeOff.teacher_id).where(TimeOff.status == "unavailable").distinct()
    ).all()
    assert len(away) == 2


def test_the_demo_set_also_has_one_preferred_cell(db: Session) -> None:
    """The third cell look of the time-off grid needs data to show as well."""
    ensure_default_grid(db)
    load_dataset(db, DEMO)

    preferred = db.scalars(select(TimeOff).where(TimeOff.status == "preferred")).all()
    assert len(preferred) == 1


def test_the_iut_set_loads_with_the_counts_of_part_4_4(db: Session) -> None:
    """The real routine must arrive whole; these are the numbers of Part 4.4."""
    ensure_default_grid(db)
    counts = load_dataset(db, IUT)

    assert counts["teachers"] == 58
    assert counts["rooms"] == 31
    assert counts["room_groups"] == 2
    assert counts["classes"] == 27
    assert counts["courses"] == 96
    assert counts["cards"] == 307

    assert count(db, Teacher) == 58
    assert count(db, Room) == 31
    assert count(db, RoomGroup) == 2
    assert count(db, Klass) == 27
    assert count(db, Course) == 96
    assert count(db, Card) == 307


def test_the_iut_set_marks_the_fixed_and_unsure_lessons(db: Session) -> None:
    ensure_default_grid(db)
    load_dataset(db, IUT)

    fixed_cards = db.scalar(select(func.count(Card.id)).where(Card.fixed_day_id.is_not(None)))
    unsure_lessons = db.scalar(
        select(func.count(Lesson.id)).where(Lesson.needs_confirmation.is_not(None))
    )

    assert fixed_cards == 18
    assert unsure_lessons == 12


def test_the_iut_set_stores_todays_routine_as_the_first_version(db: Session) -> None:
    ensure_default_grid(db)
    load_dataset(db, IUT)

    version = db.scalars(select(RoutineVersion)).one()
    assert version.name == "Current routine (from aSc)"
    assert version.status == "draft"
    assert version.source == "import"

    placed = db.scalar(select(func.count(Placement.id)).where(Placement.version_id == version.id))
    assert placed == 307


def test_the_iut_project_slots_may_repeat_on_one_day(db: Session) -> None:
    """A project slot is the one lesson allowed twice in a day (rule H9)."""
    ensure_default_grid(db)
    load_dataset(db, IUT)

    same_day = db.scalar(select(func.count(Lesson.id)).where(Lesson.allow_same_day.is_(True)))
    assert same_day == 10


def test_the_iut_set_gives_the_part_time_teachers_time_off(db: Session) -> None:
    ensure_default_grid(db)
    load_dataset(db, IUT)

    external = db.scalars(select(Teacher.id).where(Teacher.is_external.is_(True))).all()
    with_time_off = db.scalars(select(TimeOff.teacher_id).distinct()).all()

    assert external
    assert set(with_time_off) <= set(external)


def test_loading_a_second_time_changes_nothing(db: Session) -> None:
    ensure_default_grid(db)
    load_dataset(db, DEMO)

    before = (count(db, Teacher), count(db, Lesson), count(db, Card), count(db, Placement))

    with pytest.raises(DatasetRefused):
        load_dataset(db, DEMO)

    after = (count(db, Teacher), count(db, Lesson), count(db, Card), count(db, Placement))
    assert after == before


def test_a_database_with_teachers_is_refused(db: Session, make_teacher) -> None:
    ensure_default_grid(db)
    make_teacher(code="ZZ", name="Someone Already Here")

    with pytest.raises(DatasetRefused):
        load_dataset(db, DEMO)


def test_a_grid_without_the_needed_periods_is_refused(db: Session, make_day, make_period) -> None:
    """A half-built grid is refused instead of losing half the lessons."""
    make_day(name="Monday", short_name="Mon", sort_order=1)
    make_period(number=1)

    with pytest.raises(DatasetRefused) as refusal:
        load_dataset(db, DEMO)

    assert "does not match" in str(refusal.value)


def test_every_group_of_the_demo_set_belongs_to_a_class(db: Session) -> None:
    """A group with no class would make a lesson impossible to place."""
    ensure_default_grid(db)
    load_dataset(db, DEMO)

    groups = db.scalars(select(Group)).all()
    assert groups
    for group in groups:
        assert group.division is not None
        assert group.division.klass is not None
