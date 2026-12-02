"""Furniture library (runs inside Blender). Each builder draws one item in its own space:
width W along X (-W/2..W/2), depth D along Y with the FRONT at -D/2, height from 0 up. Metres."""
from shapes import box, cylinder, empty, finish, material, sphere, textured

COLOURS = {  # usual colour per type (sRGB)
    "sofa": "#8c7b6a", "armchair": "#9aa98f", "bed": "#cdbfa8", "wardrobe": "#cfc3ae", "oven_tower": "#a68a64",
    "counter": "#e8e2d6", "island": "#a68a64", "wall_cabinet": "#cfc3ae", "fridge": "#d9d9d6", "sink": "#b9c2c7",
    "hob": "#2b2b2b", "desk": "#a68a64", "table": "#a68a64", "coffee_table": "#6e5238", "side_table": "#6e5238",
    "dining_table": "#8a5a33", "stool": "#5c4c38", "chair": "#6e5238", "tv_unit": "#a68a64", "tv": "#1f1f1f",
    "bookshelf": "#cfc3ae", "rug": "#c9b89c", "plant": "#5f7f52", "lamp": "#b08d57", "light": "#b08d57",
    "curtain": "#d8cfc0", "mirror": "#c9d6dc", "wc": "#f7f7f5", "shower": "#dfe9ec", "bathtub": "#f7f7f5",
    "item": "#bfb4a3",
}
DARK = "#3a3530"
METAL = "#9a9a96"
WOOD = "#8a6a48"


def is_light(code: str) -> bool:
    """A near-white colour (white basin, WC)."""
    c = code.lstrip("#")
    return sum(int(c[i:i + 2], 16) for i in (0, 2, 4)) > 3 * 225


def wood(code: str):
    """Wood in this colour, with grain."""
    return textured(code, "wood", 0.55)


def cloth(code: str, rough=0.9):
    """Fabric in this colour, with a woven surface."""
    return textured(code, "fabric", rough)


def shade(code: str, f: float) -> str:
    """Lighter (f > 1) or darker (f < 1) version of a colour."""
    c = code.lstrip("#")
    rgb = [min(255, int(int(c[i:i + 2], 16) * f)) for i in (0, 2, 4)]
    return "#" + "".join(f"{v:02x}" for v in rgb)


def legs(p, W, D, h, mat, inset=0.04, size=0.04, name="leg"):
    for i, (x, y) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)]):
        cx, cy = x * (W / 2 - inset - size / 2), y * (D / 2 - inset - size / 2)
        box(f"{name}{i}", cx - size / 2, cy - size / 2, 0, cx + size / 2, cy + size / 2, h, mat, p)


def doors(p, W, z0, z1, y_front, mat, handle, n=None, handle_at="side"):
    """Door panels across the front with handles."""
    n = n or max(1, round(W / 0.55))
    gap, step = 0.004, W / n
    for i in range(n):
        x0, x1 = -W / 2 + i * step + gap, -W / 2 + (i + 1) * step - gap
        box(f"door{i}", x0, y_front - 0.018, z0 + gap, x1, y_front, z1 - gap, mat, p)
        if handle_at == "side":
            hx = x1 - 0.04 if i % 2 == 0 else x0 + 0.03
            hz = min(z1 - 0.12, z0 + 1.1) if z1 - z0 > 1.2 else z1 - 0.12
            box(f"handle{i}", hx, y_front - 0.035, hz - 0.08, hx + 0.012, y_front - 0.018, hz + 0.08, handle, p)
        else:  # along the bottom (wall cabinets)
            box(f"handle{i}", x0 + 0.05, y_front - 0.035, z0 + 0.03, x1 - 0.05, y_front - 0.018, z0 + 0.045, handle, p)


# ---------- seating ----------

