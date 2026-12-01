"""Tests that the database itself refuses wrong account rows.
These rules are CHECK and UNIQUE constraints, so they hold even without the API.
"""

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from alembic import command
from app.config import settings
from app.models import AppSettings, User
from tests.conftest import alembic_config

MIGRATION_DATABASE_NAME = "classcraft_migration_test"


def make_user(email: str, role: str = "committee", teacher_id: int | None = None) -> User:
    """A valid account row, so each test changes only the one thing it checks."""
    return User(
        email=email,
        full_name="Test Person",
        role=role,
        teacher_id=teacher_id,
        password_hash="not-a-real-hash",
    )


def test_two_users_may_not_share_an_email(db: Session) -> None:
    db.add(make_user("same@example.edu"))
    db.flush()
    db.add(make_user("same@example.edu"))

    with pytest.raises(IntegrityError):
        db.flush()


def test_a_second_settings_row_is_refused(db: Session) -> None:
    # Migration 0001 leaves the table empty; the first-start setup adds id 1.
    db.add(AppSettings(id=1))
    db.flush()
    db.add(AppSettings(id=2))

    with pytest.raises(IntegrityError):
        db.flush()


def test_a_teacher_account_needs_a_teacher(db: Session) -> None:
    db.add(make_user("teacher@example.edu", role="teacher", teacher_id=None))

    with pytest.raises(IntegrityError):
        db.flush()


def test_a_full_name_shorter_than_two_characters_is_refused(db: Session) -> None:
    user = make_user("short@example.edu")
    user.full_name = "A"
    db.add(user)

    with pytest.raises(IntegrityError):
        db.flush()


def test_the_migration_runs_forwards_and_backwards() -> None:
    """A fresh database reaches head and returns to empty without an error.

    This uses a database of its own: downgrading drops the tables, which would
    destroy the database the other tests share.
    """
    base, _, _ = settings.database_url.rpartition("/")
    admin_engine = create_engine(f"{base}/postgres", isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as connection:
        connection.execute(text(f'drop database if exists "{MIGRATION_DATABASE_NAME}"'))
        connection.execute(text(f'create database "{MIGRATION_DATABASE_NAME}"'))

    config = alembic_config(f"{base}/{MIGRATION_DATABASE_NAME}")
    try:
        command.upgrade(config, "head")
        scratch = create_engine(f"{base}/{MIGRATION_DATABASE_NAME}")
        with scratch.connect() as connection:
            names = connection.execute(
                text("select table_name from information_schema.tables where table_schema='public'")
            ).scalars()
            assert {"users", "app_settings", "audit_log"} <= set(names)
        scratch.dispose()

        command.downgrade(config, "base")
    finally:
        with admin_engine.connect() as connection:
            connection.execute(text(f'drop database if exists "{MIGRATION_DATABASE_NAME}"'))
        admin_engine.dispose()
