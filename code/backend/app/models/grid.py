"""The period grid: the days of the week and the periods of a day.
A slot is one pair (day, period); every lesson is placed in a slot.
"""

from datetime import time

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Integer,
    SmallInteger,
    String,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

# A grid may not grow past this, because a routine page has to stay printable.
MAX_PERIODS = 12


class Day(Base):
    """One day of the teaching week."""

    __tablename__ = "days"
    __table_args__ = (
        CheckConstraint("char_length(name) between 2 and 20", name="days_name_length"),
        CheckConstraint("char_length(short_name) between 2 and 4", name="days_short_name_length"),
        # Both are deferrable: PUT /grid/days rewrites the whole list in one
        # pass, so two rows may briefly share a name or a position. PostgreSQL
        # then checks each rule once, at the end of the transaction.
        UniqueConstraint("name", name="days_name_key", deferrable=True, initially="IMMEDIATE"),
        UniqueConstraint(
            "sort_order", name="days_sort_order_key", deferrable=True, initially="IMMEDIATE"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(20), nullable=False)
    # The three or four letters printed in a narrow grid column: Mon, Tue.
    short_name: Mapped[str] = mapped_column(String(4), nullable=False)
    # 1 is the leftmost column of the routine.
    sort_order: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    # An inactive day stays in the table but holds no lessons, so a department
    # that later teaches on Saturday only switches it back on.
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")


class Period(Base):
    """One teaching period, the same on every day."""

    __tablename__ = "periods"
    __table_args__ = (
        CheckConstraint(f"number between 1 and {MAX_PERIODS}", name="periods_number_range"),
        CheckConstraint("end_time > start_time", name="periods_end_after_start"),
        # Deferrable for the same reason as days.sort_order.
        UniqueConstraint(
            "number", name="periods_number_key", deferrable=True, initially="IMMEDIATE"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # 1 is the first period of the day; the numbers follow the clock.
    number: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    # A lesson of two or more periods may begin here. Rule H4 uses this.
    starts_block: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    # A break such as lunch follows; no lesson may run across it. Rule H4.
    break_after: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