def sofa(p, W, D, H, col, seats=None):
    body, cush, legs_mat = cloth(col), cloth(shade(col, 1.12)), wood(WOOD)
    arm = min(0.16, W * 0.12)
    back = min(0.22, D * 0.25)
    legs(p, W, D, 0.08, legs_mat, size=0.035)
    box("base", -W / 2, -D / 2, 0.08, W / 2, D / 2, 0.38, body, p, bevel=0.02)
    box("back", -W / 2, D / 2 - back, 0.38, W / 2, D / 2, H, body, p, bevel=0.04)
    box("armL", -W / 2, -D / 2, 0.38, -W / 2 + arm, D / 2 - back, 0.62, body, p, bevel=0.04)
    box("armR", W / 2 - arm, -D / 2, 0.38, W / 2, D / 2 - back, 0.62, body, p, bevel=0.04)
    inner = W - 2 * arm
    n = seats or max(1, min(4, round(inner / 0.62)))
    step = inner / n
    for i in range(n):
        x0 = -W / 2 + arm + i * step
        box(f"seat{i}", x0 + 0.01, -D / 2 + 0.03, 0.38, x0 + step - 0.01, D / 2 - back, 0.5, cush, p, bevel=0.04)
        box(f"backcush{i}", x0 + 0.02, D / 2 - back - 0.14, 0.5, x0 + step - 0.02, D / 2 - back, H - 0.06, cush, p,
            bevel=0.05)


def armchair(p, W, D, H, col):
    sofa(p, W, D, H, col, seats=1)


def chair(p, W, D, H, col):
    frame, seat = wood(col), wood(shade(col, 1.2))
    legs(p, W, D, 0.44, frame, inset=0.02, size=0.035)
    box("seat", -W / 2, -D / 2, 0.44, W / 2, D / 2, 0.48, seat, p, bevel=0.01)
    box("back", -W / 2, D / 2 - 0.04, 0.48, W / 2, D / 2, H, frame, p, bevel=0.01)


def stool(p, W, D, H, col):
    frame = wood(col)
    r = min(W, D) / 2
    cylinder("seat", 0, 0, H - 0.05, H, r, material(shade(col, 1.25)), p, segments=24)
    legs(p, W * 0.8, D * 0.8, H - 0.05, frame, inset=0.0, size=0.03)
    box("ring", -W * 0.3, -D * 0.3, 0.25, W * 0.3, D * 0.3, 0.27, finish("steel"), p)


# ---------- beds and storage ----------

def bed(p, W, D, H, col):
    frame, linen, pillow, head = wood(WOOD), cloth(col), cloth("#f3efe7"), cloth(shade(col, 0.8))
    hb = 0.08
    box("frame", -W / 2, -D / 2, 0.08, W / 2, D / 2 - hb, 0.3, frame, p, bevel=0.01)
    legs(p, W, D - hb, 0.08, frame, size=0.05)
    box("mattress", -W / 2 + 0.03, -D / 2 + 0.03, 0.3, W / 2 - 0.03, D / 2 - hb - 0.02, max(H, 0.5), linen, p,
        bevel=0.04)
    box("headboard", -W / 2 - 0.02, D / 2 - hb, 0.08, W / 2 + 0.02, D / 2, 1.1, head, p, bevel=0.03)
    top = max(H, 0.5)
    n = 2 if W > 1.1 else 1
    pw = (W - 0.2) / n
    for i in range(n):
        x0 = -W / 2 + 0.1 + i * pw
        box(f"pillow{i}", x0 + 0.03, D / 2 - hb - 0.42, top, x0 + pw - 0.03, D / 2 - hb - 0.06, top + 0.12, pillow, p,
            bevel=0.05)
    box("throw", -W / 2 + 0.02, -D / 2 + 0.02, top - 0.03, W / 2 - 0.02, -D / 2 + D * 0.35, top + 0.02,
        cloth(shade(col, 0.75)), p, bevel=0.02)


