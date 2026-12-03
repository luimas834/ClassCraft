"""The room list and the room groups.
Rooms in one group are interchangeable, so a lesson may be put in any of them.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Query, status
from sqlalchemy import func, select

from app import errors
from app.audit import log_activity
from app.deps import CommitteeUser, DbSession
from app.models import Lesson, Room, RoomGroup
from app.pagination import Paging, paginate
from app.schemas.room import RoomGroupIn, RoomGroupOut, RoomIn, RoomOut, RoomUpdate
from app.services.lesson_stats import stats_for

rooms_router = APIRouter(prefix="/rooms", tags=["rooms"])
groups_router = APIRouter(prefix="/room-groups", tags=["rooms"])

ROOM_TAKEN = "This room already exists."
GROUP_TAKEN = "This group already exists."

SORTABLE = {
    "name": Room.name,
    "kind": Room.kind,
    "capacity": Room.capacity,
}


def count_lessons(db: DbSession, room_id: int) -> int:
    """How many lessons may use this room (exact room or its group)."""
    return stats_for(db, "room", room_id)[0]


def find_room(db: DbSession, room_id: int) -> Room:
    """The room with this id, or 404."""
    room = db.get(Room, room_id)
    if room is None:
        raise errors.not_found("This room was not found.")
    return room


def find_group(db: DbSession, group_id: int) -> RoomGroup:
    """The room group with this id, or 404."""
    group = db.get(RoomGroup, group_id)
    if group is None:
        raise errors.not_found("This room group was not found.")
    return group


def count_rooms(db: DbSession, group_id: int) -> int:
    """How many rooms belong to this group."""
    statement = select(func.count()).select_from(Room).where(Room.room_group_id == group_id)
    return db.scalar(statement) or 0


def name_is_free(db: DbSession, model: type, name: str, besides: int | None = None) -> bool:
    """Say whether this name is still unused in that table."""
    statement = select(model).where(func.lower(model.name) == name.lower())
    if besides is not None:
        statement = statement.where(model.id != besides)
    return db.scalars(statement).first() is None


def check_group_matches(db: DbSession, group_id: int | None, kind: str) -> None:
    """A room may only join a group of its own type.

    The rule compares two tables, so the database cannot check it; the API
    does, and says which type the group is for.
    """
    if group_id is None:
        return
    group = find_group(db, group_id)
    if group.kind != kind:
        raise errors.validation_error({"room_group_id": f"This group is for {group.kind} rooms."})


def room_output(db: DbSession, room: Room) -> RoomOut:
    """Add the lesson count the screen shows next to the room."""
    row = RoomOut.model_validate(room)
    row.lesson_count, row.periods_per_week = stats_for(db, "room", room.id)
    return row


@groups_router.get("", response_model=list[RoomGroupOut])
def list_groups(db: DbSession, committee: CommitteeUser) -> list[RoomGroupOut]:
    """Every room group, with how many rooms it holds. This list is short."""
    groups = db.scalars(select(RoomGroup).order_by(RoomGroup.name)).all()
    rows = []
    for group in groups:
        row = RoomGroupOut.model_validate(group)
        row.room_count = count_rooms(db, group.id)
        rows.append(row)
    return rows


@groups_router.post("", response_model=RoomGroupOut, status_code=status.HTTP_201_CREATED)
def create_group(body: RoomGroupIn, db: DbSession, committee: CommitteeUser) -> RoomGroupOut:
    """Add a room group."""
    if not name_is_free(db, RoomGroup, body.name):
        raise errors.conflict(GROUP_TAKEN, {"name": GROUP_TAKEN})

    group = RoomGroup(name=body.name, kind=body.kind)
    db.add(group)
    db.flush()
    log_activity(
        db,
        committee,
        "room_group.created",
        f"Added the room group {group.name}.",
        "room_group",
        group.id,
    )
    db.commit()
    return RoomGroupOut.model_validate(group)


@groups_router.patch("/{group_id}", response_model=RoomGroupOut)
def update_group(
    group_id: int, body: RoomGroupIn, db: DbSession, committee: CommitteeUser
) -> RoomGroupOut:
    """Rename a room group or change its type."""
    group = find_group(db, group_id)
    if not name_is_free(db, RoomGroup, body.name, besides=group.id):
        raise errors.conflict(GROUP_TAKEN, {"name": GROUP_TAKEN})

    # Changing the type would leave the rooms inside it mismatched.
    if body.kind != group.kind:
        rooms = count_rooms(db, group.id)
        lessons = stats_for(db, "room_group", group.id)[0]
        if rooms or lessons:
            message = (
                f"This group still has {rooms} rooms and {lessons} lessons. "
                "Remove them first."
            )
            raise errors.validation_error({"kind": message})

    group.name = body.name
    group.kind = body.kind
    log_activity(
        db,
        committee,
        "room_group.updated",
        f"Changed the room group {group.name}.",
        "room_group",
        group.id,
    )
    db.commit()

    row = RoomGroupOut.model_validate(group)
    row.room_count = count_rooms(db, group.id)
    return row


@groups_router.delete("/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_group(group_id: int, db: DbSession, committee: CommitteeUser) -> None:
    """Remove a room group, unless rooms still belong to it."""
    group = find_group(db, group_id)

    rooms = count_rooms(db, group.id)
    lessons = stats_for(db, "room_group", group.id)[0]
    if rooms or lessons:
        raise errors.in_use(f"{group.name} still has {rooms} rooms and {lessons} lessons.")

    name = group.name
    db.delete(group)
    log_activity(
        db, committee, "room_group.deleted", f"Removed the room group {name}.", "room_group", None
    )
    db.commit()


@rooms_router.get("", response_model=dict)
def list_rooms(
    db: DbSession,
    committee: CommitteeUser,
    paging: Paging,
    kind: Annotated[str | None, Query()] = None,
    room_group_id: Annotated[int | None, Query()] = None,
    is_active: Annotated[bool | None, Query()] = None,
) -> dict[str, Any]:
    """One page of the rooms, with the filters the screen offers."""
    statement = select(Room)
    if kind is not None:
        statement = statement.where(Room.kind == kind)
    if room_group_id is not None:
        statement = statement.where(Room.room_group_id == room_group_id)
    if is_active is not None:
        statement = statement.where(Room.is_active.is_(is_active))

    page = paginate(
        db, statement.order_by(Room.name), paging, sortable=SORTABLE, searchable=[Room.name]
    )
    page["items"] = [room_output(db, row) for row in page["items"]]
    return page


@rooms_router.get("/{room_id}", response_model=RoomOut)
def read_room(room_id: int, db: DbSession, committee: CommitteeUser) -> RoomOut:
    """One room, including its lesson statistics."""
    return room_output(db, find_room(db, room_id))


@rooms_router.post("", response_model=RoomOut, status_code=status.HTTP_201_CREATED)
def create_room(body: RoomIn, db: DbSession, committee: CommitteeUser) -> RoomOut:
    """Add a room."""
    if not name_is_free(db, Room, body.name):
        raise errors.conflict(ROOM_TAKEN, {"name": ROOM_TAKEN})
    check_group_matches(db, body.room_group_id, body.kind)

    room = Room(**body.model_dump())
    db.add(room)
    db.flush()
    log_activity(db, committee, "room.created", f"Added the room {room.name}.", "room", room.id)
    db.commit()
    return room_output(db, room)


@rooms_router.patch("/{room_id}", response_model=RoomOut)
def update_room(room_id: int, body: RoomUpdate, db: DbSession, committee: CommitteeUser) -> RoomOut:
    """Change a room."""
    room = find_room(db, room_id)
    changes = body.model_dump(exclude_unset=True)

    if "name" in changes and not name_is_free(db, Room, changes["name"], besides=room.id):
        raise errors.conflict(ROOM_TAKEN, {"name": ROOM_TAKEN})

    # The type and the group must still agree after the change, whichever of
    # the two the request touched.
    kind = changes.get("kind", room.kind)
    group_id = changes.get("room_group_id", room.room_group_id)
    check_group_matches(db, group_id, kind)

    for field, value in changes.items():
        setattr(room, field, value)

    log_activity(db, committee, "room.updated", f"Changed the room {room.name}.", "room", room.id)
    db.commit()
    return room_output(db, room)


@rooms_router.delete("/{room_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_room(room_id: int, db: DbSession, committee: CommitteeUser) -> None:
    """Remove a room unless a fixed lesson or sole group room still uses it."""
    room = find_room(db, room_id)

    exact_statement = select(func.count()).select_from(Lesson).where(
        Lesson.fixed_room_id == room.id
    )
    exact_lessons = db.scalar(exact_statement) or 0
    group_lessons = (
        stats_for(db, "room_group", room.room_group_id)[0]
        if room.room_group_id
        else 0
    )
    rooms_in_group = count_rooms(db, room.room_group_id) if room.room_group_id else 0
    if exact_lessons or (group_lessons and rooms_in_group <= 1):
        used = exact_lessons + (group_lessons if rooms_in_group <= 1 else 0)
        raise errors.in_use(f"{room.name} is used by {used} lessons.")

    name = room.name
    db.delete(room)
    log_activity(db, committee, "room.deleted", f"Removed the room {name}.", "room", None)
    db.commit()
