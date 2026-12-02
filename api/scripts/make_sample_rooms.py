"""Make a test pack for a kitchen and a hall with furniture.

Usage: python scripts/make_sample_rooms.py <out_dir> [--inputs-only] [--set=kitchen_hall|bedroom_toilet]

For each room it writes:
  upload_as_designer/  <ROOM>_PLAN_ELEVATION.dxf, <ROOM>_PLAN_ELEVATION.pdf, style_board.jpg, material_palette.png
  upload_as_admin/     renders/*.png, model.glb, stand_ins/project.blend + model.fbx
The renders and model are drawn from the same layout as the drawing (scripts/rooms_data.py).
They are test files only: nothing here reads a drawing or does real 3D work.
"""
import sys
from pathlib import Path

import ezdxf
import numpy as np
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "app" and "scripts" import
from app.dxf_preview import render as dxf_render  # noqa: E402
from scripts.make_dummy_outputs import box  # noqa: E402
from scripts.rooms_data import ROOM_SETS  # noqa: E402

WALL = 150  # wall thickness, mm
WALL_COLOUR = "#efe9df"
FLOOR_COLOUR = "#d8c7a8"


# ---------- drawing (DXF) ----------

def rect(msp, x, y, w, d, layer, dashed=False):
    attribs = {"layer": layer, "linetype": "DASHED"} if dashed else {"layer": layer}
    msp.add_lwpolyline([(x, y), (x + w, y), (x + w, y + d), (x, y + d)], close=True, dxfattribs=attribs)


def fit(label, width, height, biggest=80):
    """Text height that keeps the label inside a box."""
    return min(biggest, height / 4, width / (len(label) * 0.95))


def overlaps(a, b):
    return a[1] < b[1] + b[3] and b[1] < a[1] + a[3] and a[2] < b[2] + b[4] and b[2] < a[2] + a[4]


def has_items_on_top(item, items):
    return any(o[6] == item[6] + item[5] and overlaps(item, o) for o in items)


def is_mounted(item, items):
    """Off the floor and not resting on another item (wall cabinet, TV, pendant)."""
    z = item[6]
    return z > 0 and not any(o is not item and o[6] + o[5] == z and overlaps(item, o) for o in items)


def text(msp, s, x, y, height=90, layer="TEXT", align="MIDDLE_CENTER"):
    t = msp.add_text(s, height=height, dxfattribs={"layer": layer})
    t.set_placement((x, y), align=ezdxf.enums.TextEntityAlignment[align])


def offset_outline(pts, t):
    """Outline moved outwards by t (for counter-clockwise outlines with square corners)."""
    out = []
    for i, (x, y) in enumerate(pts):
        (px, py), (nx, ny) = pts[i - 1], pts[(i + 1) % len(pts)]
        n1 = _normal(px, py, x, y)
        n2 = _normal(x, y, nx, ny)
        out.append((x + t * (n1[0] + n2[0]), y + t * (n1[1] + n2[1])))
    return out


def _normal(ax, ay, bx, by):
    length = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
    return (by - ay) / length, -(bx - ax) / length  # outward for a counter-clockwise outline


def wall_lines(msp, inner, outer, door):
    """Walls as loose lines (no closed outline), with a gap in the bottom wall for the door."""
    d0, d1 = door
    for pts in (inner, outer):
        for i, a in enumerate(pts):
            b = pts[(i + 1) % len(pts)]
            if a[1] == b[1] == min(p[1] for p in pts):  # the bottom wall: leave the door open
                lo, hi = sorted((a[0], b[0]))
                for s, e in ((lo, d0), (d1, hi)):
                    if e > s:
                        msp.add_line((s, a[1]), (e, a[1]), dxfattribs={"layer": "WALLS"})
            else:
                msp.add_line(a, b, dxfattribs={"layer": "WALLS"})
    for x in door:  # the wall ends at both sides of the door
        msp.add_line((x, 0), (x, -WALL), dxfattribs={"layer": "WALLS"})


