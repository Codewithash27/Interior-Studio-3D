"""Read a DXF drawing into room.json: room outline, doors, windows, furniture.

What it looks for (see docs/PHASE8_PLAN.md §4.1):
- room: a closed outline on a walls layer with a second outline around it (the wall thickness)
- doors: arcs (door swings) next to a wall; windows: lines on a window layer inside the wall
- furniture: closed shapes on a furniture layer, named by the text label inside them,
  and blocks whose name is a furniture name (e.g. "6FT BY 6FT 3IN BED")
Everything is moved so the room's inside bottom-left corner is (0, 0). Units: mm.
Run by hand: python -m app.builder.dxf_reader drawing.dxf
"""
import json
import re
import sys
from pathlib import Path

import ezdxf
import ezdxf.bbox

from . import furniture_types as ft
from . import wall_lines
from .geometry import bbox, box_center, ccw, in_box, inside, nearest_edge, parallel, project

DEFAULT_HEIGHT = 2700
TO_MM = {0: 1.0, 1: 25.4, 2: 304.8, 4: 1.0, 5: 10.0, 6: 1000.0}  # DXF $INSUNITS -> mm
SIZE_TEXT = re.compile(r"^\s*\d+(\.\d+)?\s*[xX]\s*\d+(\.\d+)?|['\"]|\bMM\b|^\s*[\d.]+\s*$")


class ReadError(Exception):
    pass


# ---------- collecting entities (blocks are opened up) ----------

def _flatten(entities, layer=None, depth=0, in_furniture=False):
    """Yield (entity, layer, in_furniture) with block contents opened, up to 3 levels deep.
    in_furniture = the entity is part of a block with a furniture name (its lines are not separate items)."""
    for e in entities:
        lay = e.dxf.get("layer", "0")
        if lay == "0" and layer:
            lay = layer  # block contents on layer 0 take the layer of the block
        if e.dxftype() == "INSERT" and depth < 3:
            yield e, lay, in_furniture
            inner = in_furniture or ft.is_furniture_name(e.dxf.name)
            try:
                yield from _flatten(e.virtual_entities(), lay, depth + 1, inner)
            except Exception:
                continue
        else:
            yield e, lay, in_furniture


def _points(e):
    if e.dxftype() == "LWPOLYLINE":
        return [(p[0], p[1]) for p in e.get_points("xy")]
    if e.dxftype() == "POLYLINE":
        return [(v.dxf.location.x, v.dxf.location.y) for v in e.vertices]
    return []


def _closed(e) -> bool:
    if e.dxftype() == "LWPOLYLINE":
        return e.closed
    if e.dxftype() == "POLYLINE":
        return e.is_closed
    return False


def _dashed(doc, e, layer) -> bool:
    lt = e.dxf.get("linetype", "BYLAYER").upper()
    if lt == "BYLAYER" and layer in doc.layers:
        lt = doc.layers.get(layer).dxf.get("linetype", "CONTINUOUS").upper()
    return any(w in lt for w in ("DASH", "HIDDEN", "DOT"))


def _text(e) -> str:
    if e.dxftype() == "MTEXT":
        return e.plain_text().strip()
    return e.dxf.get("text", "").strip()


def _text_point(e):
    if e.dxftype() == "TEXT":
        align = e.dxf.get("align_point")
        ins = e.dxf.insert
        # centred text keeps its real position in align_point
        p = align if align is not None and (e.dxf.get("halign", 0) or e.dxf.get("valign", 0)) else ins
        return p.x, p.y
    p = e.dxf.insert
    return p.x, p.y


def _has(layer: str, *words) -> bool:
    up = layer.upper()
    return any(w in up for w in words)


# ---------- the room ----------

def _find_room(shapes):
    """Pick the room outline: a walls-layer outline with another outline around it."""
    walls = [s for s in shapes if _has(s["layer"], "WALL")]
    best = None
    for a in walls:
        ax0, ay0, ax1, ay1 = a["box"]
        for b in walls:
            if b is a:
                continue
            bx0, by0, bx1, by1 = b["box"]
            gaps = (ax0 - bx0, ay0 - by0, bx1 - ax1, by1 - ay1)
            if all(50 <= g <= 600 for g in gaps):
                size = (ax1 - ax0) * (ay1 - ay0)
                if best is None or size > best[0]:
                    best = (size, a, b, min(gaps))
    if best:
        return best[1], best[2]["box"], best[3]
    return None


