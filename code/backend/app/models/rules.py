"""Configurable hard constraints and soft preferences."""

from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, SmallInteger, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ConstraintSetting(Base):
    """One configurable solver rule."""

    __tablename__ = "constraint_settings"
    __table_args__ = (
        CheckConstraint("kind IN ('hard', 'soft')", name="ck_constraint_settings_kind"),
        CheckConstraint(
            "(kind = 'hard' AND weight IS NULL) OR "
            "(kind = 'soft' AND weight BETWEEN 0 AND 10)",
            name="ck_constraint_settings_weight",
        ),
    )

    code: Mapped[str] = mapped_column(Text, primary_key=True)
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False)
    weight: Mapped[int | None] = mapped_column(SmallInteger)
    params: Mapped[dict] = mapped_column(
        JSONB, nullable=False, server_default="'{}'::jsonb"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