def wardrobe(p, W, D, H, col):
    body = wood(col)
    box("body", -W / 2, -D / 2 + 0.02, 0, W / 2, D / 2, H, body, p)
    doors(p, W, 0.08, H, -D / 2 + 0.02, wood(shade(col, 1.06)), finish("steel"))


def oven_tower(p, W, D, H, col):
    wardrobe(p, W, D, H, col)
    box("oven", -W / 2 + 0.05, -D / 2 - 0.002, 0.85, W / 2 - 0.05, -D / 2 + 0.01, 1.45, material(DARK, 0.2), p)
    box("ovenglass", -W / 2 + 0.1, -D / 2 - 0.006, 0.95, W / 2 - 0.1, -D / 2, 1.3, material("#101418", 0.1), p)


def counter(p, W, D, H, col, top_col="#d9d9d6"):
    body = wood(col)
    box("plinth", -W / 2, -D / 2 + 0.06, 0, W / 2, D / 2, 0.1, material(DARK), p)
    box("body", -W / 2, -D / 2 + 0.02, 0.1, W / 2, D / 2, H - 0.04, body, p)
    box("top", -W / 2 - 0.01, -D / 2 - 0.01, H - 0.04, W / 2 + 0.01, D / 2, H, finish("marble"), p)
    doors(p, W, 0.1, H - 0.04, -D / 2 + 0.02, wood(shade(col, 1.05)), finish("steel"))


def island(p, W, D, H, col):
    counter(p, W, D, H, col, top_col="#ece9e2")


def wall_cabinet(p, W, D, H, col):
    box("body", -W / 2, -D / 2 + 0.02, 0, W / 2, D / 2, H, wood(col), p)
    doors(p, W, 0, H, -D / 2 + 0.02, wood(shade(col, 1.06)), finish("steel"), handle_at="bottom")


def bookshelf(p, W, D, H, col):
    shelf = wood(col)
    t = 0.025
    box("back", -W / 2, D / 2 - 0.01, 0, W / 2, D / 2, H, wood(shade(col, 0.85)), p)
    box("sideL", -W / 2, -D / 2, 0, -W / 2 + t, D / 2, H, shelf, p)
    box("sideR", W / 2 - t, -D / 2, 0, W / 2, D / 2, H, shelf, p)
    n = max(3, round(H / 0.38))
    books = ["#7a4a3a", "#3d5a6c", "#b08d57", "#5f7f52", "#8c7b6a", "#a3473b"]
    for i in range(n + 1):
        z = i * (H - t) / n
        box(f"shelf{i}", -W / 2 + t, -D / 2, z, W / 2 - t, D / 2 - 0.01, z + t, shelf, p)
        if i < n:  # a few books on each shelf
            x = -W / 2 + t + 0.03
            for k in range(int((W - 0.3) / 0.06)):
                if (i + k) % 5 == 4:
                    x += 0.06
                    continue
                bh = 0.18 + 0.06 * ((i * 7 + k * 3) % 3)
                box(f"book{i}_{k}", x, -D / 2 + 0.05, z + t, x + 0.035, D / 2 - 0.04, z + t + bh,
                    material(books[(i + k) % len(books)]), p)
                x += 0.045


# ---------- tables ----------

def table(p, W, D, H, col):
    top = wood(col)
    box("top", -W / 2, -D / 2, H - 0.04, W / 2, D / 2, H, top, p, bevel=0.005)
    legs(p, W, D, H - 0.04, top, size=0.05)


def coffee_table(p, W, D, H, col):
    top = wood(col)
    box("top", -W / 2, -D / 2, H - 0.05, W / 2, D / 2, H, top, p, bevel=0.01)
    box("shelf", -W / 2 + 0.06, -D / 2 + 0.06, 0.1, W / 2 - 0.06, D / 2 - 0.06, 0.12, top, p)
    legs(p, W, D, H - 0.05, top, inset=0.02, size=0.05)


