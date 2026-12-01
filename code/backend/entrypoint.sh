#!/bin/sh
# Runs before the container's command.
# Brings the database structure up to date, then starts what was asked for.
set -e

echo "Applying database migrations…"
alembic upgrade head

exec "$@"
