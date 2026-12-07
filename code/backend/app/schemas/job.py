"""Request schemas for background solver jobs."""

from pydantic import BaseModel, Field, field_validator

# The three things a job can be asked to do. Only "generate" runs today;
# "explain" and "repair" arrive with IT-51 and IT-61.
JOB_KINDS = ("generate", "explain", "repair")

# Part 3.3: a search shorter than ten seconds finds nothing useful, and one
# longer than ten minutes is never what a committee member meant to ask for.
MIN_TIME_LIMIT = 10
MAX_TIME_LIMIT = 600


class JobCreate(BaseModel):
    """What the Generate screen sends when the committee presses Generate."""

    kind: str = "generate"
    time_limit_seconds: int = 60
    base_version_id: int | None = None
    use_preferences: bool = True

    @field_validator("kind")
    @classmethod
    def known_kind(cls, value: str) -> str:
        if value not in JOB_KINDS:
            raise ValueError("Choose generate, explain or repair.")
        return value

    @field_validator("time_limit_seconds")
    @classmethod
    def sensible_time_limit(cls, value: int) -> int:
        if value < MIN_TIME_LIMIT or value > MAX_TIME_LIMIT:
            raise ValueError(
                f"Choose a time limit between {MIN_TIME_LIMIT} and {MAX_TIME_LIMIT} seconds."
            )
        return value


class JobStop(BaseModel):
    """Which of the two ways to end a running search was chosen."""

    mode: str = Field(default="keep")

    @field_validator("mode")
    @classmethod
    def known_mode(cls, value: str) -> str:
        if value not in ("keep", "discard"):
            raise ValueError("Choose keep or discard.")
        return value
