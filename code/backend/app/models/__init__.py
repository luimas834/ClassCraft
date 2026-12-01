"""Collects every table class in one place.
Alembic reads Base.metadata from here, so a model that is not listed is not migrated.
"""

from app.models.audit import AuditLog
from app.models.room import ROOM_KINDS, Room, RoomGroup
from app.models.settings import SETTINGS_ID, AppSettings
from app.models.teacher import Teacher
from app.models.user import ROLES, User

__all__ = [
    "ROLES",
    "ROOM_KINDS",
    "SETTINGS_ID",
    "AppSettings",
    "AuditLog",
    "Room",
    "RoomGroup",
    "Teacher",
    "User",
]