def _biggest_outline(shapes):
    """Last try: the biggest closed outline on a walls layer (no wall thickness drawn)."""
    walls = [s for s in shapes if _has(s["layer"], "WALL")]
    if not walls:
        return None
    a = max(walls, key=lambda s: (s["box"][2] - s["box"][0]) * (s["box"][3] - s["box"][1]))
    return a, a["box"], 150.0


# ---------- doors and windows ----------

def _openings(arcs, window_lines, outline, thickness, notes):
    out = []
    for center, radius, ends in arcs:
        edge, dist, t, length = nearest_edge(center, outline)
        if dist > thickness + 50 or radius < 500 or radius > 2000:
            continue
        # the arc end that lies on the wall line gives the other side of the opening
        a, b = outline[edge], outline[(edge + 1) % len(outline)]
        end_t = min((project(p, a, b) for p in ends), key=lambda r: r[0])[1]
        lo, hi = sorted((t, end_t))
        if hi - lo > 300:
            out.append({"type": "door", "wall": edge, "from": round(max(lo, 0)), "to": round(min(hi, length)),
                        "height": 2100})
    spans = {}
    for p, q in window_lines:
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        edge, dist, _t, length = nearest_edge(mid, outline)
        a, b = outline[edge], outline[(edge + 1) % len(outline)]
        if dist > thickness + 50 or not parallel(p, q, a, b):
            continue
        t1, t2 = sorted((project(p, a, b)[1], project(q, a, b)[1]))
        spans.setdefault(edge, []).append((max(t1, 0), min(t2, length)))
    for edge, parts in spans.items():
        parts.sort()
        merged = [list(parts[0])]
        for lo, hi in parts[1:]:
            if lo <= merged[-1][1] + 50:
                merged[-1][1] = max(merged[-1][1], hi)
            else:
                merged.append([lo, hi])
        for lo, hi in merged:
            if hi - lo > 300:
                out.append({"type": "window", "wall": edge, "from": round(lo), "to": round(hi),
                            "sill": 900, "height": 1200})
    return out


def _doors_from_blocks(boxes, outline, reach=700):
    """Doors drawn as DOOR blocks next to a wall: the block's width along that wall is the opening."""
    out = []
    for box in boxes:
        size = max(box[2] - box[0], box[3] - box[1])
        if not 600 <= size <= 1600:
            continue  # not a normal door (a door block is about as big as its swing)
        edge, dist, _t, length = nearest_edge(box_center(box), outline)
        half = size / 2
        if dist > half + reach:
            continue
        a, b = outline[edge], outline[(edge + 1) % len(outline)]
        corners = [(box[0], box[1]), (box[2], box[1]), (box[2], box[3]), (box[0], box[3])]
        ts = [project(c, a, b)[1] for c in corners]
        lo, hi = max(min(ts), 0), min(max(ts), length)
        if hi - lo > 300 and not any(o["wall"] == edge and o["from"] < hi and lo < o["to"] for o in out):
            out.append({"type": "door", "wall": edge, "from": round(lo), "to": round(hi), "height": 2100})
    return out


# ---------- furniture ----------

def _pair_labels(labels, shapes):
    """Give each label to one shape: closest shape centre first, each used once."""
    pairs = []
    for li, lab in enumerate(labels):
        for si, s in enumerate(shapes):
            if in_box(lab["pt"], s["box"], pad=10):
                cx, cy = box_center(s["box"])
                pairs.append((abs(cx - lab["pt"][0]) + abs(cy - lab["pt"][1]), li, si))
    used_l, used_s, result = set(), set(), {}
    for _d, li, si in sorted(pairs):
        if li in used_l or si in used_s:
            continue
        used_l.add(li)
        used_s.add(si)
        result[si] = labels[li]["text"]
    return result, used_l


# furniture whose back is a long side (sofa against a wall) or a short side (bed head against a wall)
LONG_BACK = {"sofa", "tv_unit", "tv", "wardrobe", "oven_tower", "counter", "bookshelf", "desk", "wall_cabinet",
             "curtain", "mirror", "shower", "bathtub"}
SHORT_BACK = {"bed", "wc"}


def _wall_gaps(box, outline):
    """Distance from the item to the nearest wall on each side, using the room's real walls."""
    x0, y0, x1, y1 = box
    gaps = {0: 1e9, 90: 1e9, 180: 1e9, 270: 1e9}  # key = rotation that puts the back at that wall
    for i, (ax, ay) in enumerate(outline):
        bx, by = outline[(i + 1) % len(outline)]
        if abs(ay - by) < 1 and min(ax, bx) < x1 and max(ax, bx) > x0:  # a wall running left-right
            if ay >= y1 - 1:
                gaps[0] = min(gaps[0], ay - y1)  # wall above: back up, front faces down
            if ay <= y0 + 1:
                gaps[180] = min(gaps[180], y0 - ay)
        if abs(ax - bx) < 1 and min(ay, by) < y1 and max(ay, by) > y0:  # a wall running up-down
            if ax <= x0 + 1:
                gaps[90] = min(gaps[90], x0 - ax)  # wall on the left: front faces right
            if ax >= x1 - 1:
                gaps[270] = min(gaps[270], ax - x1)
    return gaps


