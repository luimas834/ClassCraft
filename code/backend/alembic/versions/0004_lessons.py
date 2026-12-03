"""Lessons, teacher/audience links, weekly cards and time off.

Revision ID: 0004
Revises: 0003
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the teaching assignments, their cards and the time-off grids."""
    op.create_table(
        "lessons",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), nullable=False),
        sa.Column("length_periods", sa.SmallInteger(), nullable=False),
        sa.Column("per_week", sa.SmallInteger(), nullable=False),
        sa.Column("week_pattern", sa.String(5), nullable=False, server_default="all"),
        sa.Column("room_mode", sa.String(10), nullable=False),
        sa.Column("room_group_id", sa.Integer()),
        sa.Column("fixed_room_id", sa.Integer()),
        sa.Column(
            "allow_same_day",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("note", sa.String(300)),
        sa.Column("needs_confirmation", sa.Text()),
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
        sa.CheckConstraint(
            "length_periods between 1 and 3",
            name="lessons_length_periods_range",
        ),
        sa.CheckConstraint("per_week between 1 and 10", name="lessons_per_week_range"),
        sa.CheckConstraint(
            "week_pattern in ('all', 'A', 'B')",
            name="lessons_week_pattern_allowed",
        ),
        sa.CheckConstraint(
            "room_mode in ('group', 'fixed', 'none')",
            name="lessons_room_mode_allowed",
        ),
        sa.CheckConstraint(
            "room_mode <> 'group' or room_group_id is not null",
            name="lessons_group_mode_required",
        ),
        sa.CheckConstraint(
            "room_mode = 'group' or room_group_id is null",
            name="lessons_group_mode_only",
        ),
        sa.CheckConstraint(
            "room_mode <> 'fixed' or fixed_room_id is not null",
            name="lessons_fixed_mode_required",
        ),
        sa.CheckConstraint(
            "room_mode = 'fixed' or fixed_room_id is null",
            name="lessons_fixed_mode_only",
        ),
        sa.CheckConstraint(
            "note is null or char_length(note) <= 300",
            name="lessons_note_length",
        ),
        sa.ForeignKeyConstraint(
            ["course_id"], ["courses.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["room_group_id"], ["room_groups.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["fixed_room_id"], ["rooms.id"], ondelete="RESTRICT"
        ),
    )
    op.create_index("ix_lessons_course_id", "lessons", ["course_id"])

    op.create_table(
        "lesson_teachers",
        sa.Column("lesson_id", sa.Integer(), nullable=False),
        sa.Column("teacher_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["lesson_id"], ["lessons.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["teacher_id"], ["teachers.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("lesson_id", "teacher_id"),
    )

    op.create_table(
        "lesson_audiences",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("lesson_id", sa.Integer(), nullable=False),
        sa.Column("class_id", sa.Integer(), nullable=False),
        sa.Column("group_id", sa.Integer()),
        sa.ForeignKeyConstraint(
            ["lesson_id"], ["lessons.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["class_id"], ["classes.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["group_id"], ["groups.id"], ondelete="RESTRICT"
        ),
        sa.UniqueConstraint(
            "lesson_id",
            "class_id",
            "group_id",
            name="lesson_audiences_lesson_class_group_key",
        ),
    )
    op.create_index(
        "ix_lesson_audiences_class_id", "lesson_audiences", ["class_id"]
    )
    op.create_table(
        "cards",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("lesson_id", sa.Integer(), nullable=False),
        sa.Column("ordinal", sa.SmallInteger(), nullable=False),
        sa.Column("fixed_day_id", sa.Integer()),
        sa.Column("fixed_period_id", sa.Integer()),
        sa.Column("fixed_reason", sa.String(12)),
        sa.CheckConstraint("ordinal between 1 and 10", name="cards_ordinal_range"),
        sa.CheckConstraint(
            "(fixed_day_id is null) = (fixed_period_id is null)",
            name="cards_fixed_slot_pair",
        ),
        sa.CheckConstraint(
            "fixed_reason is null or fixed_reason in ('external', 'committee')",
            name="cards_fixed_reason_allowed",
        ),
        sa.ForeignKeyConstraint(
            ["lesson_id"], ["lessons.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["fixed_day_id"], ["days.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["fixed_period_id"], ["periods.id"], ondelete="RESTRICT"
        ),
        sa.UniqueConstraint("lesson_id", "ordinal", name="cards_lesson_ordinal_key"),
    )

    op.create_table(
        "time_off",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("teacher_id", sa.Integer()),
        sa.Column("room_id", sa.Integer()),
        sa.Column("class_id", sa.Integer()),
        sa.Column("day_id", sa.Integer(), nullable=False),
        sa.Column("period_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(12), nullable=False),
        sa.Column("reason", sa.String(100)),
        sa.CheckConstraint(
            "num_nonnulls(teacher_id, room_id, class_id) = 1",
            name="time_off_one_owner",
        ),
        sa.CheckConstraint(
            "status in ('unavailable', 'preferred')",
            name="time_off_status_allowed",
        ),
        sa.CheckConstraint(
            "status <> 'preferred' or teacher_id is not null",
            name="time_off_preferred_teacher_only",
        ),
        sa.CheckConstraint(
            "reason is null or char_length(reason) <= 100",
            name="time_off_reason_length",
        ),
        sa.ForeignKeyConstraint(
            ["teacher_id"], ["teachers.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["room_id"], ["rooms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["class_id"], ["classes.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["day_id"], ["days.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["period_id"], ["periods.id"], ondelete="RESTRICT"
        ),
    )
    for owner in ("teacher", "room", "class"):
        op.create_index(
            f"uq_time_off_{owner}_slot",
            "time_off",
            [f"{owner}_id", "day_id", "period_id"],
            unique=True,
            postgresql_where=sa.text(f"{owner}_id is not null"),
        )


def downgrade() -> None:
    """Drop the new tables in reverse dependency order."""
    for owner in ("teacher", "room", "class"):
        op.drop_index(f"uq_time_off_{owner}_slot", table_name="time_off")
    op.drop_table("time_off")
    op.drop_table("cards")
    op.drop_index("ix_lesson_audiences_class_id", table_name="lesson_audiences")
    op.drop_table("lesson_audiences")
    op.drop_table("lesson_teachers")
    op.drop_index("ix_lessons_course_id", table_name="lessons")
    op.drop_table("lessons")
