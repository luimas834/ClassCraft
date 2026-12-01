"""The teachers table.
A teacher is a person who teaches lessons; an account for them is optional.
"""

from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Teacher(Base):
    """One teacher of the department, or a stand-in for one not yet named."""

    __tablename__ = "teachers"
    __table_args__ = (
        CheckConstraint("char_length(code) between 1 and 8", name="teachers_code_length"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Stored upper case, so "aa" and "AA" cannot both exist.
    code: Mapped[str] = mapped_column(String(8), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    # A short printed label such as PT (part-time) or EEE (other department).
    tag: Mapped[str | None] = mapped_column(String(10), nullable=True)
    is_external: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    # True while the department knows a lesson needs a teacher but not who.
    is_placeholder: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    availability_submitted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    availability_submitted_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