def side_table(p, W, D, H, col):
    body = wood(col)
    box("body", -W / 2, -D / 2, 0.08, W / 2, D / 2, H, body, p, bevel=0.005)
    box("drawer", -W / 2 + 0.03, -D / 2 - 0.01, H - 0.2, W / 2 - 0.03, -D / 2, H - 0.04, wood(shade(col, 1.15)), p)
    legs(p, W, D, 0.08, body, inset=0.02, size=0.03)


def desk(p, W, D, H, col):
    table(p, W, D, H, col)
    box("drawers", W / 2 - min(0.45, W * 0.35), -D / 2 + 0.02, H - 0.2, W / 2 - 0.05, D / 2 - 0.05, H - 0.04,
        wood(shade(col, 1.1)), p)


# ---------- kitchen ----------

def fridge(p, W, D, H, col):
    body = finish("steel") if col == COLOURS["fridge"] else material(col, 0.3, 0.4)
    box("body", -W / 2, -D / 2, 0, W / 2, D / 2, H, body, p, bevel=0.01)
    split = H * 0.62
    box("doorLow", -W / 2 + 0.01, -D / 2 - 0.012, 0.05, W / 2 - 0.01, -D / 2, split - 0.01, body, p)
    box("doorTop", -W / 2 + 0.01, -D / 2 - 0.012, split + 0.01, W / 2 - 0.01, -D / 2, H - 0.02, body, p)
    steel = finish("chrome")
    for name, z in (("h1", split - 0.35), ("h2", split + 0.1)):
        box(name, W / 2 - 0.08, -D / 2 - 0.05, z, W / 2 - 0.06, -D / 2 - 0.012, z + 0.3, steel, p)


def sink(p, W, D, H, col):
    steel = finish("porcelain") if is_light(col) else finish("steel") if col == COLOURS["sink"] else material(col, 0.25, 0.9)
    tap = finish("chrome")
    box("rim", -W / 2, -D / 2, 0, W / 2, D / 2, 0.012, steel, p)
    box("basin", -W / 2 + 0.05, -D / 2 + 0.05, 0.012, W / 2 - 0.05, D / 2 - 0.08, 0.014, material("#6c7479", 0.3, 0.8),
        p)
    cylinder("tap", 0, D / 2 - 0.04, 0.012, 0.3, 0.015, tap, p)
    box("spout", -0.012, D / 2 - 0.2, 0.28, 0.012, D / 2 - 0.03, 0.3, tap, p)


def hob(p, W, D, H, col):
    box("glass", -W / 2, -D / 2, 0, W / 2, D / 2, 0.01, material(col, 0.1), p)
    ring = material("#5a5a5a", 0.4)
    for i, (x, y) in enumerate([(-0.25, -0.25), (0.25, -0.25), (-0.25, 0.25), (0.25, 0.25)]):
        cylinder(f"burner{i}", x * W, y * D, 0.01, 0.014, min(W, D) * 0.14, ring, p, segments=24)


# ---------- living ----------

def tv_unit(p, W, D, H, col):
    box("body", -W / 2, -D / 2, 0.1, W / 2, D / 2, H, wood(col), p, bevel=0.005)
    doors(p, W, 0.12, H - 0.02, -D / 2, wood(shade(col, 1.1)), finish("steel"),
          n=max(2, round(W / 0.6)), handle_at="bottom")
    legs(p, W, D, 0.1, material(DARK), inset=0.05, size=0.03)


def tv(p, W, D, H, col):
    box("frame", -W / 2, -D / 2, 0, W / 2, D / 2, H, material(col, 0.3), p)
    box("screen", -W / 2 + 0.015, -D / 2 - 0.002, 0.015, W / 2 - 0.015, -D / 2, H - 0.015, material("#0b0e12", 0.05), p)


