"""Furniture list rows -> furniture entries for room.json.

Columns (any order, case does not matter): item, width, depth, height, x, y, rotation, colour.
A size column may end in _mm (default), _cm or _m. Width/depth are the furniture's own size;
rotation turns it (0 = front faces down on the plan, 90 = right, 180 = up, 270 = left).
Bad rows are skipped with a message; good rows are kept.
"""
import re

from . import furniture_types as ft

# column name -> field
ALIASES = {
    "item": "item", "name": "item", "furniture": "item", "description": "item",
    "width": "width", "w": "width", "length": "width",
    "depth": "depth", "d": "depth",
    "height": "height", "h": "height",
    "x": "x", "left": "x",
    "y": "y", "bottom": "y",
    "rotation": "rotation", "rot": "rotation", "angle": "rotation", "facing": "rotation",
    "colour": "colour", "color": "colour", "finish": "colour",
}
UNIT = {"mm": 1, "cm": 10, "m": 1000}
COLOURS = {
    "oak": "#a68a64", "walnut": "#6e5238", "teak": "#8a5a33", "white": "#f3f1ec", "cream": "#efe6d6",
    "ivory": "#f6f0e4", "beige": "#d8c7a8", "grey": "#9a9a96", "gray": "#9a9a96", "black": "#2b2b2b",
    "taupe": "#8c7b6a", "sage": "#9aa98f", "brass": "#b08d57", "gold": "#b08d57", "brown": "#6e5238",
    "blue": "#5d7a99", "navy": "#2f3e5c", "green": "#6f8f5f", "red": "#a3473b", "pink": "#d8a7a7",
    "yellow": "#d9b65a", "marble": "#e9e6df", "quartz": "#d9d9d6", "steel": "#b9c2c7",
}


class ListError(Exception):
    pass


def _columns(header):
    """Header row -> {field: (column index, unit factor)}."""
    cols = {}
    for i, name in enumerate(header):
        key = re.sub(r"[^a-z_]", "", name.strip().lower().replace(" ", "_"))
        unit = 1
        m = re.match(r"(.+?)_(mm|cm|m)$", key)
        if m:
            key, unit = m.group(1), UNIT[m.group(2)]
        field = ALIASES.get(key)
        if field and field not in cols:
            cols[field] = (i, unit)
    missing = [f for f in ("item", "width", "depth", "x", "y") if f not in cols]
    if missing:
        raise ListError("The furniture list is missing these columns: " + ", ".join(missing) + ".")
    return cols


def _number(text: str):
    text = text.strip().replace(",", ".")
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        raise ValueError(f"'{text}' is not a number")


def _colour(text: str, notes, row_no):
    text = text.strip().lower()
    if not text:
        return None
    if re.fullmatch(r"#[0-9a-f]{6}", text):
        return text
    for word, code in COLOURS.items():
        if word in text:
            return code
    notes.append(f"Furniture list row {row_no}: colour '{text}' not known; the usual colour is used.")
    return None


def read_rows(table: dict, notes: list) -> list[dict]:
    """table = furniture_list.read_table() result. Returns furniture entries (plan coordinates, mm)."""
    cols = _columns(table["columns"])
    out = []
    for n, row in enumerate(table["rows"], start=2):  # row 1 is the header
        def get(field):
            i, _unit = cols.get(field, (None, 1))
            return row[i] if i is not None and i < len(row) else ""

        def size(field):
            value = _number(get(field))
            return None if value is None else value * cols.get(field, (0, 1))[1]

        label = get("item").strip()
        if not label:
            continue
        try:
            w, d, x, y, h = size("width"), size("depth"), size("x"), size("y"), size("height")
            rot = _number(get("rotation")) if "rotation" in cols else 0
        except ValueError as e:
            notes.append(f"Furniture list row {n} ({label}): {e}; row skipped.")
            continue
        problem = None
        if w is None or d is None or x is None or y is None:
            problem = "width, depth, x and y are needed"
        elif not (50 <= w <= 15000 and 50 <= d <= 15000):
            problem = "width and depth must be between 50 and 15000 mm"
        elif rot is not None and rot % 90 != 0:
            problem = "rotation must be 0, 90, 180 or 270"
        if problem:
            notes.append(f"Furniture list row {n} ({label}): {problem}; row skipped.")
            continue
        rot = int(rot or 0) % 360
        type_, default_h, default_z = ft.match(label)
        if type_ == "item":
            notes.append(f"Furniture list row {n}: '{label}' is not a known furniture name; built as a plain block.")
        plan_w, plan_d = (d, w) if rot in (90, 270) else (w, d)  # turned furniture swaps its sides on the plan
        out.append({
            "type": type_, "label": label.upper(), "x": round(x), "y": round(y), "w": round(plan_w), "d": round(plan_d),
            "h": round(h) if h else default_h, "z": default_z if type_ in ft.MOUNTED else 0,
            "rotation": rot, "colour": _colour(get("colour"), notes, n), "source": "list",
        })
    _put_on_counters(out)
    return out


def _put_on_counters(items):
    """Sinks and hobs stand on the counter under them."""
    for it in items:
        if it["type"] not in ft.ON_COUNTER:
            continue
        cx, cy = it["x"] + it["w"] / 2, it["y"] + it["d"] / 2
        for base in items:
            if base["type"] in ("counter", "island") and base["x"] <= cx <= base["x"] + base["w"] \
                    and base["y"] <= cy <= base["y"] + base["d"]:
                it["z"] = base["h"]
                break
        else:
            it["z"] = 900