def _facing(box, outline, type_=""):
    """Rotation so the back of the item is at a wall (0 = front faces the bottom of the plan)."""
    gaps = _wall_gaps(box, outline)
    w, d = box[2] - box[0], box[3] - box[1]
    if max(w, d) > 1.2 * min(w, d) and (type_ in LONG_BACK or type_ in SHORT_BACK):
        long_x = w > d  # the long side runs left-right
        back_on_x_side = (type_ in LONG_BACK) == long_x  # back is a left-right side -> wall above/below
        allowed = (0, 180) if back_on_x_side else (90, 270)
        gaps = {k: v for k, v in gaps.items() if k in allowed}
    return min(gaps, key=gaps.get)


def _furniture(shapes, blocks, labels, inner, notes, outline=None):
    named, used = _pair_labels(labels, shapes)
    items = []
    for si, s in enumerate(shapes):
        w, d = s["box"][2] - s["box"][0], s["box"][3] - s["box"][1]
        label = named.get(si, "")
        if not label and (w < 150 or d < 150):
            continue  # small unnamed bits (handles, symbols)
        items.append({"label": label, "box": s["box"], "dashed": s["dashed"], "source": "dxf"})
    for b in blocks:
        items.append({"label": _block_label(b["name"]), "box": b["box"], "dashed": False, "source": "dxf block"})
    for li, lab in enumerate(labels):
        if li not in used:
            notes.append(f"Label not matched to a shape: '{lab['text']}'")

    out = []
    for it in items:
        type_, h, z = ft.match(it["label"]) if it["label"] else ft.UNKNOWN
        if not it["label"]:
            notes.append("A furniture shape has no name; built as a plain block.")
        if not (type_ in ft.MOUNTED or it["dashed"]):
            z = 0
        elif z == 0:
            z = 1500  # dashed = hung on the wall
        x0, y0, x1, y1 = it["box"]
        out.append({"type": type_, "label": it["label"] or "ITEM", "x": x0, "y": y0, "w": x1 - x0, "d": y1 - y0,
                    "h": h, "z": z, "rotation": _facing(it["box"], outline or _box_outline(inner), type_), "colour": None, "source": it["source"]})
    # sinks and hobs sit on the counter they are drawn on
    for it in out:
        if it["type"] in ft.ON_COUNTER:
            for base in out:
                if base["type"] in ("counter", "island") and in_box((it["x"] + it["w"] / 2, it["y"] + it["d"] / 2),
                                                                    (base["x"], base["y"], base["x"] + base["w"], base["y"] + base["d"])):
                    it["z"] = base["h"]
    face_tables(out)
    return out


SEATS = {"chair", "stool"}
TABLES = {"desk", "table", "dining_table", "island", "counter", "coffee_table"}


def face_tables(items, reach=700):
    """Chairs and stools face the table, desk or counter next to them (not away from a wall)."""
    for seat in (i for i in items if i["type"] in SEATS):
        sx0, sy0, sx1, sy1 = seat["x"], seat["y"], seat["x"] + seat["w"], seat["y"] + seat["d"]
        best = None
        for t in (i for i in items if i["type"] in TABLES):
            tx0, ty0, tx1, ty1 = t["x"], t["y"], t["x"] + t["w"], t["y"] + t["d"]
            gaps = {90: tx0 - sx1, 270: sx0 - tx1, 180: ty0 - sy1, 0: sy0 - ty1}  # table to the right/left/up/down
            overlap_x = min(sx1, tx1) - max(sx0, tx0) > 0
            overlap_y = min(sy1, ty1) - max(sy0, ty0) > 0
            for rot, gap in gaps.items():
                beside = overlap_y if rot in (90, 270) else overlap_x
                if beside and -50 <= gap <= reach and (best is None or gap < best[0]):
                    best = (gap, rot)
        if best:
            seat["rotation"] = best[1]


# ---------- main ----------

