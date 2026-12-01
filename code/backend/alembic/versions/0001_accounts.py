"""Accounts and settings: users, app_settings, audit_log.

Revision ID: 0001
Revises:
Created: 2026-11-29
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the three tables every other feature leans on."""
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=100), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False),
        # The foreign key to teachers waits for migration 0002, which creates
        # that table. The column and its unique rule already apply.
        sa.Column("teacher_id", sa.Integer(), nullable=True),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column(
            "must_change_password", sa.Boolean(), nullable=False, server_default=sa.text("true")
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", sa.Integer(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.CheckConstraint("role in ('committee', 'teacher')", name="users_role_allowed"),
        sa.CheckConstraint(
            "char_length(full_name) between 2 and 100", name="users_full_name_length"
        ),
        sa.CheckConstraint(
            "role <> 'teacher' or teacher_id is not null",
            name="users_teacher_needs_teacher_id",
        ),
        sa.ForeignKeyConstraint(
            ["created_by"], ["users.id"], name="users_created_by_fkey", ondelete="SET NULL"
        ),
        sa.UniqueConstraint("email", name="users_email_key"),
        sa.UniqueConstraint("teacher_id", name="users_teacher_id_key"),
    )

    op.create_table(
        "app_settings",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column(
            "institution_name",
            sa.String(length=200),
            nullable=False,
            server_default="Islamic University of Technology",
        ),
        sa.Column(
            "department_name",
            sa.String(length=200),
            nullable=False,
            server_default="Department of CSE",
        ),
        sa.Column(
            "semester_name",
            sa.String(length=200),
            nullable=False,
            server_default="Current semester",
        ),
        sa.Column("week_a_label", sa.String(length=50), nullable=False, server_default="Week A"),
        sa.Column("week_b_label", sa.String(length=50), nullable=False, server_default="Week B"),
        sa.Column(
            "availability_window_open",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("availability_deadline", sa.Date(), nullable=True),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("updated_by", sa.Integer(), nullable=True),
        # Settings must be exactly one row; the database refuses a second.
        sa.CheckConstraint("id = 1", name="app_settings_single_row"),
        sa.ForeignKeyConstraint(
            ["updated_by"], ["users.id"], name="app_settings_updated_by_fkey", ondelete="SET NULL"
        ),
    )

    op.create_table(
        "audit_log",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("action", sa.String(length=60), nullable=False),
        sa.Column("entity_type", sa.String(length=40), nullable=True),
        sa.Column("entity_id", sa.Integer(), nullable=True),
        sa.Column("summary", sa.String(length=500), nullable=False),
        sa.Column("detail", postgresql.JSONB(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name="audit_log_user_id_fkey", ondelete="SET NULL"
        ),
    )
    # The activity screen always reads the newest rows first.
    op.create_index(
        "ix_audit_log_created_at", "audit_log", [sa.text("created_at DESC")], unique=False
    )


def downgrade() -> None:
    """Remove the three tables, newest first because of the foreign keys."""
    op.drop_index("ix_audit_log_created_at", table_name="audit_log")
    op.drop_table("audit_log")
    op.drop_table("app_settings")
    op.drop_table("users")
