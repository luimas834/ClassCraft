"""routines

Revision ID: fd4278466d43
Revises: 0004
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "fd4278466d43"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Routine version numbers are generated independently of row IDs.
    op.execute("CREATE SEQUENCE routine_version_number_seq START WITH 1")

    op.create_table(
        "constraint_settings",
        sa.Column("code", sa.Text(), primary_key=True),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("weight", sa.SmallInteger(), nullable=True),
        sa.Column(
            "params",
            sa.JSON().with_variant(postgresql.JSONB(), "postgresql"),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("updated_by", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "kind IN ('hard', 'soft')",
            name="ck_constraint_settings_kind",
        ),
        sa.CheckConstraint(
            "(kind = 'hard' AND weight IS NULL) OR "
            "(kind = 'soft' AND weight BETWEEN 0 AND 10)",
            name="ck_constraint_settings_weight",
        ),
        sa.ForeignKeyConstraint(
            ["updated_by"], ["users.id"], name="fk_constraint_settings_updated_by_users"
        ),
    )

    op.create_table(
        "routine_versions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "number",
            sa.Integer(),
            nullable=False,
            unique=True,
            server_default=sa.text(
                "nextval('routine_version_number_seq'::regclass)"
            ),
        ),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("parent_id", sa.Integer(), nullable=True),
        sa.Column("job_id", sa.Integer(), nullable=True),
        sa.Column("revision", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("score", sa.Integer(), nullable=True),
        sa.Column("score_detail", sa.JSON(), nullable=True),
        sa.Column("snapshot", sa.JSON(), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_by", sa.Integer(), nullable=True),
        sa.Column("published_by", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('draft', 'published', 'archived')",
            name="ck_routine_versions_status",
        ),
        sa.CheckConstraint(
            "source IN ('generated', 'manual', 'repair', 'copy', 'import')",
            name="ck_routine_versions_source",
        ),
        sa.CheckConstraint("revision >= 0", name="ck_routine_versions_revision"),
        sa.ForeignKeyConstraint(
            ["parent_id"],
            ["routine_versions.id"],
            name="fk_routine_versions_parent_id",
        ),
        sa.ForeignKeyConstraint(
            ["created_by"], ["users.id"], name="fk_routine_versions_created_by_users"
        ),
        sa.ForeignKeyConstraint(
            ["published_by"],
            ["users.id"],
            name="fk_routine_versions_published_by_users",
        ),
    )

    op.create_index(
        "uq_routine_versions_one_published",
        "routine_versions",
        ["status"],
        unique=True,
        postgresql_where=sa.text("status = 'published'"),
    )

    op.create_table(
        "generation_jobs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("outcome", sa.Text(), nullable=True),
        sa.Column("time_limit_seconds", sa.Integer(), nullable=False),
        sa.Column("base_version_id", sa.Integer(), nullable=True),
        sa.Column("result_version_id", sa.Integer(), nullable=True),
        sa.Column(
            "params",
            sa.JSON().with_variant(postgresql.JSONB(), "postgresql"),
            nullable=False,
        ),
        sa.Column(
            "progress",
            sa.JSON().with_variant(postgresql.JSONB(), "postgresql"),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("explanation", sa.JSON(), nullable=True),
        sa.Column("repair_summary", sa.JSON(), nullable=True),
        sa.Column("stop_mode", sa.Text(), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("requested_by", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("heartbeat_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "kind IN ('generate', 'explain', 'repair')",
            name="ck_generation_jobs_kind",
        ),
        sa.CheckConstraint(
            "status IN ('queued', 'running', 'finished', 'failed', 'cancelled')",
            name="ck_generation_jobs_status",
        ),
        sa.CheckConstraint(
            "outcome IS NULL OR outcome IN "
            "('optimal', 'feasible', 'infeasible', 'no_solution')",
            name="ck_generation_jobs_outcome",
        ),
        sa.CheckConstraint(
            "time_limit_seconds BETWEEN 10 AND 600",
            name="ck_generation_jobs_time_limit",
        ),
        sa.CheckConstraint(
            "stop_mode IS NULL OR stop_mode IN ('keep', 'discard')",
            name="ck_generation_jobs_stop_mode",
        ),
        sa.ForeignKeyConstraint(
            ["base_version_id"],
            ["routine_versions.id"],
            name="fk_generation_jobs_base_version",
        ),
        sa.ForeignKeyConstraint(
            ["result_version_id"],
            ["routine_versions.id"],
            name="fk_generation_jobs_result_version",
        ),
        sa.ForeignKeyConstraint(
            ["requested_by"], ["users.id"], name="fk_generation_jobs_requested_by_users"
        ),
    )

    # At most one queued/running job.
    op.create_index(
        "uq_generation_jobs_one_active",
        "generation_jobs",
        [sa.text("(1)")],
        unique=True,
        postgresql_where=sa.text("status IN ('queued', 'running')"),
    )

    # Complete the circular FK after both tables exist.
    op.create_foreign_key(
        "fk_routine_versions_job_id_generation_jobs",
        "routine_versions",
        "generation_jobs",
        ["job_id"],
        ["id"],
    )

    op.create_table(
        "placements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("version_id", sa.Integer(), nullable=False),
        sa.Column("card_id", sa.Integer(), nullable=False),
        sa.Column("day_id", sa.Integer(), nullable=False),
        sa.Column("period_id", sa.Integer(), nullable=False),
        sa.Column("room_id", sa.Integer(), nullable=True),
        sa.Column("is_locked", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.ForeignKeyConstraint(
            ["version_id"],
            ["routine_versions.id"],
            name="fk_placements_version_id_routine_versions",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["card_id"],
            ["cards.id"],
            name="fk_placements_card_id_cards",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["day_id"], ["days.id"], name="fk_placements_day_id_days"
        ),
        sa.ForeignKeyConstraint(
            ["period_id"], ["periods.id"], name="fk_placements_period_id_periods"
        ),
        sa.ForeignKeyConstraint(
            ["room_id"], ["rooms.id"], name="fk_placements_room_id_rooms"
        ),
        sa.UniqueConstraint(
            "version_id", "card_id", name="uq_placements_version_card"
        ),
    )

    op.create_index("ix_placements_version_id", "placements", ["version_id"])

    # Switchable hard rules and preferences.
    op.bulk_insert(
        sa.table(
            "constraint_settings",
            sa.column("code", sa.Text()),
            sa.column("kind", sa.Text()),
            sa.column("enabled", sa.Boolean()),
            sa.column("weight", sa.SmallInteger()),
            sa.column("params", sa.JSON()),
        ),
        [
            {"code": "H8", "kind": "hard", "enabled": True, "weight": None, "params": {}},
            {"code": "H9", "kind": "hard", "enabled": True, "weight": None, "params": {}},
            {"code": "H10", "kind": "hard", "enabled": True, "weight": None, "params": {}},
            {"code": "H12", "kind": "hard", "enabled": False, "weight": None, "params": {}},
            {"code": "S1", "kind": "soft", "enabled": True, "weight": 3, "params": {}},
            {"code": "S2", "kind": "soft", "enabled": True, "weight": 2, "params": {}},
            {"code": "S3", "kind": "soft", "enabled": True, "weight": 1, "params": {}},
            {
                "code": "S4",
                "kind": "soft",
                "enabled": True,
                "weight": 2,
                "params": {"max_consecutive": 3},
            },
        ],
    )


def downgrade() -> None:
    op.drop_index("ix_placements_version_id", table_name="placements")
    op.drop_table("placements")

    op.drop_constraint(
        "fk_routine_versions_job_id_generation_jobs",
        "routine_versions",
        type_="foreignkey",
    )
    op.drop_index(
        "uq_generation_jobs_one_active",
        table_name="generation_jobs",
    )
    op.drop_table("generation_jobs")

    op.drop_index(
        "uq_routine_versions_one_published",
        table_name="routine_versions",
    )
    op.drop_table("routine_versions")

    op.drop_table("constraint_settings")
    op.execute("DROP SEQUENCE routine_version_number_seq")

