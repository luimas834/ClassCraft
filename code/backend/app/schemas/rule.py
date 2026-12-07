"""Request schemas for the rules and the settings row."""

from datetime import date

from pydantic import BaseModel, field_validator

# Part 6.8: a weight runs from "not important" to "very important".
MIN_WEIGHT = 0
MAX_WEIGHT = 10

# How many periods in a row S4 may be asked to allow.
MIN_CONSECUTIVE = 1
MAX_CONSECUTIVE = 6


class RulePatch(BaseModel):
    """One change to one rule, from a switch, a slider or a number box."""

    enabled: bool | None = None
    weight: int | None = None
    params: dict | None = None

    @field_validator("weight")
    @classmethod
    def weight_in_range(cls, value: int | None) -> int | None:
        if value is not None and not MIN_WEIGHT <= value <= MAX_WEIGHT:
            raise ValueError(f"Enter a number from {MIN_WEIGHT} to {MAX_WEIGHT}.")
        return value

    @field_validator("params")
    @classmethod
    def known_params(cls, value: dict | None) -> dict | None:
        if value is None:
            return None
        limit = value.get("max_consecutive")
        if limit is not None and not MIN_CONSECUTIVE <= int(limit) <= MAX_CONSECUTIVE:
            raise ValueError(f"Enter a number from {MIN_CONSECUTIVE} to {MAX_CONSECUTIVE}.")
        return value


class SettingsPatch(BaseModel):
    """A change to the names printed on the routine, or to the window."""

    institution_name: str | None = None
    department_name: str | None = None
    semester_name: str | None = None
    week_a_label: str | None = None
    week_b_label: str | None = None
    availability_window_open: bool | None = None
    availability_deadline: date | None = None

    @field_validator(
        "institution_name",
        "department_name",
        "semester_name",
        "week_a_label",
        "week_b_label",
    )
    @classmethod
    def name_not_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Enter a name.")
        return cleaned

    @field_validator("availability_deadline")
    @classmethod
    def deadline_not_in_the_past(cls, value: date | None) -> date | None:
        if value is not None and value < date.today():
            raise ValueError("Choose a date that has not passed.")
        return value
