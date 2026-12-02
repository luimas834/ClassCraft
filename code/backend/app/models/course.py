"""The courses table.
A course is the subject taught; a lesson says who teaches it to whom and when.
"""

from sqlalchemy import CheckConstraint, Integer, SmallInteger, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

COURSE_KINDS = ("theory", "lab", "other")

# How many colours the palette of Part 7.1 holds.
COLOUR_COUNT = 12


class Course(Base):
    """One course of the semester."""

    __tablename__ = "courses"
    __table_args__ = (
        CheckConstraint("kind in ('theory', 'lab', 'other')", name="courses_kind_allowed"),
        CheckConstraint("char_length(code) between 1 and 30", name="courses_code_length"),
        CheckConstraint(
            f"colour is null or (colour between 0 and {COLOUR_COUNT - 1})",
            name="courses_colour_range",
        ),
        UniqueConstraint("code", name="courses_code_key"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    title: Mapped[str | None] = mapped_column(String(120), nullable=True)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    # Null means the colour is worked out from the code, so the committee does
    # not have to pick one for every course.
    colour: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
