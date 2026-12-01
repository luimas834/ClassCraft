"""The teacher list and form.
This router sets the shape every other data router copies: router, schema, model.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Query, status
from sqlalchemy import Select, func, select

from app import errors
from app.audit import log_activity
from app.deps import CommitteeUser, DbSession
from app.models import Teacher, User
from app.pagination import Paging, paginate
from app.schemas.teacher import TeacherIn, TeacherOut, TeacherUpdate

router = APIRouter(prefix="/teachers", tags=["teachers"])

CODE_TAKEN = "This code is already used."

SORTABLE = {
    "code": Teacher.code,
    "name": Teacher.name,
    "tag": Teacher.tag,
}


def teachers_with_accounts() -> Select:
    """The ids of the teachers who already have an account."""
    return select(User.teacher_id).where(User.teacher_id.is_not(None))


def count_lessons(db: DbSession, teacher_id: int) -> int:
    """How many lessons this teacher teaches.

    The lessons table arrives in IT-18. Until then the honest answer is zero,
    and the screens show "0 lessons" rather than a guess.
    """
    return 0


def find_teacher(db: DbSession, teacher_id: int) -> Teacher:
    """The teacher with this id, or 404."""
    teacher = db.get(Teacher, teacher_id)
    if teacher is None:
        raise errors.not_found("This teacher was not found.")
    return teacher


def code_is_free(db: DbSession, code: str, besides: int | None = None) -> bool:
    """Say whether the code is still unused by another teacher."""
    statement = select(Teacher).where(Teacher.code == code)
    if besides is not None:
        statement = statement.where(Teacher.id != besides)
    return db.scalars(statement).first() is None


def to_output(db: DbSession, teacher: Teacher, account_ids: set[int]) -> TeacherOut:
    """Add the facts the screen shows that are not columns of the row."""
    row = TeacherOut.model_validate(teacher)
    row.has_account = teacher.id in account_ids
    row.lesson_count = count_lessons(db, teacher.id)
    return row


def account_id_set(db: DbSession) -> set[int]:
    """Read the teacher ids that have an account, once per request."""
    return {value for value in db.scalars(teachers_with_accounts()).all() if value is not None}


@router.get("", response_model=dict)
def list_teachers(
    db: DbSession,
    committee: CommitteeUser,
    paging: Paging,
    is_external: Annotated[bool | None, Query()] = None,
    is_active: Annotated[bool | None, Query()] = None,
    has_account: Annotated[bool | None, Query()] = None,
) -> dict[str, Any]:
    """One page of the teachers, with the filters the screen offers."""
    statement = select(Teacher)
    if is_external is not None:
        statement = statement.where(Teacher.is_external.is_(is_external))
    if is_active is not None:
        statement = statement.where(Teacher.is_active.is_(is_active))
    if has_account is not None:
        inside = Teacher.id.in_(teachers_with_accounts())
        statement = statement.where(inside if has_account else ~inside)

    page = paginate(
        db,
        statement.order_by(Teacher.code),
        paging,
        sortable=SORTABLE,
        searchable=[Teacher.code, Teacher.name],
    )
    account_ids = account_id_set(db)
    page["items"] = [to_output(db, row, account_ids) for row in page["items"]]
    return page


@router.get("/{teacher_id}", response_model=TeacherOut)
def read_teacher(teacher_id: int, db: DbSession, committee: CommitteeUser) -> TeacherOut:
    """One teacher."""
    teacher = find_teacher(db, teacher_id)
    return to_output(db, teacher, account_id_set(db))


@router.post("", response_model=TeacherOut, status_code=status.HTTP_201_CREATED)
def create_teacher(body: TeacherIn, db: DbSession, committee: CommitteeUser) -> TeacherOut:
    """Add a teacher."""
    if not code_is_free(db, body.code):
        raise errors.conflict(CODE_TAKEN, {"code": CODE_TAKEN})

    teacher = Teacher(**body.model_dump())
    db.add(teacher)
    db.flush()

    log_activity(
        db,
        committee,
        "teacher.created",
        f"Added the teacher {teacher.code}.",
        "teacher",
        teacher.id,
    )
    db.commit()
    return to_output(db, teacher, account_id_set(db))


@router.patch("/{teacher_id}", response_model=TeacherOut)
def update_teacher(
    teacher_id: int, body: TeacherUpdate, db: DbSession, committee: CommitteeUser
) -> TeacherOut:
    """Change a teacher."""
    teacher = find_teacher(db, teacher_id)
    changes = body.model_dump(exclude_unset=True)

    if "code" in changes and not code_is_free(db, changes["code"], besides=teacher.id):
        raise errors.conflict(CODE_TAKEN, {"code": CODE_TAKEN})

    for field, value in changes.items():
        setattr(teacher, field, value)

    log_activity(
        db,
        committee,
        "teacher.updated",
        f"Changed the teacher {teacher.code}.",
        "teacher",
        teacher.id,
    )
    db.commit()
    return to_output(db, teacher, account_id_set(db))


@router.delete("/{teacher_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_teacher(teacher_id: int, db: DbSession, committee: CommitteeUser) -> None:
    """Remove a teacher, unless something still points at them."""
    teacher = find_teacher(db, teacher_id)

    lessons = count_lessons(db, teacher.id)
    if lessons:
        raise errors.in_use(
            f"{teacher.code} teaches {lessons} lessons. "
            "Remove them from the lessons or deactivate the teacher."
        )

    has_account = db.scalar(
        select(func.count()).select_from(User).where(User.teacher_id == teacher.id)
    )
    if has_account:
        raise errors.in_use(
            f"{teacher.code} has an account. Deactivate the account first, "
            "or deactivate the teacher."
        )

    code = teacher.code
    db.delete(teacher)
    log_activity(db, committee, "teacher.deleted", f"Removed the teacher {code}.", "teacher", None)
    db.commit()
