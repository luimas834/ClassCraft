"""The accounts table.
Two roles only: a committee member does everything, a teacher sees their own routine.
"""

from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

ROLES = ("committee", "teacher")


class User(Base):
    """One signed-in account. Students have no account at all."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role in ('committee', 'teacher')", name="users_role_allowed"),
        CheckConstraint(
            "char_length(full_name) between 2 and 100",
            name="users_full_name_length",
        ),
        # A teacher account is useless without the teacher it belongs to.
        CheckConstraint(
            "role <> 'teacher' or teacher_id is not null",
            name="users_teacher_needs_teacher_id",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Stored in lower case so two spellings of one address cannot both sign up.
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    # The foreign key to teachers is added in migration 0002, with that table.
    teacher_id: Mapped[int | None] = mapped_column(Integer, unique=True, nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    must_change_password: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