def door_block(doc, msp, d0, d1):
    """A DOOR block (leaf + swing), as many drawings use."""
    name = f"DOOR_{int(d1 - d0)}"
    if name not in doc.blocks:
        blk = doc.blocks.new(name)
        blk.add_line((0, 0), (0, d1 - d0))
        blk.add_arc((0, 0), d1 - d0, 0, 90)
    msp.add_blockref(name, (d0, 0), dxfattribs={"layer": "DOOR"})


def furniture_block(doc, msp, name, x, y, w, d):
    """A named furniture block (outline + a line marking the front), no text label."""
    blk = doc.blocks.new(name)
    blk.add_lwpolyline([(0, 0), (w, 0), (w, d), (0, d)], close=True)
    blk.add_line((w * 0.1, d * 0.1), (w * 0.9, d * 0.1))
    msp.add_blockref(name, (x, y), dxfattribs={"layer": "FURNITURE"})


def make_dxf(room, path: Path) -> None:
    doc = ezdxf.new("R2010", setup=True)  # setup=True adds standard line types (DASHED)
    doc.units = ezdxf.units.MM
    for name, colour in [("WALLS", 7), ("DOOR", 3), ("WINDOW", 5), ("FURNITURE", 1), ("TEXT", 7), ("DIMENSIONS", 8)]:
        doc.layers.add(name, color=colour)
    msp = doc.modelspace()
    w, d = room["size"]
    inner = room.get("outline") or [(0, 0), (w, 0), (w, d), (0, d)]  # counter-clockwise, mm
    outer = offset_outline(inner, WALL)
    d0, d1 = room["door"]

    # plan: walls (inner and outer outline, or loose lines), door, window
    if room.get("walls_as") == "lines":
        wall_lines(msp, inner, outer, (d0, d1))
    else:
        msp.add_lwpolyline(inner, close=True, dxfattribs={"layer": "WALLS"})
        msp.add_lwpolyline(outer, close=True, dxfattribs={"layer": "WALLS"})
    if room.get("door_as") == "block":
        door_block(doc, msp, d0, d1)
    else:
        msp.add_line((d0, 0), (d0, d1 - d0), dxfattribs={"layer": "DOOR"})
        msp.add_arc((d0, 0), d1 - d0, 0, 90, dxfattribs={"layer": "DOOR"})
    w0, w1 = room["window"]
    for off in (0, WALL / 2, WALL):
        msp.add_line((w0, d + off), (w1, d + off), dxfattribs={"layer": "WINDOW"})
    if room.get("room_label"):  # room name with its size, as on many drawings
        lx, ly = room["label_at"]
        text(msp, room["room_label"], lx, ly, height=110, layer="TEXT")
        text(msp, f"{w / 1000:.2f} X {d / 1000:.2f}", lx, ly - 170, height=80, layer="TEXT")

    # furniture: named shapes (labels), named blocks, or none (furniture comes from a list)
    items = room["items"]
    style = room.get("furniture_as", "labels")
    for n, item in enumerate(items if style != "none" else []):
        label, x, y, iw, idp, h, z, _c = item
        if style == "blocks":
            furniture_block(doc, msp, f"{label.replace(' ', '_').replace('-', '_')}_{n}", x, y, iw, idp)
            continue
        rect(msp, x, y, iw, idp, "FURNITURE", dashed=is_mounted(item, items))
        if h <= 30 and z == 0:  # rugs and mats: name along the front edge, furniture stands on them
            text(msp, label, x + iw / 2, y + 120, height=fit(label, iw, idp, biggest=70))
        elif has_items_on_top(item, items):  # name at the front-left, clear of the things on top
            text(msp, label, x + 60, y + 120, height=fit(label, iw, idp, biggest=70), align="MIDDLE_LEFT")
        else:
            text(msp, label, x + iw / 2, y + idp / 2, height=fit(label, iw, idp))

    # room name and size, dimensions
    text(msp, f"{w / 1000:.2f} X {d / 1000:.2f} M", w / 2, -WALL - 250, height=100, layer="DIMENSIONS")
    text(msp, f"{room['name']} PLAN", w / 2, -WALL - 550, height=140)

    # elevation of one wall (from the room data), drawn to the right of the plan
    wall = room.get("elevation", "north")
    span = w if wall == "north" else d  # wall length
    ox = w + 1500
    hgt = room["height"]
    rect(msp, ox, 0, span, hgt, "WALLS")
    if wall == "north":
        msp.add_lwpolyline([(ox + w0, 900), (ox + w1, 900), (ox + w1, 2100), (ox + w0, 2100)], close=True,
                           dxfattribs={"layer": "WINDOW"})
    for label, x, y, iw, idp, h, z, _c in items:
        if h <= 30:
            continue
        if wall == "north" and y + idp >= d - 150:
            pos, width = x, iw
        elif wall == "east" and x + iw >= w - 150:
            pos, width = y, idp
        else:
            continue
        rect(msp, ox + pos, z, width, h, "FURNITURE")
        text(msp, label, ox + pos + width / 2, z + h / 2, height=fit(label, width, h, biggest=70))
    text(msp, f"{room['name']} ELEVATION - {wall.upper()} WALL", ox + span / 2, -WALL - 550, height=140)
    text(msp, f"CEILING HEIGHT {hgt} MM", ox + span / 2, -WALL - 250, height=100, layer="DIMENSIONS")
    doc.saveas(path)


