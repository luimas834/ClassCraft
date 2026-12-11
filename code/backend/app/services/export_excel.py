"""Build the Excel workbook for any RoutineView."""

from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from app.services.export_data import build_export


def workbook_bytes(view: dict, view_kind: str, ids: str = "all", week: str = "both") -> bytes:
    """Return a formatted workbook, one sheet for each selected item."""
    data = build_export(view, view_kind, ids, week)
    workbook = Workbook()
    workbook.remove(workbook.active)

    for item in data["items"]:
        title = f"{data['title']} · {item['name']}"
        sheet = workbook.create_sheet(_unique_sheet_name(workbook, item["sheet_name"]))
        sheet.cell(1, 1, title)
        sheet.cell(1, 1).font = Font(bold=True, size=14)
        sheet.cell(3, 1, "Day")
        for index, column in enumerate(data["columns"], start=2):
            if column["kind"] == "break":
                sheet.cell(3, index, "Break")
            else:
                period = column["period"]
                sheet.cell(3, index, f"{period['number']}\n{period['start']}–{period['end']}")

        for day_index, row in enumerate(item["rows"], start=4):
            sheet.cell(day_index, 1, row["day"]["name"])
            column_index = 2
            for entry in row["display_columns"]:
                cell_value = (
                    "Break"
                    if entry["kind"] == "break"
                    else "\n".join(card["label"] for card in entry["cards"])
                )
                cell = sheet.cell(day_index, column_index, cell_value)
                if entry["cards"]:
                    cell.fill = PatternFill("solid", fgColor=entry["cards"][0]["background"])
                cell.alignment = Alignment(wrap_text=True, vertical="top")
                if entry["colspan"] > 1:
                    sheet.merge_cells(
                        start_row=day_index,
                        start_column=column_index,
                        end_row=day_index,
                        end_column=column_index + entry["colspan"] - 1,
                    )
                column_index += entry["colspan"]
            sheet.row_dimensions[day_index].height = 64

        for cell in sheet[3]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="29735C")
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        sheet.column_dimensions["A"].width = 16
        for column_index, column in enumerate(data["columns"], start=2):
            sheet.column_dimensions[get_column_letter(column_index)].width = (
                3 if column["kind"] == "break" else 22
            )
        sheet.row_dimensions[3].height = 34
        sheet.freeze_panes = "B4"
        sheet.sheet_view.showGridLines = False

    if not data["items"]:
        sheet = workbook.create_sheet("Routine")
        sheet.cell(1, 1, "No items selected")

    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


def _unique_sheet_name(workbook: Workbook, name: str) -> str:
    candidate = name[:31] or "Routine"
    suffix = 2
    while candidate in workbook.sheetnames:
        tail = f" {suffix}"
        candidate = f"{name[: 31 - len(tail)]}{tail}"
        suffix += 1
    return candidate
