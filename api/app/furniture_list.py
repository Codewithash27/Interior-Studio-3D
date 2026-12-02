"""Furniture list (Excel .xlsx or .csv): read it as a table, and make the template.

The list is read as plain data: formulas are never run (cached values only).
"""
import csv
import io
from pathlib import Path

import openpyxl

COLUMNS = ["item", "width_mm", "depth_mm", "height_mm", "x_mm", "y_mm", "rotation", "colour"]
EXAMPLE_ROWS = [  # the hall from the test pack
    ["sofa 3 seater", 2300, 950, 850, 300, 900, 90, "taupe"],
    ["coffee table", 1100, 650, 420, 1800, 1600, 0, "walnut"],
    ["tv unit", 1900, 450, 500, 4500, 1100, 270, "oak"],
    ["armchair", 850, 800, "", 1700, 3000, 0, "sage"],
]
HELP = [
    ["column", "what to fill in"],
    ["item", "Name of the furniture, e.g. sofa 3 seater, bed, wardrobe, tv unit, side table, wall cabinet"],
    ["width_mm", "The furniture's own width (along its front), in millimetres"],
    ["depth_mm", "The furniture's own depth (front to back), in millimetres"],
    ["height_mm", "Height in millimetres (leave empty for the usual height)"],
    ["x_mm", "Looking at the plan: distance from the room's left inside wall to the furniture's outline, mm"],
    ["y_mm", "Looking at the plan: distance from the room's bottom inside wall to the furniture's outline, mm"],
    ["rotation", "Which way the front faces on the plan: 0 = down, 90 = right, 180 = up, 270 = left (empty = 0)"],
    ["colour", "Optional: oak, walnut, teak, white, cream, beige, grey, black, taupe, sage, brass, "
               "or a code like #a68a64"],
    ["", ""],
    ["note", "Sizes in centimetres or metres also work if the column is named width_cm, x_m and so on."],
    ["note", "When a furniture list is uploaded, it is used instead of the furniture in the drawing."],
]
MAX_ROWS = 500
MAX_COLS = 20


class ListError(Exception):
    pass


def _clean(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip()


def _read_xlsx(path: Path) -> list[list[str]]:
    try:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    except Exception:
        raise ListError("The Excel file could not be read.")
    try:
        ws = wb.worksheets[0]
        rows = []
        for row in ws.iter_rows(max_col=MAX_COLS, values_only=True):
            rows.append([_clean(v) for v in row])
            if len(rows) > MAX_ROWS:
                break
        return rows
    finally:
        wb.close()


def _read_csv(path: Path) -> list[list[str]]:
    raw = path.read_bytes()
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ListError("The CSV file could not be read.")
    try:
        dialect = csv.Sniffer().sniff(text[:2048], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    rows = []
    for row in csv.reader(io.StringIO(text), dialect):
        rows.append([_clean(v) for v in row[:MAX_COLS]])
        if len(rows) > MAX_ROWS:
            break
    return rows


def read_table(path: Path) -> dict:
    """First sheet (or the CSV) as {columns, rows, truncated}; empty rows are skipped."""
    rows = _read_xlsx(path) if path.suffix.lower() == ".xlsx" else _read_csv(path)
    rows = [r for r in rows if any(r)]
    if not rows:
        raise ListError("The furniture list is empty.")
    # width = last column that has a value in any row (Excel pads rows with empty cells)
    width = max(max((i + 1 for i, v in enumerate(r) if v), default=0) for r in rows)
    rows = [(r + [""] * width)[:width] for r in rows]
    truncated = len(rows) > MAX_ROWS
    return {"columns": rows[0], "rows": rows[1 : MAX_ROWS + 1], "truncated": truncated}


def template_xlsx() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Furniture"
    ws.append(COLUMNS)
    for row in EXAMPLE_ROWS:
        ws.append(row)
    for col, width in zip("ABCDEFGH", (22, 11, 11, 11, 9, 9, 10, 12)):
        ws.column_dimensions[col].width = width
    help_ws = wb.create_sheet("How to fill")
    for row in HELP:
        help_ws.append(row)
    help_ws.column_dimensions["A"].width = 12
    help_ws.column_dimensions["B"].width = 100
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def template_csv() -> str:
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(COLUMNS)
    writer.writerows(EXAMPLE_ROWS)
    return out.getvalue()
