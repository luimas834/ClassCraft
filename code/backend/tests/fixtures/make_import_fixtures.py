
"""Builds the two workbooks the importer tests read (IT-29).

Run it from the backend container when a column changes:

    docker compose run --rm --no-deps backend \
        python tests/fixtures/make_import_fixtures.py

Every name in these files is invented. Real people belong only in
app/seed_data/iut_cse.json.
"""

from pathlib import Path

from openpyxl import Workbook

from app.services.importer_excel import COLUMNS

HERE = Path(__file__).parent

# A file in which every row is fine. Importing it twice must say "update".
GOOD: dict[str, list[tuple]] = {
    "Teachers": [
        ("AA", "Able Teacher", "Professor", "no", "aa@example.edu"),
        ("BB", "Brave Teacher", "Lecturer", "yes", ""),
    ],
    "Rooms": [
        ("R-101", "classroom", "Classrooms", "60"),
        ("L-1", "lab", "Labs", "30"),
    ],
    "Classes": [
        ("CSE1-S1", "First semester, section 1", "regular", "60"),
    ],
    "Groups": [
        ("CSE1-S1", "1", "1A", "30"),
        ("CSE1-S1", "1", "1B", "30"),
    ],
    "Courses": [
        ("CSE 4105", "Computer Networks", "theory"),
        ("CSE 4106", "Networks Lab", "lab"),
    ],
    "Lessons": [
        ("CSE 4105", "CSE1-S1", "AA", "1", "2", "all", "Classrooms", ""),
        ("CSE 4106", "CSE1-S1:1A", "AA; BB", "2", "1", "A", "Labs", ""),
    ],
}

# A file with one mistake of each kind SCR-18 lists, each on its own row.
BAD: dict[str, list[tuple]] = {
    "Teachers": [
        ("AA", "Able Teacher", "", "no", ""),
        # Row 3: no name at all.
        ("CC", "", "", "no", ""),
    ],
    "Classes": [
        ("CSE1-S1", "First semester, section 1", "regular", "60"),
    ],
    "Groups": [
        ("CSE1-S1", "1", "1A", "30"),
    ],
    "Courses": [
        ("CSE 4105", "Computer Networks", "theory"),
    ],
    "Lessons": [
        # Row 2: a teacher code nobody has.
        ("CSE 4105", "CSE1-S1", "XYZ", "1", "1", "all", "none", ""),
        # Row 3: a class nobody has.
        ("CSE 4105", "CSE9", "AA", "1", "1", "all", "none", ""),
        # Row 4: a group that is not in that class.
        ("CSE 4105", "CSE1-S1:1C", "AA", "1", "1", "all", "none", ""),
        # Row 5: a length the grid can never hold.
        ("CSE 4105", "CSE1-S1", "AA", "7", "1", "all", "none", ""),
        # Row 6: fine on its own.
        ("CSE 4105", "CSE1-S1:1A", "AA", "1", "1", "all", "none", ""),
        # Row 7: the same lesson as row 6.
        ("CSE 4105", "CSE1-S1:1A", "AA", "1", "1", "all", "none", ""),
        # Row 8: no course code.
        ("", "CSE1-S1", "AA", "1", "1", "all", "none", ""),
    ],
}


def write(sheets: dict[str, list[tuple]], target: Path) -> Path:
    book = Workbook()
    book.remove(book.active)
    for name, rows in sheets.items():
        sheet = book.create_sheet(name)
        sheet.append(list(COLUMNS[name]))
        for row in rows:
            sheet.append(list(row))
    book.save(target)
    return target


if __name__ == "__main__":
    print(f"Wrote {write(GOOD, HERE / 'import_ok.xlsx')}")
    print(f"Wrote {write(BAD, HERE / 'import_errors.xlsx')}")
