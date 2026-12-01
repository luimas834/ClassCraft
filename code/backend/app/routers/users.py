"""Account management for the committee.
Nobody registers by themselves: a committee member creates every account here.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Query, status
from sqlalchemy import func, select

from app import errors
from app.audit import log_activity
from app.deps import CommitteeUser, DbSession
from app.models import User
from app.pagination import Paging, paginate
from app.schemas.user import (
    TemporaryPassword,
    UserCreate,
    UserCreated,
    UserRow,
    UserUpdate,
)
from app.security import hash_password, temporary_password

router = APIRouter(prefix="/users", tags=["accounts"])

# The columns a caller may sort the account list by.
SORTABLE = {
    "email": User.email,
    "full_name": User.full_name,
    "role": User.role,
    "last_login_at": User.last_login_at,
}


def find_user(db: DbSession, user_id: int) -> User:
    """The account with this id, or 404."""
    user = db.get(User, user_id)
    if user is None:
        raise errors.not_found("This account was not found.")
    return user


def email_is_free(db: DbSession, email: str, besides: int | None = None) -> bool:
    """Say whether the address is still unused by another account."""
    statement = select(User).where(func.lower(User.email) == email)
    if besides is not None:
        statement = statement.where(User.id != besides)
    return db.scalars(statement).first() is None


def count_active_committee(db: DbSession, besides: int) -> int:
    """How many active committee accounts there would be without this one."""
    statement = (
        select(func.count())
        .select_from(User)
        .where(User.role == "committee", User.is_active.is_(True), User.id != besides)
    )
    return db.scalar(statement) or 0


@router.get("", response_model=dict)
def list_users(
    db: DbSession,
    committee: CommitteeUser,
    paging: Paging,
    role: Annotated[str | None, Query()] = None,
    is_active: Annotated[bool | None, Query()] = None,
) -> dict[str, Any]:
    """One page of the accounts, newest sign-in or any sorted column."""
    statement = select(User)
    if role is not None:
        statement = statement.where(User.role == role)
    if is_active is not None:
        statement = statement.where(User.is_active.is_(is_active))

    page = paginate(
        db,
        statement.order_by(User.full_name),
        paging,
        sortable=SORTABLE,
        searchable=[User.email, User.full_name],
    )
    page["items"] = [UserRow.model_validate(row) for row in page["items"]]
    return page


@router.post("", response_model=UserCreated, status_code=status.HTTP_201_CREATED)
def create_user(body: UserCreate, db: DbSession, committee: CommitteeUser) -> dict[str, Any]:
    """Create an account and return its one-time password."""
    if body.role == "teacher":
        raise errors.validation_error(
            {"role": "Teacher accounts become available with the teachers table."}
        )

    email = body.email.strip().lower()
    if not email_is_free(db, email):
        raise errors.conflict(
            "This email address is already used.",
            {"email": "This email address is already used."},
        )

    password = temporary_password()
    account = User(
        email=email,
        full_name=body.full_name,
        role=body.role,
        password_hash=hash_password(password),
        must_change_password=True,
        created_by=committee.id,
    )
    db.add(account)
    db.flush()

    log_activity(
        db, committee, "user.created", f"Created the account {email}.", "user", account.id
    )
    db.commit()
    return {"user": UserRow.model_validate(account), "temporary_password": password}


@router.patch("/{user_id}", response_model=UserRow)
def update_user(
    user_id: int, body: UserUpdate, db: DbSession, committee: CommitteeUser
) -> User:
    """Change a name, an address, or whether the account may sign in."""
    account = find_user(db, user_id)
    changes = body.model_dump(exclude_unset=True)

    if "email" in changes:
        email = changes["email"].strip().lower()
        if not email_is_free(db, email, besides=account.id):
            raise errors.conflict(
                "This email address is already used.",
                {"email": "This email address is already used."},
            )
        account.email = email

    if "full_name" in changes:
        account.full_name = changes["full_name"]

    if changes.get("is_active") is False:
        _refuse_unsafe_deactivation(db, account, committee)
        account.is_active = False
    elif changes.get("is_active") is True:
        account.is_active = True

    action = "user.deactivated" if changes.get("is_active") is False else "user.updated"
    log_activity(db, committee, action, f"Changed the account {account.email}.", "user", account.id)
    db.commit()
    return account


def _refuse_unsafe_deactivation(db: DbSession, account: User, committee: User) -> None:
    """Stop the two ways deactivating an account locks everyone out.

    The order matters. Only a committee member reaches this code, and that
    member is active, so switching off *somebody else* can never empty the
    committee. The empty-committee case is therefore always a member
    switching themselves off while being the last one — and that deserves the
    clearer sentence, so it is checked first.
    """
    if account.role == "committee" and count_active_committee(db, besides=account.id) == 0:
        raise errors.conflict(
            "At least one active committee account is required.", code="last_committee"
        )

    if account.id == committee.id:
        raise errors.conflict("You cannot deactivate your own account.")


@router.post("/{user_id}/reset-password", response_model=TemporaryPassword)
def reset_password(user_id: int, db: DbSession, committee: CommitteeUser) -> dict[str, str]:
    """Give the account a fresh temporary password, shown once."""
    account = find_user(db, user_id)

    password = temporary_password()
    account.password_hash = hash_password(password)
    account.must_change_password = True

    log_activity(
        db,
        committee,
        "user.password_reset",
        f"Reset the password of {account.email}.",
        "user",
        account.id,
    )
    db.commit()
    return {"temporary_password": password}