def read_dxf(path) -> dict:
    try:
        doc = ezdxf.readfile(str(path))
    except Exception:
        raise ReadError("The drawing could not be opened.")
    scale = TO_MM.get(doc.units, 1.0)
    notes = []

    shapes, blocks, arcs, window_lines, wall_line_list, all_texts, door_boxes = [], [], [], [], [], [], []
    for e, layer, in_furniture in _flatten(doc.modelspace()):
        kind = e.dxftype()
        if kind in ("LWPOLYLINE", "POLYLINE") and _closed(e) and not in_furniture:
            pts = [(x * scale, y * scale) for x, y in _points(e)]
            if len(pts) >= 3:
                shapes.append({"layer": layer, "pts": pts, "box": bbox(pts), "dashed": _dashed(doc, e, layer)})
        elif kind == "INSERT" and ft.is_furniture_name(e.dxf.name) and not in_furniture:
            try:
                pts = [(p.x * scale, p.y * scale) for v in e.virtual_entities() for p in _vertices(v)]
            except Exception:
                pts = []
            if pts:
                blocks.append({"name": e.dxf.name, "pts": pts})
        elif kind == "INSERT" and "DOOR" in e.dxf.name.upper():
            try:
                ext = ezdxf.bbox.extents(e.virtual_entities())  # handles arcs and mirrored blocks
            except Exception:
                ext = None
            if ext and ext.has_data:
                door_boxes.append((ext.extmin.x * scale, ext.extmin.y * scale, ext.extmax.x * scale, ext.extmax.y * scale))
        elif kind == "LINE" and _has(layer, "WALL"):
            s, t = e.dxf.start, e.dxf.end
            wall_line_list.append(((s.x * scale, s.y * scale), (t.x * scale, t.y * scale)))
        elif kind in ("TEXT", "MTEXT"):
            text = _text(e)
            if text:
                x, y = _text_point(e)
                all_texts.append({"text": text, "pt": (x * scale, y * scale), "layer": layer})
        elif kind == "ARC":
            c, r = e.dxf.center, e.dxf.radius
            ends = [(p.x * scale, p.y * scale) for p in (e.start_point, e.end_point)]
            arcs.append(((c.x * scale, c.y * scale), r * scale, ends))
        elif kind == "LINE" and _has(layer, "WINDOW", "WIN"):
            s, t = e.dxf.start, e.dxf.end
            window_lines.append(((s.x * scale, s.y * scale), (t.x * scale, t.y * scale)))

    # the room: a closed outline with the wall around it; else wall lines around a room name;
    # else a single closed outline (an elevation is also a closed outline, so that comes last)
    found = _find_room(shapes)
    from_lines = None if found else _room_from_lines(wall_line_list, all_texts, notes)
    if not found and not from_lines:
        found = _biggest_outline(shapes)
    room_name = None
    if found:
        room_shape, outer_box, thickness = found
        inner = room_shape["box"]
        outline = ccw(room_shape["pts"])
    elif from_lines:
        inner, room_name = from_lines
        room_shape, thickness = None, 150.0
        outer_box = (inner[0] - 300, inner[1] - 300, inner[2] + 300, inner[3] + 300)
        outline = [(inner[0], inner[1]), (inner[2], inner[1]), (inner[2], inner[3]), (inner[0], inner[3])]
    else:
        raise ReadError("No room outline found (walls are drawn as a closed outline on a walls layer, "
                        "or as wall lines around a room name such as 'MASTER BEDROOM').")
    # furniture blocks: only the parts inside the room count (a block may hold other drawings too)
    blocks = [{"name": b["name"], "box": bbox(pts)} for b in blocks
              if (pts := [p for p in b["pts"] if in_box(p, inner, pad=10)])]
    region = lambda p: in_box(p, outer_box, pad=50)  # noqa: E731 - only things inside the walls count

    # furniture: closed shapes inside the room (not the walls), labels inside the room
    furn_shapes = [s for s in shapes if s is not room_shape and not _has(s["layer"], "WALL")
                   and inside(box_center(s["box"]), outline)]
    room_labels = [t for t in all_texts if inside(t["pt"], outline)]
    furn_labels = [t for t in room_labels if ft.is_furniture_name(t["text"])]
    room_blocks = [b for b in blocks if inside(box_center(b["box"]), outline)]
    furniture = _furniture(furn_shapes, room_blocks, furn_labels, inner, notes, outline)

    openings = _openings([a for a in arcs if region(a[0])],
                         [ln for ln in window_lines if region(ln[0]) and region(ln[1])], outline, thickness, [])
    if not any(o["type"] == "door" for o in openings):
        openings += _doors_from_blocks(door_boxes, outline)
    if not any(o["type"] == "door" for o in openings):
        notes.append("No door found (door swings are drawn as arcs next to a wall, or as DOOR blocks).")

    # room name and ceiling height from the texts
    names = [t["text"] for t in room_labels if not ft.is_furniture_name(t["text"]) and not SIZE_TEXT.search(t["text"])]
    height = DEFAULT_HEIGHT
    for t in all_texts:
        m = re.search(r"HEIGHT\D{0,10}(\d{4})", t["text"].upper())
        if m and 2000 <= int(m.group(1)) <= 5000:
            height = int(m.group(1))

    # move everything so the inside bottom-left corner is (0, 0)
    ox, oy = inner[0], inner[1]
    for it in furniture:
        it["x"], it["y"] = round(it["x"] - ox), round(it["y"] - oy)
        it["w"], it["d"] = round(it["w"]), round(it["d"])
    width, depth = inner[2] - inner[0], inner[3] - inner[1]
    if not (1500 <= width <= 30000 and 1500 <= depth <= 30000):
        notes.append(f"Room size looks unusual ({width:.0f} x {depth:.0f} mm); check the drawing units.")

    return {
        "name": (room_name or (names[0] if names else "")).title() or _name_from_file(path),
        "units": "mm",
        "height": height,
        "outline": [[round(x - ox), round(y - oy)] for x, y in outline],
        "wall_thickness": round(thickness),
        "openings": openings,
        "furniture": furniture,
        "palette": {},
        "notes": notes,
    }