def rug(p, W, D, H, col):
    box("rug", -W / 2, -D / 2, 0, W / 2, D / 2, max(H, 0.012), cloth(col, 0.95), p, bevel=0.005)
    box("border", -W / 2 + 0.08, -D / 2 + 0.08, max(H, 0.012), W / 2 - 0.08, D / 2 - 0.08, max(H, 0.012) + 0.001,
        cloth(shade(col, 1.12), 0.95), p)


def plant(p, W, D, H, col):
    r = min(W, D) / 2
    cylinder("pot", 0, 0, 0, H * 0.28, r * 0.6, material("#cdbfa8", 0.6), p, segments=20)
    leaf = material(col, 0.8)
    sphere("leaves1", 0, 0, H * 0.55, r * 0.9, leaf, p)
    sphere("leaves2", r * 0.3, -r * 0.2, H * 0.78, r * 0.7, material(shade(col, 1.15), 0.8), p)
    sphere("leaves3", -r * 0.3, r * 0.2, H * 0.85, r * 0.6, leaf, p)


def lamp(p, W, D, H, col):
    brass = finish("brass") if col == COLOURS["lamp"] else material(col, 0.3, 0.8)
    cylinder("base", 0, 0, 0, 0.03, min(W, D) * 0.4, brass, p, segments=24)
    cylinder("pole", 0, 0, 0.03, H - 0.3, 0.012, brass, p)
    cylinder("shade", 0, 0, H - 0.32, H, min(W, D) * 0.45, material("#f3efe7", 0.9), p, segments=24)


def light(p, W, D, H, col, room_h=2.7, z=2.15):
    brass = finish("brass") if col == COLOURS["light"] else material(col, 0.3, 0.8)
    cylinder("shade", 0, 0, 0, H, min(W, D) / 2, brass, p, segments=24)
    cylinder("cord", 0, 0, H, max(room_h - z, H + 0.05), 0.004, material(DARK), p)


def curtain(p, W, D, H, col):
    fabric = cloth(col, 0.95)
    n = max(4, round(W / 0.12))
    step = W / n
    for i in range(n):
        y0 = -D / 2 + (0.02 if i % 2 else 0)
        box(f"fold{i}", -W / 2 + i * step, y0, 0.02, -W / 2 + (i + 1) * step, y0 + max(D * 0.4, 0.03), H, fabric, p)
    box("rail", -W / 2, -D / 2, H, W / 2, D / 2, H + 0.03, finish("steel"), p)


def mirror(p, W, D, H, col):
    box("frame", -W / 2, -D / 2, 0, W / 2, D / 2, H, finish("brass"), p)
    box("glass", -W / 2 + 0.04, -D / 2 - 0.002, 0.04, W / 2 - 0.04, -D / 2, H - 0.04, finish("mirror"), p)


# ---------- bathroom ----------

def wc(p, W, D, H, col):
    """Wall-hung look: cistern at the back, rounded bowl, seat and lid."""
    china = finish("porcelain") if is_light(col) else material(col, 0.15)
    cw = min(W * 0.9, 0.42)
    box("cistern", -cw / 2, D / 2 - 0.18, 0.4, cw / 2, D / 2, max(H, 0.75), china, p, bevel=0.03)
    box("button", -0.03, D / 2 - 0.1, max(H, 0.75), 0.03, D / 2 - 0.06, max(H, 0.75) + 0.008,
        finish("steel"), p)
    bw = min(W * 0.9, 0.38)
    box("base", -bw * 0.35, -D / 2 + 0.12, 0, bw * 0.35, D / 2 - 0.18, 0.3, china, p, bevel=0.04)
    box("bowl", -bw / 2, -D / 2 + 0.02, 0.25, bw / 2, D / 2 - 0.16, 0.4, china, p, bevel=0.07)
    box("seat", -bw / 2, -D / 2 + 0.02, 0.4, bw / 2, D / 2 - 0.16, 0.42, material("#f7f7f5", 0.3), p, bevel=0.06)


