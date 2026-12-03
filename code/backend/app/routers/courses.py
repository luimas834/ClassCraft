"""The courses of the semester.
A course is the subject; a lesson says who teaches it to whom and when.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Query, status
from sqlalchemy import func, select

from app import errors
from app.audit import log_activity
from app.deps import CommitteeUser, DbSession
from app.models import Course
from app.pagination import Paging, paginate
from app.schemas.course import CourseIn, CourseOut, CourseUpdate
from app.services.lesson_stats import stats_for

router = APIRouter(prefix="/courses", tags=["courses"])

CODE_TAKEN = "This code is already used."

SORTABLE = {
    "code": Course.code,
    "title": Course.title,
    "kind": Course.kind,
}


def count_lessons(db: DbSession, course_id: int) -> int:
    """How many lessons teach this course."""
    return stats_for(db, "course", course_id)[0]


def find_course(db: DbSession, course_id: int) -> Course:
    """The course with this id, or 404."""
    course = db.get(Course, course_id)
    if course is None:
        raise errors.not_found("This course was not found.")
    return course


def code_is_free(db: DbSession, code: str, besides: int | None = None) -> bool:
    """Say whether this course code is still unused."""
    statement = select(Course).where(func.lower(Course.code) == code.lower())
    if besides is not None:
        statement = statement.where(Course.id != besides)
    return db.scalars(statement).first() is None


def course_output(db: DbSession, course: Course) -> CourseOut:
    """Add the lesson count the screen shows next to the course."""
    row = CourseOut.model_validate(course)
    row.lesson_count, row.periods_per_week = stats_for(db, "course", course.id)
    return row


@router.get("", response_model=dict)
def list_courses(
    db: DbSession,
    committee: CommitteeUser,
    paging: Paging,
    kind: Annotated[str | None, Query()] = None,
) -> dict[str, Any]:
    """One page of the courses, with the kind filter the screen offers."""
    statement = select(Course)
    if kind is not None:
        statement = statement.where(Course.kind == kind)

    page = paginate(
        db,
        statement.order_by(Course.code),
        paging,
        sortable=SORTABLE,
        searchable=[Course.code, Course.title],
    )
    page["items"] = [course_output(db, row) for row in page["items"]]
    return page


@router.get("/{course_id}", response_model=CourseOut)
def read_course(course_id: int, db: DbSession, committee: CommitteeUser) -> CourseOut:
    """One course, including its lesson statistics."""
    return course_output(db, find_course(db, course_id))


@router.post("", response_model=CourseOut, status_code=status.HTTP_201_CREATED)
def create_course(body: CourseIn, db: DbSession, committee: CommitteeUser) -> CourseOut:
    """Add a course."""
    if not code_is_free(db, body.code):
        raise errors.conflict(CODE_TAKEN, {"code": CODE_TAKEN})

    course = Course(**body.model_dump())
    db.add(course)
    db.flush()
    log_activity(
        db, committee, "course.created", f"Added the course {course.code}.", "course", course.id
    )
    db.commit()
    return course_output(db, course)


@router.patch("/{course_id}", response_model=CourseOut)
def update_course(
    course_id: int, body: CourseUpdate, db: DbSession, committee: CommitteeUser
) -> CourseOut:
    """Change a course."""
    course = find_course(db, course_id)
    changes = body.model_dump(exclude_unset=True)

    if "code" in changes and not code_is_free(db, changes["code"], besides=course.id):
        raise errors.conflict(CODE_TAKEN, {"code": CODE_TAKEN})

    for field, value in changes.items():
        setattr(course, field, value)

    log_activity(
        db, committee, "course.updated", f"Changed the course {course.code}.", "course", course.id
    )
    db.commit()
    return course_output(db, course)


@router.delete("/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course(course_id: int, db: DbSession, committee: CommitteeUser) -> None:
    """Remove a course, unless lessons still teach it."""
    course = find_course(db, course_id)

    lessons = count_lessons(db, course.id)
    if lessons:
        raise errors.in_use(f"{course.code} has {lessons} lessons.")

    code = course.code
    db.delete(course)
    log_activity(db, committee, "course.deleted", f"Removed the course {code}.", "course", None)
    db.commit()
