"""The period grid: which days the week has and which periods a day has.
Everyone signed in may read the grid; only the committee may change it.
"""

from fastapi import APIRouter
from sqlalchemy import select

from app import errors
from app.audit import log_activity
from app.database import defer_unique
from app.deps import ActiveUser, CommitteeUser, DbSession
from app.models import MAX_PERIODS, Day, Period
from app.schemas.grid import DayIn, DayOut, GridOut, PeriodIn, PeriodOut

router = APIRouter(prefix="/grid", tags=["grid"])

AT_LEAST_ONE_DAY = "Keep at least one day."
AT_LEAST_ONE_PERIOD = "Keep at least one period."
DAY_NAME_TWICE = "Day names must be different."
END_BEFORE_START = "The end time must be after the start time."


def count_day_uses(db: DbSession, day_id: int) -> int:
    """How many placed or fixed cards sit on this day.

    Cards arrive in IT-18 and placements in IT-19, so the honest answer is
    zero until then.
    """
    return 0


def count_period_uses(db: DbSession, period_id: int) -> int:
    """How many cards or time-off cells use this period. Zero until IT-18."""
    return 0


def check_day_names_differ(items: list[DayIn]) -> None:
    """Two days of one week may not carry the same name."""
    seen: set[str] = set()
    for index, item in enumerate(items):
        key = item.name.lower()
        if key in seen:
            raise errors.validation_error({f"{index}.name": DAY_NAME_TWICE})
        seen.add(key)


def check_times(items: list[PeriodIn]) -> None:
    """Each period ends after it starts, and the periods follow one another.

    The list arrives in the order of the day, so comparing each period with
    the one before it finds both an overlap and a list out of time order.
    """
    for index, item in enumerate(items):
        if item.end_time <= item.start_time:
            raise errors.validation_error({f"{index}.end_time": END_BEFORE_START})

    for index in range(1, len(items)):
        earlier, later = items[index - 1], items[index]
        if later.start_time < earlier.end_time:
            # The numbers are the periods' own numbers, which are their
            # positions in the list counted from one.
            raise errors.validation_error(
                {f"{index}.start_time": f"Period {index + 1} overlaps period {index}."}
            )


def known_rows(db: DbSession, model: type, ids: set[int], missing: str) -> dict[int, object]:
    """Every row of that table, after checking that each given id exists."""
    rows = {row.id: row for row in db.scalars(select(model)).all()}
    for row_id in ids:
        if row_id not in rows:
            raise errors.not_found(missing)
    return rows


@router.get("", response_model=GridOut)
def read_grid(db: DbSession, user: ActiveUser) -> GridOut:
    """The whole grid: the days in their order and the periods in theirs."""
    days = db.scalars(select(Day).order_by(Day.sort_order)).all()
    periods = db.scalars(select(Period).order_by(Period.number)).all()
    return GridOut(
        days=[DayOut.model_validate(day) for day in days],
        periods=[PeriodOut.model_validate(period) for period in periods],
    )


def remove_day(db: DbSession, day: Day) -> None:
    """Delete a day the new list leaves out, unless cards still sit on it."""
    used = count_day_uses(db, day.id)
    if used:
        raise errors.in_use(f"{day.name} is used by {used} placed or fixed cards.")
    db.delete(day)


def write_day(db: DbSession, existing: dict, item: DayIn, position: int) -> Day:
    """Add or update one day and give it its place in the week."""
    if item.id is None:
        day = Day(
            name=item.name,
            short_name=item.short_name,
            sort_order=position,
            is_active=item.is_active,
        )
        db.add(day)
        return day

    day = existing[item.id]
    # Switching a day off takes its cards away, so it is refused the same way
    # as removing the day altogether.
    if day.is_active and not item.is_active:
        used = count_day_uses(db, day.id)
        if used:
            raise errors.in_use(f"{day.name} is used by {used} placed or fixed cards.")

    day.name = item.name
    day.short_name = item.short_name
    day.sort_order = position
    day.is_active = item.is_active
    return day


@router.put("/days", response_model=list[DayOut])
def replace_days(body: list[DayIn], db: DbSession, committee: CommitteeUser) -> list[DayOut]:
    """Rewrite the days. The order of the list is the order of the week."""
    if not any(item.is_active for item in body):
        raise errors.validation_error({"days": AT_LEAST_ONE_DAY})
    check_day_names_differ(body)

    kept = {item.id for item in body if item.id is not None}
    existing = known_rows(db, Day, kept, "One of these days was not found.")
    for day_id, day in existing.items():
        if day_id not in kept:
            remove_day(db, day)
    db.flush()

    # Every row gets a new place in one pass, so two rows may briefly share a
    # name or a position. PostgreSQL checks both rules when the change is done.
    defer_unique(db, "days_name_key", "days_sort_order_key")
    rows = [write_day(db, existing, item, index + 1) for index, item in enumerate(body)]
    db.flush()

    log_activity(db, committee, "grid.days_changed", f"Changed the week to {len(rows)} days.")
    db.commit()
    return [DayOut.model_validate(day) for day in rows]


def remove_period(db: DbSession, period: Period) -> None:
    """Delete a period the new list leaves out, unless something uses it."""
    used = count_period_uses(db, period.id)
    if used:
        raise errors.in_use(f"Period {period.number} is used by {used} cards or time-off cells.")
    db.delete(period)


def write_period(db: DbSession, existing: dict, item: PeriodIn, number: int) -> Period:
    """Add or update one period and give it its number."""
    if item.id is None:
        period = Period(number=number)
        db.add(period)
    else:
        period = existing[item.id]
        period.number = number

    period.start_time = item.start_time
    period.end_time = item.end_time
    period.starts_block = item.starts_block
    period.break_after = item.break_after
    return period


@router.put("/periods", response_model=list[PeriodOut])
def replace_periods(
    body: list[PeriodIn], db: DbSession, committee: CommitteeUser
) -> list[PeriodOut]:
    """Rewrite the periods. The numbers come from the order of the list."""
    if not body:
        raise errors.validation_error({"periods": AT_LEAST_ONE_PERIOD})
    if len(body) > MAX_PERIODS:
        raise errors.validation_error({"periods": f"At most {MAX_PERIODS} periods a day."})
    check_times(body)

    kept = {item.id for item in body if item.id is not None}
    existing = known_rows(db, Period, kept, "One of these periods was not found.")
    for period_id, period in existing.items():
        if period_id not in kept:
            remove_period(db, period)
    db.flush()

    # The same reason as for the days: the numbers are rewritten in one pass.
    defer_unique(db, "periods_number_key")
    rows = [write_period(db, existing, item, index + 1) for index, item in enumerate(body)]
    db.flush()

    log_activity(db, committee, "grid.periods_changed", f"Changed the day to {len(rows)} periods.")
    db.commit()
    return [PeriodOut.model_validate(period) for period in rows]
