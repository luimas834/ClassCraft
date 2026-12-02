"""Classes with their divisions and groups, courses, and the period grid.

With these tables the three building blocks of a lesson exist: who is taught
(classes and groups), what is taught (courses) and when it can be taught
(days and periods).

Revision ID: 0003
Revises: 0002
Created: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

CLASS_KIND_VALUES = "('regular', 'service', 'project')"
COURSE_KIND_VALUES = "('theory', 'lab', 'other')"
SIZE_CHECK = "size is null or (size between 1 and 500)"


def upgrade() -> None:
    """Create the period grid, the classes with their parts, and the courses."""
    op.create_table(
        "days",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=20), nullable=False),
        sa.Column("short_name", sa.String(length=4), nullable=False),
        sa.Column("sort_order", sa.SmallInteger(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.CheckConstraint("char_length(name) between 2 and 20", name="days_name_length"),
        sa.CheckConstraint(
            "char_length(short_name) between 2 and 4", name="days_short_name_length"
        ),
        # Both are deferrable: PUT /grid/days rewrites the whole list in one
        # pass, so two rows may briefly share a name or a position. PostgreSQL
        # then checks each rule once, at the end of the transaction.
        sa.UniqueConstraint("name", name="days_name_key", deferrable=True, initially="IMMEDIATE"),
        sa.UniqueConstraint(
            "sort_order", name="days_sort_order_key", deferrable=True, initially="IMMEDIATE"
        ),
    )

    op.create_table(
        "periods",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("number", sa.SmallInteger(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("starts_block", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("break_after", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.CheckConstraint("number between 1 and 12", name="periods_number_range"),
        sa.CheckConstraint("end_time > start_time", name="periods_end_after_start"),
        # Deferrable for the same reason as days.sort_order.
        sa.UniqueConstraint(
            "number", name="periods_number_key", deferrable=True, initially="IMMEDIATE"
        ),
    )

    op.create_table(
        "classes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("size", sa.Integer(), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.CheckConstraint(f"kind in {CLASS_KIND_VALUES}", name="classes_kind_allowed"),
        sa.CheckConstraint("char_length(code) between 1 and 20", name="classes_code_length"),
        sa.CheckConstraint(SIZE_CHECK, name="classes_size_range"),
        sa.UniqueConstraint("code", name="classes_code_key"),
    )

    op.create_table(
        "divisions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("class_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=40), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        # CASCADE: a division is part of its class and has no meaning without it.
        sa.ForeignKeyConstraint(
            ["class_id"], ["classes.id"], name="divisions_class_id_fkey", ondelete="CASCADE"
        ),
    )

    op.create_table(
        "groups",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("division_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=20), nullable=False),
        sa.Column("size", sa.Integer(), nullable=True),
        sa.CheckConstraint("char_length(name) between 1 and 20", name="groups_name_length"),
        sa.CheckConstraint(SIZE_CHECK, name="groups_size_range"),
        sa.ForeignKeyConstraint(
            ["division_id"], ["divisions.id"], name="groups_division_id_fkey", ondelete="CASCADE"
        ),
        # Deferrable, because PUT /classes rewrites a whole class in one pass.
        sa.UniqueConstraint(
            "division_id",
            "name",
            name="groups_division_id_name_key",
            deferrable=True,
            initially="IMMEDIATE",
        ),
    )

    op.create_table(
        "courses",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("title", sa.String(length=120), nullable=True),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("colour", sa.SmallInteger(), nullable=True),
        sa.CheckConstraint(f"kind in {COURSE_KIND_VALUES}", name="courses_kind_allowed"),
        sa.CheckConstraint("char_length(code) between 1 and 30", name="courses_code_length"),
        sa.CheckConstraint(
            "colour is null or (colour between 0 and 11)", name="courses_colour_range"
        ),
        sa.UniqueConstraint("code", name="courses_code_key"),
    )


def downgrade() -> None:
    """Remove the tables in the reverse order, children before parents."""
    op.drop_table("courses")
    op.drop_table("groups")
    op.drop_table("divisions")
    op.drop_table("classes")
    op.drop_table("periods")
    op.drop_table("days")
