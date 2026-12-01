"""The one settings row.
The names printed on the routine, and the availability window for teachers.
"""

from datetime import date, datetime

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

# There is only ever one settings row, and it always has this id.
SETTINGS_ID = 1


class AppSettings(Base):
    """Department-wide settings. Exactly one row, enforced by the database."""

    __tablename__ = "app_settings"
    __table_args__ = (
        # A CHECK, not a habit: the database itself refuses a second row.
        CheckConstraint("id = 1", name="app_settings_single_row"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    institution_name: Mapped[str] = mapped_column(
        String(200), nullable=False, server_default="Islamic University of Technology"
    )
    department_name: Mapped[str] = mapped_column(
        String(200), nullable=False, server_default="Department of CSE"
    )
    semester_name: Mapped[str] = mapped_column(
        String(200), nullable=False, server_default="Current semester"
    )
    week_a_label: Mapped[str] = mapped_column(String(50), nullable=False, server_default="Week A")
    week_b_label: Mapped[str] = mapped_column(String(50), nullable=False, server_default="Week B")
    availability_window_open: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    availability_deadline: Mapped[date | None] = mapped_column(Date, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
