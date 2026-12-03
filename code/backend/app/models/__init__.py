"""Collects every table class in one place.
Alembic reads Base.metadata from here, so a model that is not listed is not migrated.
"""

from app.models.audit import AuditLog
from app.models.course import COLOUR_COUNT, COURSE_KINDS, Course
from app.models.grid import MAX_PERIODS, Day, Period
from app.models.klass import CLASS_KINDS, Division, Group, Klass
from app.models.lesson import Card, Lesson, LessonAudience, LessonTeacher
from app.models.room import ROOM_KINDS, Room, RoomGroup
from app.models.settings import SETTINGS_ID, AppSettings
from app.models.teacher import Teacher
from app.models.time_off import TimeOff
from app.models.user import ROLES, User

__all__ = [
    "CLASS_KINDS",
    "COLOUR_COUNT",
    "COURSE_KINDS",
    "MAX_PERIODS",
    "ROLES",
    "ROOM_KINDS",
    "SETTINGS_ID",
    "AppSettings",
    "AuditLog",
    "Card",
    "Course",
    "Day",
    "Division",
    "Group",
    "Klass",
    "Lesson",
    "LessonAudience",
    "LessonTeacher",
    "Period",
    "Room",
    "RoomGroup",
    "Teacher",
    "TimeOff",
    "User",
]

from app.models.job import GenerationJob
from app.models.routine import Placement, RoutineVersion
from app.models.rules import ConstraintSetting

__all__ += [
    "ConstraintSetting",
    "GenerationJob",
    "Placement",
    "RoutineVersion",
]
