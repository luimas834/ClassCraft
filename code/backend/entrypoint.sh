#!/bin/sh
# Runs before the container's command.
# Brings the database structure up to date, adds the rows a new database needs,
# then starts what was asked for. Both steps are safe to repeat.
set -e

echo "Applying database migrations…"
alembic upgrade head

echo "Checking the first-start rows…"
python -m app.services.seed --bootstrap

exec "$@"
