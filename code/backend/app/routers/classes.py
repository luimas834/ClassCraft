"""The classes and the way each class is split into divisions and groups.
A class is written together with its divisions and groups in one request.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Query, status
from sqlalchemy import func, select

from app import errors
from app.audit import log_activity
from app.database import defer_unique
from app.deps import CommitteeUser, DbSession
from app.models import Division, Group, Klass
from app.pagination import Paging, paginate
from app.schemas.klass import GROUP_NAME_TWICE, ClassIn, ClassOut, DivisionIn, GroupIn
from app.services.lesson_stats import group_lesson_count, stats_for

router = APIRouter(prefix="/classes", tags=["classes"])

CODE_TAKEN = "This code is already used."
DIVISION_MISSING = "One of these divisions was not found."
GROUP_MISSING = "One of these groups was not found."

SORTABLE = {
    "code": Klass.code,
    "name": Klass.name,
    "kind": Klass.kind,
    "size": Klass.size,
    "sort_order": Klass.sort_order,
}


def count_lessons(db: DbSession, class_id: int) -> int:
    """How many lessons this class attends."""
    return stats_for(db, "class", class_id)[0]


def count_group_lessons(db: DbSession, group_id: int) -> int:
    """How many lessons explicitly target this group."""
    return group_lesson_count(db, group_id)


def find_class(db: DbSession, class_id: int) -> Klass:
    """The class with this id, or 404."""
    klass = db.get(Klass, class_id)
    if klass is None:
        raise errors.not_found("This class was not found.")
    return klass


def code_is_free(db: DbSession, code: str, besides: int | None = None) -> bool:
    """Say whether this class code is still unused."""
    statement = select(Klass).where(func.lower(Klass.code) == code.lower())
    if besides is not None:
        statement = statement.where(Klass.id != besides)
    return db.scalars(statement).first() is None


def next_sort_order(db: DbSession) -> int:
    """The place at the end of the list."""
    highest = db.scalar(select(func.max(Klass.sort_order)))
    return (highest or 0) + 1


def check_group_names(divisions: list[DivisionIn]) -> None:
    """No two groups of one class may carry the same name.

    Groups of different divisions are compared too: a lesson names one group,
    so two groups called "1A" in one class could not be told apart.
    """
    seen: set[str] = set()
    for division_index, division in enumerate(divisions):
        for group_index, group in enumerate(division.groups):
            key = group.name.lower()
            if key in seen:
                field = f"divisions.{division_index}.groups.{group_index}.name"
                raise errors.validation_error({field: GROUP_NAME_TWICE})
            seen.add(key)


def check_group_free(db: DbSession, group: Group) -> None:
    """Refuse to drop a group that lessons still name."""
    used = count_group_lessons(db, group.id)
    if used:
        raise errors.in_use(f"Group {group.name} is used by {used} lessons.")


def write_groups(db: DbSession, division: Division, items: list[GroupIn]) -> None:
    """Rewrite the groups of one division.

    A group that arrives with an id is kept and changed; one that is left out
    is removed, unless lessons still name it.
    """
    existing = {group.id: group for group in division.groups}
    for item in items:
        if item.id is not None and item.id not in existing:
            raise errors.not_found(GROUP_MISSING)

    kept = {item.id for item in items if item.id is not None}
    for group_id, group in existing.items():
        if group_id not in kept:
            check_group_free(db, group)
            db.delete(group)
    db.flush()

    for item in items:
        if item.id is None:
            db.add(Group(division_id=division.id, name=item.name, size=item.size))
            continue
        group = existing[item.id]
        group.name = item.name
        group.size = item.size


def remove_division(db: DbSession, division: Division) -> None:
    """Delete a division, unless lessons still name one of its groups."""
    for group in division.groups:
        check_group_free(db, group)
    db.delete(division)


def write_divisions(db: DbSession, klass: Klass, items: list[DivisionIn]) -> None:
    """Rewrite the divisions of one class, each with its groups."""
    existing = {division.id: division for division in klass.divisions}
    for item in items:
        if item.id is not None and item.id not in existing:
            raise errors.not_found(DIVISION_MISSING)

    kept = {item.id for item in items if item.id is not None}
    for division_id, division in existing.items():
        if division_id not in kept:
            remove_division(db, division)
    db.flush()

    # Two groups of one division may briefly swap names while the list is
    # rewritten, so the rule is checked once at the end of the change.
    defer_unique(db, "groups_division_id_name_key")
    for position, item in enumerate(items, start=1):
        if item.id is None:
            division = Division(class_id=klass.id, name=item.name, sort_order=position)
            db.add(division)
            # Flushed at once, because the groups below need the new id.
            db.flush()
        else:
            division = existing[item.id]
            division.name = item.name
            division.sort_order = position
        write_groups(db, division, item.groups)
    db.flush()


def class_output(db: DbSession, klass: Klass) -> ClassOut:
    """Add the lesson count the screen shows next to the class."""
    row = ClassOut.model_validate(klass)
    row.lesson_count = count_lessons(db, klass.id)
    row.periods_per_week = stats_for(db, "class", klass.id)[1]
    return row


def read_back(db: DbSession, class_id: int) -> ClassOut:
    """Read the class again, so the answer shows exactly what is stored."""
    db.expire_all()
    return class_output(db, find_class(db, class_id))


@router.get("", response_model=dict)
def list_classes(
    db: DbSession,
    committee: CommitteeUser,
    paging: Paging,
    kind: Annotated[str | None, Query()] = None,
) -> dict[str, Any]:
    """One page of the classes, each with its divisions and groups."""
    statement = select(Klass)
    if kind is not None:
        statement = statement.where(Klass.kind == kind)

    page = paginate(
        db,
        statement.order_by(Klass.sort_order),
        paging,
        sortable=SORTABLE,
        searchable=[Klass.code, Klass.name],
    )
    page["items"] = [class_output(db, row) for row in page["items"]]
    return page


@router.get("/{class_id}", response_model=ClassOut)
def read_class(class_id: int, db: DbSession, committee: CommitteeUser) -> ClassOut:
    """One class with everything the form needs."""
    return class_output(db, find_class(db, class_id))


@router.post("", response_model=ClassOut, status_code=status.HTTP_201_CREATED)
def create_class(body: ClassIn, db: DbSession, committee: CommitteeUser) -> ClassOut:
    """Add a class together with its divisions and groups."""
    if not code_is_free(db, body.code):
        raise errors.conflict(CODE_TAKEN, {"code": CODE_TAKEN})
    check_group_names(body.divisions)

    klass = Klass(
        code=body.code,
        name=body.name,
        kind=body.kind,
        size=body.size,
        sort_order=next_sort_order(db),
    )
    db.add(klass)
    db.flush()
    write_divisions(db, klass, body.divisions)

    log_activity(
        db, committee, "class.created", f"Added the class {klass.code}.", "class", klass.id
    )
    db.commit()
    return read_back(db, klass.id)


@router.put("/{class_id}", response_model=ClassOut)
def replace_class(
    class_id: int, body: ClassIn, db: DbSession, committee: CommitteeUser
) -> ClassOut:
    """Rewrite a class. Divisions and groups with an id are kept."""
    klass = find_class(db, class_id)
    if not code_is_free(db, body.code, besides=klass.id):
        raise errors.conflict(CODE_TAKEN, {"code": CODE_TAKEN})
    check_group_names(body.divisions)

    klass.code = body.code
    klass.name = body.name
    klass.kind = body.kind
    klass.size = body.size
    write_divisions(db, klass, body.divisions)

    log_activity(
        db, committee, "class.updated", f"Changed the class {klass.code}.", "class", klass.id
    )
    db.commit()
    return read_back(db, class_id)


@router.delete("/{class_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_class(class_id: int, db: DbSession, committee: CommitteeUser) -> None:
    """Remove a class, unless lessons still name it."""
    klass = find_class(db, class_id)

    lessons = count_lessons(db, klass.id)
    if lessons:
        raise errors.in_use(f"{klass.code} has {lessons} lessons.")

    code = klass.code
    # The divisions and groups go with it: the database cascades them.
    db.delete(klass)
    log_activity(db, committee, "class.deleted", f"Removed the class {code}.", "class", None)
    db.commit()
