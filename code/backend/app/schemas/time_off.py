"""Time-off grid requests and responses."""

from pydantic import BaseModel, field_validator


class TimeOffCellIn(BaseModel):
    """One unavailable or preferred cell in the weekly grid."""

    day_id: int
    period_id: int
    status: str
    reason: str | None = None

    @field_validator("status")
    @classmethod
    def status_valid(cls, value: str) -> str:
        if value not in ("unavailable", "preferred"):
            raise ValueError("Choose unavailable or preferred.")
        return value

    @field_validator("reason")
    @classmethod
    def reason_valid(cls, value: str | None) -> str | None:
        if value is not None and len(value) > 100:
            raise ValueError("Use at most 100 characters.")
        return value


class TimeOffReplaceIn(BaseModel):
    """The complete replacement grid for one owner."""

    cells: list[TimeOffCellIn]


class TimeOffOut(BaseModel):
    """One owner's saved grid."""

    owner: str
    id: int
    cells: list[dict]
    submitted_at: object | None = None


class TimeOffSummaryOut(BaseModel):
    """Counts shown beside one owner in the left-hand list."""

    id: int
    label: str
    unavailable: int
    preferred: int
    submitted_at: object | None = None
