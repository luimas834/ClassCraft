"""Resources: teachers, room_groups, rooms.

Also adds the foreign key from users.teacher_id, which waited for the
teachers table that migration 0001 could not point at yet.

Revision ID: 0002
Revises: 0001
Created: 2026-11-29
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

KIND_VALUES = "('classroom', 'lab', 'other')"


def upgrade() -> None:
    """Create the first timetable resources."""
    op.create_table(
        "teachers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(length=8), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("tag", sa.String(length=10), nullable=True),
        sa.Column("is_external", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_placeholder", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("availability_submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("availability_submitted_by", sa.Integer(), nullable=True),
        sa.CheckConstraint("char_length(code) between 1 and 8", name="teachers_code_length"),
        sa.ForeignKeyConstraint(
            ["availability_submitted_by"],
            ["users.id"],
            name="teachers_availability_submitted_by_fkey",
            ondelete="SET NULL",
        ),
        sa.UniqueConstraint("code", name="teachers_code_key"),
    )

    op.create_table(
        "room_groups",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=40), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.CheckConstraint(f"kind in {KIND_VALUES}", name="room_groups_kind_allowed"),
        sa.UniqueConstraint("name", name="room_groups_name_key"),
    )

    op.create_table(
        "rooms",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=40), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("room_group_id", sa.Integer(), nullable=True),
        sa.Column("capacity", sa.Integer(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.CheckConstraint(f"kind in {KIND_VALUES}", name="rooms_kind_allowed"),
        sa.CheckConstraint("capacity is null or capacity > 0", name="rooms_capacity_positive"),
        # RESTRICT, so a group that still holds rooms cannot be removed by the
        # database behind the API's back.
        sa.ForeignKeyConstraint(
            ["room_group_id"],
            ["room_groups.id"],
            name="rooms_room_group_id_fkey",
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint("name", name="rooms_name_key"),
    )

    op.create_foreign_key(
        "users_teacher_id_fkey",
        "users",
        "teachers",
        ["teacher_id"],
        ["id"],
        ondelete="RESTRICT",
    )


def downgrade() -> None:
    """Remove the resources, and the foreign key that needed them."""
    op.drop_constraint("users_teacher_id_fkey", "users", type_="foreignkey")
    op.drop_table("rooms")
    op.drop_table("room_groups")
    op.drop_table("teachers")
