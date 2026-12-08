#!/bin/sh
# Runs before the container's command.
#
# Only the API brings the database up to date. The worker waits for the API to
# be healthy and so inherits a migrated database, and a test run has its own
# database that the test setup prepares. Doing it for every command would mean
# two containers racing to migrate the same database at every start, and it
# would put a migration in front of every single test run.
set -e

# A one-shot seed command migrates too, so that filling a brand-new database
# works before the API has ever been started. It cannot race anything: it runs
# once and exits.
case "$*" in
uvicorn*)
	echo "Applying database migrations…"
	alembic upgrade head

	echo "Checking the first-start rows…"
	python -m app.services.seed --bootstrap
	;;
*app.services.seed*--dataset*)
	echo "Applying database migrations…"
	alembic upgrade head
	;;
esac

exec "$@"
