# Short commands for the development stack, and for the production one.
# Each one is a single docker compose line, so it also works by hand.
#
# Every production command names docker-compose.prod.yml, so it can never be
# confused with the development stack even on the same machine.

PROD = docker compose -f docker-compose.prod.yml

.PHONY: up down logs psql shell migrate migration lint test test-backend test-solver \
        test-frontend benchmark seed-demo seed-iut restart-worker import-template \
        prod-up prod-down prod-logs prod-ps prod-deploy

# Start the database, the backend and the frontend in the background.
up:
	docker compose up -d --build

# Stop everything. The database keeps its files.
down:
	docker compose down

# Follow what all three services are printing. Press Ctrl+C to stop watching.
logs:
	docker compose logs -f

# Open a database prompt inside the db container.
psql:
	docker compose exec db psql -U $${POSTGRES_USER:-classcraft} -d $${POSTGRES_DB:-classcraft}

# Open a shell inside the backend container.
shell:
	docker compose exec backend sh

# Pick up a change to the solver. The worker loads the solver code once when
# it starts, so editing it while the worker runs changes nothing until this.
restart-worker:
	docker compose restart worker

# Bring the database structure up to date. The backend also does this when it
# starts; this is for when you changed a migration and do not want a restart.
migrate:
	docker compose run --rm backend alembic upgrade head

# Write a new migration file from the difference between the models and the
# database. Use it as: make migration name="add lessons"
migration:
	docker compose run --rm backend alembic revision --autogenerate -m "$(name)"

# Read both languages for style mistakes and likely bugs, without running them.
# --no-deps keeps the database out of it; linting does not need one.
lint:
	docker compose run --rm --no-deps backend ruff check .
	docker compose run --rm --no-deps backend ruff format --check .
	docker compose run --rm --no-deps frontend npm run lint

# Everything the checks on GitHub run, except the slow solver tests.
test: test-backend test-frontend

# The backend tests talk to a real database, so this one starts the db first.
test-backend:
	docker compose run --rm backend pytest -m "not slow"

# The solver tests only; they need no database.
test-solver:
	docker compose run --rm --no-deps backend pytest tests/solver

test-frontend:
	docker compose run --rm --no-deps frontend npm test

# Fill an empty database with the small invented department, for demos and
# for trying things out. Both of these refuse a database that already has
# teachers, so they can never overwrite real data.
seed-demo:
	docker compose run --rm backend python -m app.services.seed --dataset demo

# Fill an empty database with the real CSE routine of the department.
seed-iut:
	docker compose run --rm backend python -m app.services.seed --dataset iut

# Rebuild the Excel template the import wizard hands out. Run it after a
# column of Part 6.7 changes; the file itself is committed.
import-template:
	docker compose run --rm --no-deps \
		-v "$(CURDIR)/scripts:/scripts:ro" backend python /scripts/make_import_template.py

# Measure the solver on the three test instances and print one line each. The
# script lives outside the backend folder, so it is mounted in next to the code.
benchmark:
	docker compose run --rm --no-deps \
		-v "$(CURDIR)/scripts:/scripts:ro" backend python /scripts/benchmark.py

# --- the production stack --------------------------------------------------
#
# Read the "Deploy" section of the README before the first run. The values in
# .env have to be real ones, or the site goes up with the example password
# still in it.

# Build the images and start the production stack in the background.
prod-up:
	$(PROD) up -d --build
	@echo
	@echo "Starting. Watch it come up with: make prod-ps"

# Stop it. The database keeps its files, and so do the HTTPS certificates.
prod-down:
	$(PROD) down

# Follow what the four services are printing.
prod-logs:
	$(PROD) logs -f

# Which services are up, and whether each is healthy yet.
prod-ps:
	$(PROD) ps

# Update a running server to the code that is checked out. The migrations run
# by themselves when the backend starts.
prod-deploy:
	git pull --ff-only
	$(PROD) build
	$(PROD) up -d
	@echo
	@echo "Waiting for the backend to answer…"
	@$(PROD) exec -T backend sh -c 'for i in $$(seq 1 30); do \
		if curl --fail --silent http://localhost:8000/api/v1/health >/dev/null; then \
			echo "The backend is healthy."; exit 0; \
		fi; \
		sleep 2; \
	done; \
	echo "The backend did not answer in 60 seconds. Look at: make prod-logs"; exit 1'
	@$(PROD) ps
