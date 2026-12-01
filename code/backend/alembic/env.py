"""Tells Alembic which database to change and which tables we expect.
Imported by every `alembic` command; it never runs on its own.
"""

from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool

from alembic import context
from app.config import settings

# Importing the models fills Base.metadata, which `--autogenerate` compares
# against the real database.
from app.database import Base
from app.models import *  # noqa: F401, F403

config = context.config


def database_url() -> str:
    """The address to migrate.

    A caller may hand Alembic its own address — the tests do, to migrate the
    separate test database. Otherwise it comes from the environment, never
    from alembic.ini.
    """
    given = config.get_main_option("sqlalchemy.url", None)
    return given or settings.database_url


config.set_main_option("sqlalchemy.url", database_url())

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Print the SQL instead of running it (`alembic upgrade head --sql`)."""
    context.configure(
        url=database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Connect to the database and run the missing steps."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
