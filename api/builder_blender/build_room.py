"""Build the 3D room from room.json (runs inside Blender, in the background).

    blender --background --factory-startup --python build_room.py -- room.json out_dir

Writes to out_dir: model.glb, model.fbx, project.blend, renders/*.png.
Only room.json is read; it is made by the server from the uploaded drawing and furniture list.
"""
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import furniture  # noqa: E402
from shapes import (add_texture_coords, box, finish, hex_rgba, material, mesh_object, BOX_FACES,  # noqa: E402
                    textured, wall_piece)

WALL_COLOUR = "#efe9df"
FLOOR_COLOUR = "#cdb89a"
TILE_COLOUR = "#e6e1d8"
TILED_ROOMS = ("toilet", "bath", "wash", "wc", "powder", "kitchen", "utility", "laundry")
BACKGROUND = "#f8f3e9"


def log(msg):
    print(f"[build] {msg}", flush=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"


def new_collection(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def oriented_box(name, origin, u, v, len_u, len_v, z0, z1, mat, collection):
    """Box from origin, len_u along unit u and len_v along unit v (both flat), z0..z1."""
    o = Vector((origin[0], origin[1], 0))
    U, V = Vector((u[0], u[1], 0)) * len_u, Vector((v[0], v[1], 0)) * len_v
    base = [o, o + U, o + U + V, o + V]
    verts = [(p.x, p.y, z0) for p in base] + [(p.x, p.y, z1) for p in base]
    faces = BOX_FACES if (U.cross(V)).z > 0 else [tuple(reversed(f)) for f in BOX_FACES]
    return mesh_object(name, verts, faces, mat, collection=collection)


def floor(pts, t, mat, col):
    """Floor slab with the room's own shape (L-shaped rooms get an L-shaped floor), under the walls too."""
    n = len(pts)
    edges = [((b[1] - a[1]), -(b[0] - a[0])) for a, b in zip(pts, pts[1:] + pts[:1])]
    outer = []
    for i, (x, y) in enumerate(pts):  # move each corner out by the wall thickness (square corners)
        (ux, uy), (vx, vy) = edges[i - 1], edges[i]
        lu, lv = math.hypot(ux, uy) or 1, math.hypot(vx, vy) or 1
        outer.append((x + t * (ux / lu + vx / lv), y + t * (uy / lu + vy / lv)))
    verts = [(x, y, 0.0) for x, y in outer] + [(x, y, -0.05) for x, y in outer]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    faces += [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    return mesh_object("floor", verts, faces, mat, collection=col)


def inner_plane(name, a, u, n, t0, t1, z0, z1, depth, mat, col):
    """A flat panel facing into the room, `depth` behind the wall's inside face (negative = in front).
    With a one-sided material it is invisible from outside, like the walls."""
    def p(t, z):
        return (a[0] + u[0] * t + n[0] * depth, a[1] + u[1] * t + n[1] * depth, z)
    verts = [p(t0, z0), p(t1, z0), p(t1, z1), p(t0, z1)]
    return mesh_object(name, verts, [(0, 3, 2, 1)], mat, collection=col)


# ---------- room ----------

def build_room(room, col):
    pts = [(x / 1000, y / 1000) for x, y in room["outline"]]
    H = room["height"] / 1000
    t = room.get("wall_thickness", 150) / 1000
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    tiled = any(w in (room.get("name") or "").lower() for w in TILED_ROOMS)  # wet rooms get tiles
    if tiled:
        floor_mat = textured(TILE_COLOUR, "tiles", 0.25, group="room")
    else:
        floor_mat = textured(FLOOR_COLOUR, "wood_floor", 0.5, group="room")
    floor(pts, t, floor_mat, col)
    wall_mat = material(WALL_COLOUR, 0.9, one_sided=True, group="room")
    skirting = material("#e3dccd", 0.7, group="room")
    frame_mat = material("#f3efe7", 0.5, one_sided=True, group="room")
    door_mat = material("#a68a64", 0.6, one_sided=True, group="room")
    glass = finish("glass", group="room", one_sided=True)  # real glass (lets light through in the viewer)
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        length = math.dist(a, b)
        u = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        n = (u[1], -u[0])  # outward (outline is counter-clockwise)
        inward = (-n[0], -n[1])
        ops = sorted((o for o in room["openings"] if o["wall"] == i), key=lambda o: o["from"])
        # wall pieces between and around the openings; the ends reach into the corners
        cursor = -t
        for k, o in enumerate(ops):
            f, to = o["from"] / 1000, o["to"] / 1000
            if f > cursor:
                wall_piece(f"wall{i}_{k}", a, u, n, cursor, f, 0, H, t, wall_mat, col)
            if o["type"] == "door":
                top = min(o.get("height", 2100) / 1000, H - 0.05)
                wall_piece(f"lintel{i}_{k}", a, u, n, f, to, top, H, t, wall_mat, col)
                # door: leaf in the opening + trim around it, seen only from inside the room
                inner_plane(f"door{i}_{k}", a, u, n, f + 0.02, to - 0.02, 0.0, top - 0.02, t * 0.5, door_mat, col)
                inner_plane(f"doortrimL{i}_{k}", a, u, n, f - 0.06, f + 0.02, 0, top + 0.06, -0.012, frame_mat, col)
                inner_plane(f"doortrimR{i}_{k}", a, u, n, to - 0.02, to + 0.06, 0, top + 0.06, -0.012, frame_mat, col)
                inner_plane(f"doortrimT{i}_{k}", a, u, n, f - 0.06, to + 0.06, top - 0.02, top + 0.06, -0.012,
                            frame_mat, col)
                inner_plane(f"handle{i}_{k}", a, u, n, to - 0.16, to - 0.06, 1.0, 1.04, t * 0.5 - 0.02,
                            finish("steel", group="room", one_sided=True), col)
            else:
                sill = o.get("sill", 900) / 1000
                top = min(sill + o.get("height", 1200) / 1000, H - 0.05)
                wall_piece(f"below{i}_{k}", a, u, n, f, to, 0, sill, t, wall_mat, col)
                wall_piece(f"above{i}_{k}", a, u, n, f, to, top, H, t, wall_mat, col)
                # window: glass, frame and bars, seen only from inside the room
                inner_plane(f"glass{i}_{k}", a, u, n, f, to, sill, top, t * 0.5, glass, col)
                for s, (z0, z1) in enumerate(((sill, sill + 0.05), (top - 0.05, top))):
                    inner_plane(f"winframe{i}_{k}_{s}", a, u, n, f, to, z0, z1, t * 0.5 - 0.01, frame_mat, col)
                bars = max(1, round((to - f) / 0.7))
                for s in range(bars + 1):
                    p0 = f + s * (to - f - 0.05) / bars
                    inner_plane(f"winbar{i}_{k}_{s}", a, u, n, p0, p0 + 0.05, sill, top, t * 0.5 - 0.01, frame_mat,
                                col)
                inner_plane(f"sill{i}_{k}", a, u, n, f - 0.05, to + 0.05, sill - 0.04, sill, -0.015, frame_mat, col)
            cursor = to
        end = length + t
        if end > cursor:
            wall_piece(f"wall{i}_end", a, u, n, cursor, end, 0, H, t, wall_mat, col)
        # skirting along the wall, skipping doors
        cursor = 0.0
        for o in ops + [{"type": "end", "from": length * 1000, "to": length * 1000}]:
            f = o["from"] / 1000
            if o["type"] != "window" and f - cursor > 0.05:
                start = (a[0] + u[0] * cursor, a[1] + u[1] * cursor)
                oriented_box(f"skirt{i}_{cursor:.2f}", start, u, inward, f - cursor, 0.012, 0, 0.08, skirting, col)
            if o["type"] != "window":
                cursor = o["to"] / 1000
    return pts, H


# ---------- renders ----------

def setup_render():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x, scene.render.resolution_y = 1600, 1000
    scene.render.image_settings.file_format = "PNG"
    sh = scene.display.shading
    sh.light = "STUDIO"
    sh.color_type = "MATERIAL"
    sh.show_shadows = True
    sh.shadow_intensity = 0.35
    sh.show_cavity = True
    sh.cavity_type = "BOTH"
    sh.show_backface_culling = True  # walls between the camera and the room disappear
    sh.show_object_outline = True
    sh.object_outline_color = (0.25, 0.2, 0.15)
    world = bpy.data.worlds.new("bg")
    world.color = hex_rgba(BACKGROUND)[:3]
    scene.world = world


def look_at(cam, target):
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def render_views(pts, H, out_dir):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    size = max(max(xs) - min(xs), max(ys) - min(ys), H * 1.25)  # small rooms are tall: keep the walls in view
    target = (cx, cy, H * 0.3)
    cam_data = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("camera", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    os.makedirs(os.path.join(out_dir, "renders"), exist_ok=True)
    # name: (angle around the room, 0 = from the front/bottom of the plan; height angle)
    views = {"front": (-90, 32), "corner_left": (-135, 38), "corner_right": (-45, 38), "left_side": (180, 30),
             "right_side": (0, 30), "back": (90, 32)}
    for name, (az, el) in views.items():
        cam_data.type = "PERSP"
        cam_data.lens = 26
        dist = size * 1.2 + 1.2
        a, e = math.radians(az), math.radians(el)
        cam.location = (cx + dist * math.cos(e) * math.cos(a), cy + dist * math.cos(e) * math.sin(a),
                        H * 0.3 + dist * math.sin(e))
        look_at(cam, target)
        shoot(out_dir, name)
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = size * 1.2 + 0.6
    cam.location = (cx, cy, H + 10)
    cam.rotation_euler = (0, 0, 0)
    shoot(out_dir, "top")


def shoot(out_dir, name):
    bpy.context.scene.render.filepath = os.path.join(out_dir, "renders", f"{name}.png")
    bpy.ops.render.render(write_still=True)
    log(f"render {name}.png")


# ---------- main ----------

def main(room_path, out_dir):
    start = time.time()
    with open(room_path, encoding="utf-8") as f:
        room = json.load(f)
    clear_scene()
    os.makedirs(out_dir, exist_ok=True)
    room_col, furn_col = new_collection("Room"), new_collection("Furniture")
    pts, H = build_room(room, room_col)
    for n, it in enumerate(room["furniture"]):
        furniture.build(it, n, H, furn_col)
    add_texture_coords()
    log(f"built {len(room['furniture'])} furniture items")

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out_dir, "project.blend"))
    bpy.ops.export_scene.gltf(filepath=os.path.join(out_dir, "model.glb"), export_format="GLB", export_apply=True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(out_dir, "model.fbx"), use_mesh_modifiers=True,
                             apply_scale_options="FBX_SCALE_ALL")
    log("saved project.blend, model.glb, model.fbx")
    setup_render()
    render_views(pts, H, out_dir)
    log(f"done in {time.time() - start:.1f}s")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(args) != 2:
        sys.exit("usage: blender --background --python build_room.py -- room.json out_dir")
    main(*args)
