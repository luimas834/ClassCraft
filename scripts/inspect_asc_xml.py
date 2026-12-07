"""Print what is inside an aSc Timetables XML export.

A spike, not a feature. The importer (IT-60) can only be built once we know
the exact shape of the department's export, so this walks a real file and
prints every element, every attribute, how many rows there are and one
example of each. Its output goes into `doc/asc-xml-notes.md`.

Run it on a file the committee gave us, which is never committed:

    python scripts/inspect_asc_xml.py /tmp/asc_export.xml

It can also be pointed at the hand-made sample, which is useful for checking
the script itself rather than for learning anything about aSc:

    python scripts/inspect_asc_xml.py code/backend/tests/fixtures/asc_sample.xml

Only the standard library is used, so it runs anywhere with no install. The
file comes from outside the project, so nothing in it is executed, no path
inside it is opened, and no network request is made: every value is printed as
text and nothing more.
"""

import sys
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree

# How many different values of one attribute to show before giving up on
# listing them. Enough to see the shape of a field, short enough to read.
SAMPLE_VALUES = 6

# The fields the importer will have to understand, so the script says what it
# found for each of them instead of leaving it to be spotted by eye.
INTERESTING = (
    "day",
    "days",
    "week",
    "weeks",
    "period",
    "periods",
    "periodspercard",
    "periodsperweek",
    "classroomids",
    "classroomid",
    "teacherids",
    "classids",
    "groupids",
    "durationperiods",
)


def main(argv: list[str]) -> int:
    """Read the file named on the command line and describe it."""
    if len(argv) != 2:
        print(__doc__)
        return 2

    path = Path(argv[1])
    if not path.is_file():
        print(f"There is no file at {path}.")
        print("Ask the committee for an export: File → Export → aSc Timetables 2012 XML.")
        return 1

    try:
        root = ElementTree.parse(path).getroot()
    except ElementTree.ParseError as broken:
        print(f"{path} is not XML that can be read: {broken}")
        return 1

    print(f"File: {path}  ({path.stat().st_size:,} bytes)")
    print(f"Root element: <{root.tag}>  attributes: {_attribute_list(root)}")
    print()

    _describe_children(root)
    _describe_encodings(root)
    return 0


def _attribute_list(element: ElementTree.Element) -> str:
    """The attributes of one element as `name=value`, or a word saying there are none."""
    if not element.attrib:
        return "none"
    return ", ".join(f"{name}={value!r}" for name, value in element.attrib.items())


def _describe_children(root: ElementTree.Element) -> None:
    """One section per kind of child element of the root."""
    groups = defaultdict(list)
    for child in root:
        groups[child.tag].append(child)

    print(f"The root has {len(groups)} kinds of child element.")
    print()

    for tag, elements in groups.items():
        print(f"=== <{tag}> — {len(elements)} rows " + "=" * max(0, 40 - len(tag)))

        # A table in this format is usually a wrapper holding one row element
        # per record, so the rows underneath matter more than the wrapper.
        rows = [item for element in elements for item in element]
        if rows:
            _describe_rows(rows)
        else:
            _describe_rows(elements)
        print()


def _describe_rows(rows: list[ElementTree.Element]) -> None:
    """The attributes these rows carry, with counts and example values."""
    by_tag = Counter(row.tag for row in rows)
    for tag, count in by_tag.items():
        print(f"  <{tag}> × {count}")

    seen: dict[str, Counter] = defaultdict(Counter)
    for row in rows:
        for name, value in row.attrib.items():
            seen[name][value] += 1

    if not seen:
        print("  (no attributes; the values may be in the element text)")
        texts = [(row.text or "").strip() for row in rows[:3]]
        for text in texts:
            if text:
                print(f"    text: {text[:80]}")
        return

    print(f"  {len(seen)} attributes:")
    for name, values in seen.items():
        examples = ", ".join(repr(value) for value, _ in values.most_common(SAMPLE_VALUES))
        filled = sum(1 for row in rows if row.attrib.get(name))
        print(
            f"    {name}: {len(values)} different values, " f"filled in {filled}/{len(rows)} rows"
        )
        print(f"      examples: {examples}")

    first = rows[0]
    print(
        f"  one whole row: <{first.tag} "
        + " ".join(f'{name}="{value}"' for name, value in first.attrib.items())
        + "/>"
    )


def _describe_encodings(root: ElementTree.Element) -> None:
    """Say what was found for the fields the importer has to understand.

    These are the ones that decide whether the importer is a morning's work or
    a week's: how a day is written, how alternating weeks are written, how a
    long lesson says it is long, and how a list of allowed rooms is written.
    """
    print("=== The fields the importer depends on " + "=" * 20)

    found: dict[str, Counter] = defaultdict(Counter)
    for element in root.iter():
        for name, value in element.attrib.items():
            if name.lower() in INTERESTING:
                found[f"<{element.tag}> {name}"][value] += 1

    if not found:
        print("  None of the expected field names appear anywhere in this file.")
        print("  Read the sections above and write down the names it uses instead.")
        return

    for where, values in found.items():
        examples = ", ".join(repr(value) for value, _ in values.most_common(SAMPLE_VALUES))
        separators = sorted(
            {character for value in values for character in value if character in ",;| "}
        )
        note = f"  separators seen inside the values: {separators}" if separators else ""
        print(f"  {where}: {len(values)} different values")
        print(f"    examples: {examples}")
        if note:
            print(note)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
