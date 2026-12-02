"""The accounts table.
Two roles only: a committee member does everything, a teacher sees their own routine.
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.teacher import Teacher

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
    # The foreign key itself is added by migration 0002, which creates the
    # teachers table; migration 0001 could not point at it yet.
    teacher_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("teachers.id", ondelete="RESTRICT"), unique=True, nullable=True
    )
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

    # Loaded with the account, because the Users screen always names the
    # teacher behind a teacher account.
    #
    # Two foreign keys join these tables: this one, and the
    # teachers.availability_submitted_by column that records who filled the
    # availability in. foreign_keys says which of the two this is.
    teacher: Mapped["Teacher | None"] = relationship(lazy="joined", foreign_keys=[teacher_id])
