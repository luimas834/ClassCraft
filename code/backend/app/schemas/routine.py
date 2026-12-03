"""Request schemas for routine versions."""

from pydantic import BaseModel, Field, field_validator


class RoutineCreate(BaseModel):
    name: str = Field(min_length=1)
    copy_of: int | None = None

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Enter a routine name.")
        return value


class RoutinePatch(BaseModel):
    name: str | None = None
    note: str | None = None

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("Enter a routine name.")
        return value