def _room_from_lines(lines, texts, notes):
    """Room box from loose wall lines around a room name. Returns (box, name) or None."""
    names = wall_lines.room_names(texts)
    if not names:
        return None
    # the main room: the biggest written size; on a sheet with a plan and a ceiling layout, prefer the plan
    titles = [t for t in texts if "PLAN" in t["text"].upper() or "CEILING" in t["text"].upper()]

    def on_plan(n):
        if not titles:
            return 0
        near = min(titles, key=lambda t: abs(t["pt"][0] - n["pt"][0]) + abs(t["pt"][1] - n["pt"][1]))
        return 0 if "CEILING" in near["text"].upper() else 1

    def size(n):
        return n["size"][0] * n["size"][1] if n["size"] else 0

    for n in sorted(names, key=lambda n: (on_plan(n), size(n)), reverse=True):
        box = wall_lines.find_room(lines, n)
        if box and n["size"]:
            got = sorted((box[2] - box[0], box[3] - box[1]))
            want = sorted(n["size"])
            if any(abs(g - w) / w > 0.03 for g, w in zip(got, want)):
                notes.append(f"Room measured {got[1] / 1000:.2f} x {got[0] / 1000:.2f} m from the wall lines; "
                             f"the drawing says {want[1] / 1000:.2f} x {want[0] / 1000:.2f} m.")
        if box:
            others = [m["text"].strip() for m in names if m is not n and m["text"].strip() != n["text"].strip()]
            notes.append(f"Room found from wall lines around '{n['text'].strip()}'"
                         + (f"; other rooms on the sheet not built: {', '.join(sorted(set(others)))}." if others else "."))
            return box, n["text"].strip()
    return None


def _block_label(name: str) -> str:
    """'SOFA_2_SEATER_4' -> 'SOFA 2 SEATER' (block names often carry a number at the end)."""
    words = re.sub(r"[_\-]+", " ", name).split()
    while len(words) > 1 and words[-1].isdigit():
        words.pop()
    return " ".join(words).upper()


def _box_outline(b):
    return [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])]


def _name_from_file(path) -> str:
    """'KITCHEN_PLAN_ELEVATION.dxf' -> 'Kitchen' (drawing words removed)."""
    drawing_words = {"PLAN", "PLANS", "ELEVATION", "ELEVATIONS", "FALSE", "CEILING", "LAYOUT", "DRAWING", "DWG", "FINAL"}
    words = [w for w in re.split(r"[^A-Za-z0-9]+", Path(path).stem) if w and w.upper() not in drawing_words]
    return " ".join(words).title() or "Room"


def _vertices(e):
    """Corner points of simple entities (used to size furniture blocks)."""
    kind = e.dxftype()
    if kind == "LINE":
        return [e.dxf.start, e.dxf.end]
    if kind in ("LWPOLYLINE", "POLYLINE"):
        return [type("P", (), {"x": x, "y": y}) for x, y in _points(e)]
    if kind in ("CIRCLE", "ARC"):
        c, r = e.dxf.center, e.dxf.radius
        return [type("P", (), {"x": c.x - r, "y": c.y - r}), type("P", (), {"x": c.x + r, "y": c.y + r})]
    return []


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python -m app.builder.dxf_reader drawing.dxf")
    print(json.dumps(read_dxf(sys.argv[1]), indent=2))