# ---------- reference images ----------

def make_style_board(room, path: Path) -> None:
    s = room["style"]
    fig = Figure(figsize=(16, 10), dpi=100)
    fig.patch.set_facecolor("#faf6ee")
    fig.text(0.05, 0.9, s["title"], fontsize=40, family="serif", color="#2b2620")
    for i, (name, colour) in enumerate(s["palette"]):
        ax = fig.add_axes((0.05 + i * 0.18, 0.42, 0.16, 0.36))
        ax.set_facecolor(colour)
        ax.set_xticks([]), ax.set_yticks([])
        fig.text(0.05 + i * 0.18, 0.37, name, fontsize=18, color="#2b2620")
    for i, note in enumerate(s["notes"]):
        fig.text(0.05, 0.27 - i * 0.055, f"•  {note}", fontsize=20, color="#5c4c38")
    fig.savefig(path, facecolor=fig.get_facecolor())


def make_palette(room, path: Path) -> None:
    fig = Figure(figsize=(12, 4), dpi=100)
    fig.patch.set_facecolor("#ffffff")
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, len(room["style"]["palette"]))
    ax.set_ylim(0, 1)
    ax.axis("off")
    for i, (name, colour) in enumerate(room["style"]["palette"]):
        ax.add_patch(Rectangle((i, 0.25), 1, 0.75, color=colour))
        ax.text(i + 0.5, 0.11, name, ha="center", fontsize=16, color="#2b2620")
    fig.savefig(path)


# ---------- 3D: shared boxes ----------

def room_boxes(room, hide=()):
    """Boxes in metres as (min, max, colour), plan coordinates (x east, y north, z up)."""
    w, d = (v / 1000 for v in room["size"])
    h = room["height"] / 1000
    t = WALL / 1000
    out = [((0, 0, -0.05), (w, d, 0), FLOOR_COLOUR)]
    walls = {
        "north": ((-t, d, 0), (w + t, d + t, h)),
        "west": ((-t, -t, 0), (0, d + t, h)),
        "east": ((w, -t, 0), (w + t, d + t, h)),
        "south": ((-t, -t, 0), (w + t, 0, h)),
    }
    for name, (lo, hi) in walls.items():
        if name not in hide:
            out.append((lo, hi, WALL_COLOUR))
    if "north" not in hide:  # window glass on the north wall
        w0, w1 = (v / 1000 for v in room["window"])
        out.append(((w0, d - 0.01, 0.9), (w1, d, 2.1), "#bcd3dd"))
    for _label, x, y, iw, idp, ih, z, colour in room["items"]:
        out.append(((x / 1000, y / 1000, z / 1000), ((x + iw) / 1000, (y + idp) / 1000, (z + ih) / 1000), colour))
    return out


