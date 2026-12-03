"""Routine versions and their scheduled card placements."""

from datetime import datetime

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class RoutineVersion(Base):
    """A named version of a complete routine."""

    __tablename__ = "routine_versions"
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'published', 'archived')",
            name="ck_routine_versions_status",
        ),
        CheckConstraint(
            "source IN ('generated', 'manual', 'repair', 'copy', 'import')",
            name="ck_routine_versions_source",
        ),
        CheckConstraint("revision >= 0", name="ck_routine_versions_revision"),
        Index(
            "uq_routine_versions_one_published",
            "status",
            unique=True,
            postgresql_where=text("status = 'published'"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        unique=True,
        server_default=text("nextval('routine_version_number_seq'::regclass)"),
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(Text, nullable=False)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("routine_versions.id"))
    job_id: Mapped[int | None] = mapped_column(ForeignKey("generation_jobs.id"))
    revision: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    score: Mapped[int | None] = mapped_column(Integer)
    score_detail: Mapped[dict | None] = mapped_column(JSON)
    snapshot: Mapped[dict | None] = mapped_column(JSON)
    note: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    published_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Placement(Base):
    """The position and room assigned to one card in one routine version."""

    __tablename__ = "placements"
    __table_args__ = (
        UniqueConstraint("version_id", "card_id", name="uq_placements_version_card"),
        Index("ix_placements_version_id", "version_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    version_id: Mapped[int] = mapped_column(
        ForeignKey("routine_versions.id", ondelete="CASCADE"), nullable=False
    )
    card_id: Mapped[int] = mapped_column(
        ForeignKey("cards.id", ondelete="CASCADE"), nullable=False
    )
    day_id: Mapped[int] = mapped_column(ForeignKey("days.id"), nullable=False)
    period_id: Mapped[int] = mapped_column(ForeignKey("periods.id"), nullable=False)
    room_id: Mapped[int | None] = mapped_column(ForeignKey("rooms.id"))
    is_locked: Mapped[bool] = mapped_column(
        nullable=False, server_default="false"
    )
