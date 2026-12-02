"""The classes table and the divisions and groups a class is split into.
A class is one student body with its own routine page; a group is a part of it.
"""

from sqlalchemy import CheckConstraint, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

CLASS_KINDS = ("regular", "service", "project")

_KIND_CHECK = "kind in ('regular', 'service', 'project')"
_SIZE_CHECK = "size is null or (size between 1 and 500)"


class Klass(Base):
    """One class, for example the first semester of a section.

    The class is called `Klass` in Python because `class` is a keyword; the
    table keeps the plain name `classes`.
    """

    __tablename__ = "classes"
    __table_args__ = (
        CheckConstraint(_KIND_CHECK, name="classes_kind_allowed"),
        CheckConstraint("char_length(code) between 1 and 20", name="classes_code_length"),
        CheckConstraint(_SIZE_CHECK, name="classes_size_range"),
        UniqueConstraint("code", name="classes_code_key"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(20), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    # How many students, when the department knows.
    size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # The order the classes are listed and printed in.
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)

    # A class is always read together with the way it is split up, so the two
    # loads are done in one go. Removing a class removes its divisions.
    divisions: Mapped[list["Division"]] = relationship(
        back_populates="klass",
        cascade="all, delete-orphan",
        order_by="Division.sort_order",
        lazy="selectin",
    )


class Division(Base):
    """One way of splitting a class, for example "lab groups" or "electives".

    Groups of the same division never share students, so their lessons may run
    at the same time. Groups of different divisions may share students, so
    theirs may not. Rule H5 reads exactly this.
    """

    __tablename__ = "divisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    class_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("classes.id", ondelete="CASCADE"), nullable=False
    )
    # Optional: many departments never name their divisions.
    name: Mapped[str | None] = mapped_column(String(40), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)

    klass: Mapped["Klass"] = relationship(back_populates="divisions")
    groups: Mapped[list["Group"]] = relationship(
        back_populates="division",
        cascade="all, delete-orphan",
        order_by="Group.id",
        lazy="selectin",
    )


class Group(Base):
    """One group of students inside a division."""

    __tablename__ = "groups"
    __table_args__ = (
        CheckConstraint("char_length(name) between 1 and 20", name="groups_name_length"),
        CheckConstraint(_SIZE_CHECK, name="groups_size_range"),
        # Deferrable, because PUT /classes rewrites a whole class in one pass:
        # two groups of one division may briefly swap names.
        UniqueConstraint(
            "division_id",
            "name",
            name="groups_division_id_name_key",
            deferrable=True,
            initially="IMMEDIATE",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    division_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("divisions.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(20), nullable=False)
    size: Mapped[int | None] = mapped_column(Integer, nullable=True)

    division: Mapped["Division"] = relationship(back_populates="groups")
