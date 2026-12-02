"""Make the small 3D house shown on the login page (runs inside Blender, once, by hand).

    blender --background --factory-startup --python scripts/make_login_house.py -- ../web/public/demo-house.glb

A simple low-poly house in the website's colours: warm white walls, charcoal roof, gold door and trims,
two round trees on a round lawn. Not part of the automatic build.
"""
import math
import os
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "builder_blender"))
from shapes import box, cylinder, material, mesh_object, sphere  # noqa: E402

WALL, ROOF, GOLD, GLASS = "#f4f1ea", "#2b3038", "#c8922e", "#9fc2d4"
GROUND, PATH, LEAF, TRUNK = "#cfd8c4", "#e6dccb", "#6f8f5f", "#6e5238"


def prism_roof(name, x0, x1, y0, y1, z0, ridge, mat, over=0.25):
    """Gable roof: ridge runs along x, slopes down to the front (y0) and back (y1)."""
    x0, x1, y0, y1 = x0 - over, x1 + over, y0 - over, y1 + over
    ym = (y0 + y1) / 2
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, ym, ridge), (x1, ym, ridge)]
    faces = [(0, 1, 5, 4), (3, 4, 5, 2), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]
    return mesh_object(name, v, faces, mat)


def gable(name, x, y0, y1, z0, ridge, mat):
    """Triangle wall at one end under the roof."""
    ym = (y0 + y1) / 2
    v = [(x, y0, z0), (x, y1, z0), (x, ym, ridge)]
    return mesh_object(name, v, [(0, 1, 2), (2, 1, 0)], mat)


def disc(name, r, z0, z1, mat, segments=48):
    return cylinder(name, 0, 0, z0, z1, r, mat, segments=segments)


def main(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    wall, roof, gold, glass = material(WALL, 0.8), material(ROOF, 0.6), material(GOLD, 0.35, 0.6), material(GLASS, 0.1)

    # round lawn with a path to the door
    disc("lawn", 4.2, -0.12, 0.0, material(GROUND, 0.95))
    box("path", -0.45, -4.1, 0.0, 0.45, -1.6, 0.02, material(PATH, 0.9))

    # main house (x: -2..2, y: -1.5..1.5) and a lower side wing
    box("body", -2.0, -1.5, 0.0, 2.0, 1.5, 2.4, wall, bevel=0.02)
    gable("gableL", -2.0, -1.5, 1.5, 2.4, 3.6, wall)
    gable("gableR", 2.0, -1.5, 1.5, 2.4, 3.6, wall)
    prism_roof("roof", -2.0, 2.0, -1.5, 1.5, 2.35, 3.65, roof)
    box("wing", 2.0, -1.0, 0.0, 3.4, 1.2, 1.7, wall, bevel=0.02)
    box("wingRoof", 1.95, -1.25, 1.7, 3.6, 1.45, 1.85, roof)
    box("chimney", 0.9, 0.2, 2.8, 1.35, 0.65, 4.0, roof)
    box("chimneyCap", 0.85, 0.15, 4.0, 1.4, 0.7, 4.06, gold)

    # door with a gold frame and a step
    box("doorFrame", -0.55, -1.53, 0.0, 0.55, -1.5, 2.0, gold)
    box("door", -0.45, -1.56, 0.05, 0.45, -1.52, 1.9, material(ROOF, 0.5))
    box("handle", 0.28, -1.6, 0.95, 0.33, -1.56, 1.05, gold)
    box("step", -0.7, -1.9, 0.0, 0.7, -1.5, 0.1, material(PATH, 0.8))

    # windows: gold frame + glass, front and side
    for i, cx in enumerate((-1.35, 1.35)):
        box(f"winFrame{i}", cx - 0.42, -1.53, 1.05, cx + 0.42, -1.5, 1.95, gold)
        box(f"win{i}", cx - 0.35, -1.56, 1.12, cx + 0.35, -1.52, 1.88, glass)
        box(f"sill{i}", cx - 0.48, -1.62, 1.0, cx + 0.48, -1.5, 1.05, gold)
    box("wingWinFrame", 2.35, -1.03, 0.7, 3.05, -1.0, 1.4, gold)
    box("wingWin", 2.42, -1.06, 0.77, 2.98, -1.02, 1.33, glass)
    box("gableWinFrame", -0.3, -1.53, 2.55, 0.3, -1.5, 3.15, gold)
    box("gableWin", -0.24, -1.56, 2.61, 0.24, -1.52, 3.09, glass)

    # two round trees
    for i, (tx, ty, s) in enumerate(((-3.0, -1.4, 1.0), (3.3, -2.4, 0.8))):
        cylinder(f"trunk{i}", tx, ty, 0.0, 0.9 * s, 0.09 * s, material(TRUNK, 0.8))
        sphere(f"leaves{i}", tx, ty, 1.35 * s, 0.6 * s, material(LEAF, 0.85))
        sphere(f"leavesTop{i}", tx + 0.1 * s, ty - 0.05 * s, 1.85 * s, 0.4 * s, material(LEAF, 0.85))

    # smooth spheres and the lawn edge a little
    for obj in bpy.data.objects:
        if obj.type == "MESH" and obj.name.startswith(("leaves", "lawn")):
            for poly in obj.data.polygons:
                poly.use_smooth = True

    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_apply=True)
    print(f"[house] saved {out}")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1])
