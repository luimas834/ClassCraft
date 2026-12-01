"""Shared test setup for every backend test.

The tests use their own database, `classcraft_test`, so a test run can never
touch the data a member is working with. The structure is built once by the
real migrations; each test then runs inside a transaction that is rolled back
afterwards, so tests cannot see each other's rows.
"""

from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.deps import get_db
from app.main import app

BACKEND_DIR = Path(__file__).parents[1]
TEST_DATABASE_NAME = "classcraft_test"


def test_database_url() -> str:
    """The address of the test database: the configured one, renamed."""
    base, _, _ = settings.database_url.rpartition("/")
    return f"{base}/{TEST_DATABASE_NAME}"


def _create_test_database() -> None:
    """Create `classcraft_test` if it is not there yet.

    CREATE DATABASE cannot run inside a transaction, so this connects to the
    maintenance database `postgres` in autocommit mode.
    """
    base, _, _ = settings.database_url.rpartition("/")
    admin_engine = create_engine(f"{base}/postgres", isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as connection:
        exists = connection.execute(
            text("select 1 from pg_database where datname = :name"),
            {"name": TEST_DATABASE_NAME},
        ).scalar()
        if not exists:
            connection.execute(text(f'create database "{TEST_DATABASE_NAME}"'))
    admin_engine.dispose()


def alembic_config(url: str) -> Config:
    """An Alembic configuration pointed at one database."""
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    config.set_main_option("sqlalchemy.url", url)
    return config


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    """Build the test database once per run, with the real migrations."""
    _create_test_database()
    url = test_database_url()
    command.upgrade(alembic_config(url), "head")

    test_engine = create_engine(url, pool_pre_ping=True, future=True)
    yield test_engine
    test_engine.dispose()


@pytest.fixture()
def connection(engine: Engine) -> Iterator[Connection]:
    """One connection per test, inside a transaction that is always undone."""
    with engine.connect() as test_connection:
        transaction = test_connection.begin()
        try:
            yield test_connection
        finally:
            # Roll back whatever the test did, even if it committed its own
            # inner transaction: this outer one wraps all of it.
            transaction.rollback()


@pytest.fixture()
def db(connection: Connection) -> Iterator[Session]:
    """A session bound to the test transaction."""
    maker = sessionmaker(bind=connection, autoflush=False, expire_on_commit=False)
    session = maker()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db: Session) -> Iterator[TestClient]:
    """A test client whose endpoints use the test session."""

    def use_test_session() -> Iterator[Session]:
        yield db

    app.dependency_overrides[get_db] = use_test_session
    try:
        # raise_server_exceptions=False lets a test check the 500 answer
        # instead of seeing the exception travel out of the client.
        with TestClient(app, raise_server_exceptions=False) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