def hex_rgb(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))


# ---------- 3D model (GLB) ----------

def make_glb(room, path: Path) -> None:
    """Room with floor, three walls (south left open) and furniture as coloured blocks."""
    import json
    import struct

    blob = bytearray()
    views, accessors, meshes, nodes, materials = [], [], [], [], []

    def add_view(data: bytes, target: int) -> int:
        while len(blob) % 4:
            blob.append(0)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data), "target": target})
        blob.extend(data)
        return len(views) - 1

    for i, (lo, hi, colour) in enumerate(room_boxes(room, hide=("south",))):
        # plan (x, y, z-up) -> glTF (x, y-up, z-towards-viewer): X=x, Y=z, Z=-y
        gl_lo = (lo[0], lo[2], -hi[1])
        gl_hi = (hi[0], hi[2], -lo[1])
        pos, nor, idx = box(gl_lo, gl_hi)
        pv = add_view(b"".join(struct.pack("<3f", *p) for p in pos), 34962)
        nv = add_view(b"".join(struct.pack("<3f", *n) for n in nor), 34962)
        iv = add_view(struct.pack(f"<{len(idx)}H", *idx), 34963)
        accessors += [
            {"bufferView": pv, "componentType": 5126, "count": len(pos), "type": "VEC3",
             "min": [min(p[k] for p in pos) for k in range(3)], "max": [max(p[k] for p in pos) for k in range(3)]},
            {"bufferView": nv, "componentType": 5126, "count": len(nor), "type": "VEC3"},
            {"bufferView": iv, "componentType": 5123, "count": len(idx), "type": "SCALAR"},
        ]
        a = len(accessors) - 3
        materials.append({"pbrMetallicRoughness": {"baseColorFactor": [*hex_rgb(colour), 1],
                                                   "metallicFactor": 0, "roughnessFactor": 0.8}})
        meshes.append({"primitives": [{"attributes": {"POSITION": a, "NORMAL": a + 1}, "indices": a + 2, "material": i}]})
        nodes.append({"mesh": i})

    while len(blob) % 4:
        blob.append(0)
    gltf = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}],
            "nodes": nodes, "meshes": meshes, "materials": materials, "accessors": accessors,
            "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
    js = json.dumps(gltf, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    total = 12 + 8 + len(js) + 8 + len(blob)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I4s", len(js), b"JSON") + js
                     + struct.pack("<I4s", len(blob), b"BIN\x00") + bytes(blob))


# ---------- renders (PNG) ----------

LIGHT = np.array([0.4, -0.6, 0.8]) / np.linalg.norm([0.4, -0.6, 0.8])

# name -> (elevation, azimuth, walls to hide so the camera can see in)
VIEWS = {
    "front": (22, -70, ("south",)),
    "wall_a": (18, -110, ("south", "west")),
    "wall_b": (25, 20, ("south", "east")),
    "wall_c": (25, 160, ("west", "north")),
    "wall_d": (22, 110, ("north", "east")),
    "top": (90, -90, ()),
}


def box_faces(lo, hi):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    v = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
                  [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]])
    faces = [([4, 5, 6, 7], (0, 0, 1)), ([0, 3, 2, 1], (0, 0, -1)), ([0, 1, 5, 4], (0, -1, 0)),
             ([2, 3, 7, 6], (0, 1, 0)), ([1, 2, 6, 5], (1, 0, 0)), ([3, 0, 4, 7], (-1, 0, 0))]
    return [(v[idx], np.array(n)) for idx, n in faces]