def shower(p, W, D, H, col):
    """Tray, glass on the front and left side (back and right are walls), head and mixer on the back wall."""
    box("tray", -W / 2, -D / 2, 0, W / 2, D / 2, 0.05, material("#f3f1ec", 0.3), p, bevel=0.01)
    glass, steel = finish("glass"), finish("chrome")
    gh = min(H, 2.0)
    box("glassFront", -W / 2, -D / 2, 0.05, W / 2, -D / 2 + 0.01, gh, glass, p)
    box("glassLeft", -W / 2, -D / 2, 0.05, -W / 2 + 0.01, D / 2, gh, glass, p)
    box("frameTop", -W / 2, -D / 2, gh, W / 2, -D / 2 + 0.02, gh + 0.02, steel, p)
    box("frameSide", -W / 2, -D / 2, gh, -W / 2 + 0.02, D / 2, gh + 0.02, steel, p)
    cylinder("pipe", 0, D / 2 - 0.03, 1.0, 2.0, 0.012, steel, p)
    cylinder("head", 0, D / 2 - 0.15, 1.98, 2.0, 0.11, steel, p, segments=24)
    box("arm", -0.01, D / 2 - 0.16, 1.99, 0.01, D / 2 - 0.02, 2.01, steel, p)
    box("mixer", -0.06, D / 2 - 0.05, 1.05, 0.06, D / 2 - 0.01, 1.15, steel, p, bevel=0.01)
    box("drain", -0.05, -0.05, 0.05, 0.05, 0.05, 0.052, material("#6c7479", 0.3, 0.8), p)


def bathtub(p, W, D, H, col):
    white = finish("porcelain") if is_light(col) else material(col, 0.15)
    box("outer", -W / 2, -D / 2, 0, W / 2, D / 2, H, white, p, bevel=0.03)
    box("water", -W / 2 + 0.08, -D / 2 + 0.08, H - 0.02, W / 2 - 0.08, D / 2 - 0.08, H - 0.01,
        material("#cfe0e6", 0.05), p)


def item(p, W, D, H, col):
    box("item", -W / 2, -D / 2, 0, W / 2, D / 2, H, material(col), p, bevel=0.01)


BUILDERS = {
    "sofa": sofa, "armchair": armchair, "chair": chair, "stool": stool, "bed": bed, "wardrobe": wardrobe,
    "oven_tower": oven_tower, "counter": counter, "island": island, "wall_cabinet": wall_cabinet,
    "bookshelf": bookshelf, "table": table, "dining_table": table, "coffee_table": coffee_table,
    "side_table": side_table, "desk": desk, "fridge": fridge, "sink": sink, "hob": hob, "tv_unit": tv_unit,
    "tv": tv, "rug": rug, "plant": plant, "lamp": lamp, "light": light, "curtain": curtain, "mirror": mirror,
    "wc": wc, "shower": shower, "bathtub": bathtub, "item": item,
}


def build(it: dict, n: int, room_h: float, collection):
    """Place one furniture entry from room.json (mm) in the scene."""
    rot = int(it.get("rotation") or 0) % 360
    w, d, h, z = it["w"] / 1000, it["d"] / 1000, it["h"] / 1000, it["z"] / 1000
    W, D = (w, d) if rot in (0, 180) else (d, w)  # the item's own width and depth
    cx, cy = it["x"] / 1000 + w / 2, it["y"] / 1000 + d / 2
    name = f"{n:02d}_{it['type']}"
    p = empty(name, cx, cy, z, rot, collection)
    colour = it.get("colour") or COLOURS.get(it["type"], COLOURS["item"])
    fn = BUILDERS.get(it["type"], item)
    if fn is light:
        light(p, W, D, h, colour, room_h=room_h, z=z)
    else:
        fn(p, W, D, h, colour)
    for child in p.children:  # keep everything in the same collection
        if child.name not in collection.objects:
            collection.objects.link(child)
            for c in child.users_collection:
                if c != collection:
                    c.objects.unlink(child)
    return p
