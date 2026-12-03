"""Request and response shapes for lessons, cards and weekly occurrences."""

from pydantic import BaseModel, Field, field_validator


class LessonAudienceIn(BaseModel):
    """A class or one of its groups attending a lesson."""

    class_id: int
    group_id: int | None = None


class LessonIn(BaseModel):
    """The complete lesson form sent by the committee."""

    course_id: int
    teacher_ids: list[int] = Field(default_factory=list)
    audiences: list[LessonAudienceIn]
    length_periods: int
    per_week: int
    week_pattern: str = "all"
    room_mode: str
    room_group_id: int | None = None
    fixed_room_id: int | None = None
    allow_same_day: bool = False
    note: str | None = None

    @field_validator("length_periods")
    @classmethod
    def length_valid(cls, value: int) -> int:
        if value not in (1, 2, 3):
            raise ValueError("Choose 1, 2 or 3 periods.")
        return value

    @field_validator("per_week")
    @classmethod
    def per_week_valid(cls, value: int) -> int:
        if not 1 <= value <= 10:
            raise ValueError("Enter a number from 1 to 10.")
        return value

    @field_validator("week_pattern")
    @classmethod
    def week_valid(cls, value: str) -> str:
        if value not in ("all", "A", "B"):
            raise ValueError("Choose Every week, Week A or Week B.")
        return value

    @field_validator("room_mode")
    @classmethod
    def room_mode_valid(cls, value: str) -> str:
        if value not in ("group", "fixed", "none"):
            raise ValueError("Choose a room mode.")
        return value

    @field_validator("note")
    @classmethod
    def note_valid(cls, value: str | None) -> str | None:
        if value is not None and len(value) > 300:
            raise ValueError("Use at most 300 characters.")
        return value


class LessonTeacherOut(BaseModel):
    id: int
    code: str
    name: str


class LessonAudienceOut(BaseModel):
    class_id: int
    class_code: str
    class_name: str
    group_id: int | None
    group_name: str | None


class CardOut(BaseModel):
    id: int
    ordinal: int
    fixed_day_id: int | None
    fixed_period_id: int | None
    fixed_reason: str | None


class LessonOut(BaseModel):
    id: int
    course: dict
    teacher_ids: list[int]
    teachers: list[LessonTeacherOut]
    audiences: list[LessonAudienceOut]
    length_periods: int
    per_week: int
    week_pattern: str
    room_mode: str
    room_group_id: int | None
    room_group_name: str | None
    fixed_room_id: int | None
    fixed_room_name: str | None
    allow_same_day: bool
    note: str | None
    needs_confirmation: str | None
    cards: list[CardOut]
    removed_placements: int = 0


class FixedCardIn(BaseModel):
    day_id: int
    period_id: int
    reason: str

    @field_validator("reason")
    @classmethod
    def reason_valid(cls, value: str) -> str:
        if value not in ("external", "committee"):
            raise ValueError("Choose external or committee.")
        return value
