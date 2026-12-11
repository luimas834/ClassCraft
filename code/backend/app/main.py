"""Creates the FastAPI application.
Mounts every router under /api/v1 and installs the shared error handlers.
"""

from fastapi import FastAPI

from app.config import settings
from app.errors import install_error_handlers
from app.routers import (
    activity,
    auth,
    checks,
    classes,
    courses,
    dashboard,
    exports,
    grid,
    health,
    imports,
    jobs,
    lessons,
    me,
    public,
    repair,
    rooms,
    routines,
    rules,
    teachers,
    time_off,
    users,
)

# `settings` is already the configuration object in this module, so the router
# of the same name is brought in under a second name.
from app.routers import settings as settings_routes  # noqa: E402

API_PREFIX = "/api/v1"

app = FastAPI(
    title="ClassCraft API",
    version=settings.app_version,
    description="The class routine generator for one department and one semester.",
)

install_error_handlers(app)

app.include_router(health.router, prefix=API_PREFIX)
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(activity.router, prefix=API_PREFIX)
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
app.include_router(rules.router, prefix=API_PREFIX)
app.include_router(settings_routes.router, prefix=API_PREFIX)
app.include_router(dashboard.router, prefix=API_PREFIX)
app.include_router(exports.router, prefix=API_PREFIX)
app.include_router(public.router, prefix=API_PREFIX)
app.include_router(repair.router, prefix=API_PREFIX)
app.include_router(imports.router, prefix=API_PREFIX)
app.include_router(me.router, prefix=API_PREFIX)
