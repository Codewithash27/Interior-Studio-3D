"""Drawing + optional furniture list -> room.json (the one description the 3D build uses)."""
import json
import sys
from pathlib import Path

from .. import furniture_list
from . import list_reader
from .dxf_reader import read_dxf


def make_room(dxf_path, list_paths=()) -> dict:
    """Read the drawing; if a furniture list is given, its furniture is used instead of the drawing's."""
    room = read_dxf(dxf_path)
    notes = room["notes"]
    items = []
    for path in list_paths:
        try:
            table = furniture_list.read_table(Path(path))
            items += list_reader.read_rows(table, notes)
        except (furniture_list.ListError, list_reader.ListError) as e:
            notes.append(f"Furniture list '{Path(path).name}': {e}")
    if list_paths:
        if items:
            if room["furniture"]:
                notes.append(f"Furniture taken from the list ({len(items)} items) instead of the drawing "
                             f"({len(room['furniture'])} items).")
            room["furniture"] = items
        else:
            notes.append("The furniture list had no usable rows; the furniture in the drawing is used.")
    _check_inside(room, notes)
    return room


def _check_inside(room, notes):
    """Warn about furniture that sticks out of the room."""
    xs = [p[0] for p in room["outline"]]
    ys = [p[1] for p in room["outline"]]
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    for it in room["furniture"]:
        if it["x"] < x0 - 50 or it["y"] < y0 - 50 or it["x"] + it["w"] > x1 + 50 or it["y"] + it["d"] > y1 + 50:
            notes.append(f"'{it['label']}' sticks out of the room ({x1 - x0:.0f} x {y1 - y0:.0f} mm); check its x/y and size.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python -m app.builder.room drawing.dxf [furniture-list.xlsx|.csv ...]")
    print(json.dumps(make_room(sys.argv[1], sys.argv[2:]), indent=2))
