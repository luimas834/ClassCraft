"""The whole main flow, from empty tables to the public page.

This is the path the progress demo walks: load the data, check it, ask for a
routine, let the worker run it, publish the result, and read it back with no
cookie at all. Each step is covered by its own tests elsewhere; what this one
proves is that they fit together.
"""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.engine import Connection
from sqlalchemy.orm import Session, sessionmaker

from app import worker
from app.services.seed import DATASETS, SEED_DATA_DIR, ensure_default_grid, load_dataset

DEMO = SEED_DATA_DIR / DATASETS["demo"]


@pytest.fixture()
def demo(db: Session) -> Session:
    """A database holding the small invented department."""
    ensure_default_grid(db)
    load_dataset(db, DEMO)
    db.commit()
    return db


@pytest.fixture()
def worker_sessions(connection: Connection, monkeypatch) -> Callable[[], Session]:
    """Let the worker reach the database this test runs in."""
    maker = sessionmaker(bind=connection, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(worker, "SessionLocal", maker)
    return maker


def test_from_an_empty_page_to_a_published_routine(
    client: TestClient,
    db: Session,
    demo: Session,
    worker_sessions,
    committee,
    sign_in,
) -> None:
    # Nobody has published anything, so a student sees the empty page.
    assert client.get("/api/v1/public/routine").status_code == 404

    sign_in()

    # Step 4 of the checklist: the data holds together.
    checks = client.post("/api/v1/checks/run").json()
    assert checks["errors"] == 0, checks["items"]

    # Step 5: ask for a routine. The request answers at once; the worker runs it.
    started = client.post("/api/v1/jobs", json={"kind": "generate", "time_limit_seconds": 30})
    assert started.status_code == 201, started.text
    job_id = started.json()["id"]
    assert client.get("/api/v1/jobs/active").json()["id"] == job_id

    assert worker.run_one_turn() is True

    done = client.get(f"/api/v1/jobs/{job_id}").json()
    assert done["status"] == "finished"
    assert done["outcome"] in ("optimal", "feasible")
    assert client.get("/api/v1/jobs/active").json() is None

    # The result is a draft with every card placed and no broken rule.
    version_id = done["result_version_id"]
    view = client.get(f"/api/v1/routines/{version_id}").json()
    assert view["problems"] == []
    assert all(card["placement"] for card in view["cards"])

    # Step 6: publish it.
    published = client.post(f"/api/v1/routines/{version_id}/publish")
    assert published.status_code == 200, published.text
    assert published.json()["status"] == "published"

    # A student, with no session at all, now reads the frozen copy.
    client.cookies.clear()
    public = client.get("/api/v1/public/routine")
    assert public.status_code == 200, public.text
    assert len(public.json()["cards"]) == len(view["cards"])
    assert client.get("/api/v1/public/info").json()["has_published"] is True


def test_a_second_generation_may_be_published_over_the_first(
    client: TestClient,
    db: Session,
    demo: Session,
    worker_sessions,
    committee,
    sign_in,
) -> None:
    sign_in()

    first = _generate_and_publish(client)
    second = _generate_and_publish(client)

    listed = {row["id"]: row["status"] for row in client.get("/api/v1/routines").json()}
    assert listed[first] == "archived"
    assert listed[second] == "published"


def _generate_and_publish(client: TestClient) -> int:
    """Run one job to its end and publish what it made."""
    started = client.post("/api/v1/jobs", json={"kind": "generate", "time_limit_seconds": 30})
    assert started.status_code == 201, started.text

    assert worker.run_one_turn() is True

    job = client.get(f"/api/v1/jobs/{started.json()['id']}").json()
    version_id = job["result_version_id"]
    assert version_id is not None

    assert client.post(f"/api/v1/routines/{version_id}/publish").status_code == 200
    return version_id
