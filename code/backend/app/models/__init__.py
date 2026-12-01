"""Collects every table class in one place.
Alembic reads Base.metadata from here, so a model that is not listed is not migrated.
"""

from app.models.audit import AuditLog
from app.models.settings import SETTINGS_ID, AppSettings
from app.models.user import ROLES, User

__all__ = ["ROLES", "SETTINGS_ID", "AppSettings", "AuditLog", "User"]