def make_render(room, path: Path, view: str) -> None:
    elev, azim, hide = VIEWS[view]
    fig = Figure(figsize=(16, 10), dpi=90)
    fig.patch.set_facecolor("#f8f3e9")
    ax = fig.add_axes((0, 0, 1, 1), projection="3d")
    ax.computed_zorder = False  # we sort the boxes ourselves (back to front)
    el, az = np.radians(elev), np.radians(azim)
    to_camera = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    for lo, hi, colour in room_boxes(room, hide=hide):
        lo, hi = np.array(lo), np.array(hi)
        flat = hi[2] - lo[2] <= 0.05  # floor and rugs: always underneath
        depth = -1e9 + lo[2] if flat else float(((lo + hi) / 2) @ to_camera)
        base = np.array(hex_rgb(colour))
        polys, colours = [], []
        for verts, normal in box_faces(lo, hi):
            shade = 0.55 + 0.45 * max(0.0, float(normal @ LIGHT))
            polys.append(verts)
            colours.append(tuple(np.clip(base * shade, 0, 1)))
        coll = Poly3DCollection(polys, facecolors=colours, edgecolors=(0.2, 0.17, 0.13, 0.25), linewidths=0.4)
        coll.set_zorder(depth)
        ax.add_collection3d(coll)
    w, d = (v / 1000 for v in room["size"])
    h = room["height"] / 1000
    ax.set_xlim(-0.2, w + 0.2)
    ax.set_ylim(-0.2, d + 0.2)
    ax.set_zlim(0, h)
    ax.set_box_aspect((w + 0.4, d + 0.4, h))
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    ax.set_facecolor("#f8f3e9")
    ax.set_proj_type("persp", focal_length=0.6) if view != "top" else ax.set_proj_type("ortho")
    title = view.replace("_", " ").title() if view.startswith("wall") else view.title()
    fig.text(0.03, 0.95, f"{room['title']} · {title}", fontsize=22, family="serif", color="#2b2620")
    fig.text(0.03, 0.91, "sample render for testing", fontsize=13, color="#7a6f62")
    fig.savefig(path, facecolor=fig.get_facecolor())


# ---------- pack ----------

def make_room(room, out: Path, index: int, inputs_only: bool = False) -> None:
    folder = out / f"{index}_{room['name'].lower()}"
    designer = folder if inputs_only else folder / "upload_as_designer"
    designer.mkdir(parents=True, exist_ok=True)

    dxf = designer / f"{room['name']}_PLAN_ELEVATION.dxf"
    make_dxf(room, dxf)
    dxf_render(str(dxf), str(designer / f"{room['name']}_PLAN_ELEVATION.pdf"))  # PDF of the same drawing
    make_style_board(room, designer / "style_board.jpg")
    make_palette(room, designer / "material_palette.png")
    if room.get("list_rows"):  # furniture list (first row = column names)
        import openpyxl

        from app.furniture_list import HELP

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Furniture"
        for row in room["list_rows"]:
            ws.append(row)
        help_ws = wb.create_sheet("How to fill")
        for row in HELP:
            help_ws.append(row)
        wb.save(designer / f"{room['name']}_FURNITURE_LIST.xlsx")
    if inputs_only:
        print(f"{room['title']}: upload files written to {folder}")
        return

    admin = folder / "upload_as_admin"
    (admin / "renders").mkdir(parents=True, exist_ok=True)
    (admin / "stand_ins").mkdir(parents=True, exist_ok=True)
    for view in VIEWS:
        make_render(room, admin / "renders" / f"{view}.png", view)
    make_glb(room, admin / "model.glb")
    (admin / "stand_ins" / "project.blend").write_bytes(b"BLENDER-v300" + b"\0" * 64)
    (admin / "stand_ins" / "model.fbx").write_bytes(b"Kaydara FBX Binary  \x00\x1a\x00" + b"\0" * 64)
    print(f"{room['title']}: written to {folder}")


def main(out_dir: str, inputs_only: bool = False, room_set: str = "kitchen_hall") -> None:
    out = Path(out_dir)
    for i, room in enumerate(ROOM_SETS[room_set], start=1):
        make_room(room, out, i, inputs_only)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sets = [a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--set=")]
    if len(args) != 1 or (sets and sets[0] not in ROOM_SETS):
        sys.exit(__doc__ + "Room sets: " + ", ".join(ROOM_SETS))
    main(args[0], inputs_only="--inputs-only" in sys.argv, room_set=sets[0] if sets else "kitchen_hall")
