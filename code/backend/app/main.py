"""Creates the FastAPI application.
Mounts every router under /api/v1 and installs the shared error handlers.
"""

from fastapi import FastAPI

from app.config import settings
from app.errors import install_error_handlers
from app.routers import (
    auth,
    checks,
    classes,
    courses,
    grid,
    health,
    jobs,
    lessons,
    rooms,
    routines,
    teachers,
    time_off,
    users,
)

API_PREFIX = "/api/v1"

app = FastAPI(
    title="ClassCraft API",
    version=settings.app_version,
    description="The class routine generator for one department and one semester.",
)

install_error_handlers(app)

app.include_router(health.router, prefix=API_PREFIX)
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(users.router, prefix=API_PREFIX)
app.include_router(teachers.router, prefix=API_PREFIX)
app.include_router(rooms.groups_router, prefix=API_PREFIX)
app.include_router(rooms.rooms_router, prefix=API_PREFIX)
app.include_router(grid.router, prefix=API_PREFIX)
app.include_router(classes.router, prefix=API_PREFIX)
app.include_router(courses.router, prefix=API_PREFIX)
app.include_router(lessons.router, prefix=API_PREFIX)
app.include_router(routines.router, prefix=API_PREFIX)
app.include_router(time_off.router, prefix=API_PREFIX)
app.include_router(checks.router, prefix=API_PREFIX)
app.include_router(jobs.router, prefix=API_PREFIX)
