"""What the period grid endpoints accept and return.
The sentences come from Part 7.6, screen SCR-16.
"""

from datetime import time

from pydantic import BaseModel, ConfigDict, field_validator

DAY_NAME_MISSING = "Enter a day name."
SHORT_NAME_RULE = "Use 2 to 4 characters."


def check_day_name(value: str) -> str:
    """The printed name of a day, such as "Monday"."""
    cleaned = value.strip()
    if len(cleaned) < 2:
        raise ValueError(DAY_NAME_MISSING)
    if len(cleaned) > 20:
        raise ValueError("Use at most 20 characters.")
    return cleaned


def check_short_name(value: str) -> str:
    """The two to four letters a narrow grid column has room for."""
    cleaned = value.strip()
    if len(cleaned) < 2 or len(cleaned) > 4:
        raise ValueError(SHORT_NAME_RULE)
    return cleaned


class DayIn(BaseModel):
    """One row of the Days card. `id` is null for a day that is being added."""

    id: int | None = None
    name: str
    short_name: str
    is_active: bool = True

    @field_validator("name")
    @classmethod
    def name_is_usable(cls, value: str) -> str:
        return check_day_name(value)

    @field_validator("short_name")
    @classmethod
    def short_name_is_usable(cls, value: str) -> str:
        return check_short_name(value)


class DayOut(BaseModel):
    """One day, as the grid shows it. `sort_order` 1 is the first column."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    short_name: str
    sort_order: int
    is_active: bool


class PeriodIn(BaseModel):
    """One row of the Periods table. The number is given by the row's position."""

    id: int | None = None
    start_time: time
    end_time: time
    starts_block: bool = False
    break_after: bool = False


class PeriodOut(BaseModel):
    """One period, as the grid shows it."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    number: int
    start_time: time
    end_time: time
    starts_block: bool
    break_after: bool


class GridOut(BaseModel):
    """The whole grid: the days of the week and the periods of a day."""

    days: list[DayOut]
    periods: list[PeriodOut]
