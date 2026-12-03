"""Turns a long list into one page of it.
Every list endpoint takes the same four questions, described in Part 6.1.
"""

from dataclasses import dataclass
from typing import Annotated, Any

from fastapi import Depends, Query
from sqlalchemy import ColumnElement, Select, func, or_, select
from sqlalchemy.orm import Session

from app import errors

DEFAULT_PAGE_SIZE = 25
MAX_PAGE_SIZE = 200


@dataclass(frozen=True)
class PageQuery:
    """What the caller asked for: which page, how big, filtered and sorted how."""

    page: int
    page_size: int
    search: str | None
    sort: str | None


def page_query(
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)] = DEFAULT_PAGE_SIZE,
    search: str | None = None,
    sort: str | None = None,
) -> PageQuery:
    """Read the four list questions from the address bar."""
    return PageQuery(page=page, page_size=page_size, search=search, sort=sort)


Paging = Annotated[PageQuery, Depends(page_query)]


def _apply_search(statement: Select, search: str | None, searchable: list[ColumnElement]) -> Select:
    """Keep rows where any searchable column contains the text, ignoring case."""
    if not search or not searchable:
        return statement

    pattern = f"%{search.strip().lower()}%"
    matches = [func.lower(column).like(pattern) for column in searchable]
    return statement.where(or_(*matches))


def _apply_sort(statement: Select, sort: str | None, sortable: dict[str, ColumnElement]) -> Select:
    """Order the rows. A `-` in front of the name means descending."""
    if not sort:
        return statement

    descending = sort.startswith("-")
    name = sort[1:] if descending else sort

    column = sortable.get(name)
    if column is None:
        # Naming the allowed columns is more useful than a bare refusal.
        allowed = ", ".join(sorted(sortable))
        raise errors.validation_error({"sort": f"Sort by one of: {allowed}."})

    return statement.order_by(column.desc() if descending else column.asc())


def paginate(
    db: Session,
    statement: Select,
    query: PageQuery,
    sortable: dict[str, ColumnElement],
    searchable: list[ColumnElement] | None = None,
) -> dict[str, Any]:
    """Run one select as a page, and report how many rows there are in total.

    `sortable` lists the columns a caller may sort by, so a sort value from the
    address bar can never name a column we did not mean to expose.
    """
    statement = _apply_search(statement, query.search, searchable or [])

    # The total counts every matching row, not only the ones on this page.
    total = db.scalar(select(func.count()).select_from(statement.subquery())) or 0

    if query.sort:
        statement = statement.order_by(None)
        statement = _apply_sort(statement, query.sort, sortable)
    offset = (query.page - 1) * query.page_size
    rows = db.scalars(statement.offset(offset).limit(query.page_size)).all()

    return {
        "items": list(rows),
        "total": total,
        "page": query.page,
        "page_size": query.page_size,
    }

