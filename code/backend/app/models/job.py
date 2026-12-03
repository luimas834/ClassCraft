"""Background generation and explanation jobs."""

from datetime import datetime

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class GenerationJob(Base):
    """One solver task requested by a committee member."""

    __tablename__ = "generation_jobs"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('generate', 'explain', 'repair')",
            name="ck_generation_jobs_kind",
        ),
        CheckConstraint(
            "status IN ('queued', 'running', 'finished', 'failed', 'cancelled')",
            name="ck_generation_jobs_status",
        ),
        CheckConstraint(
            "outcome IS NULL OR outcome IN "
            "('optimal', 'feasible', 'infeasible', 'no_solution')",
            name="ck_generation_jobs_outcome",
        ),
        CheckConstraint(
            "time_limit_seconds BETWEEN 10 AND 600",
            name="ck_generation_jobs_time_limit",
        ),
        CheckConstraint(
            "stop_mode IS NULL OR stop_mode IN ('keep', 'discard')",
            name="ck_generation_jobs_stop_mode",
        ),
        Index(
            "uq_generation_jobs_one_active",
            text("(1)"),
            unique=True,
            postgresql_where=text("status IN ('queued', 'running')"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    outcome: Mapped[str | None] = mapped_column(Text)
    time_limit_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    base_version_id: Mapped[int | None] = mapped_column(
        ForeignKey("routine_versions.id")
    )
    result_version_id: Mapped[int | None] = mapped_column(
        ForeignKey("routine_versions.id")
    )
    params: Mapped[dict] = mapped_column(JSONB, nullable=False)
    progress: Mapped[dict] = mapped_column(
        JSONB, nullable=False, server_default="'{}'::jsonb"
    )
    explanation: Mapped[dict | None] = mapped_column(JSON)
    repair_summary: Mapped[dict | None] = mapped_column(JSON)
    stop_mode: Mapped[str | None] = mapped_column(Text)
    error: Mapped[str | None] = mapped_column(Text)
    requested_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    heartbeat_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
