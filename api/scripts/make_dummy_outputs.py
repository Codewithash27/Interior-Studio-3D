"""Make dummy output files for testing the admin upload and the result screen.

Usage: python scripts/make_dummy_outputs.py <out_dir>

Writes renders/*.png (placeholder pictures), model.glb (a simple room you can
turn in the 3D viewer), and stand-in project.blend / model.fbx files.
Nothing here is real 3D processing.
"""
import json
import struct
import sys
from pathlib import Path

from matplotlib.figure import Figure

RENDERS = ["front", "bed_wall", "wardrobe_wall", "window_wall", "wall_d", "top", "ceiling"]
COLORS = ["#d9c7a7", "#cbb592", "#bfa57f", "#e3d5bc", "#c9b89c", "#b39b78", "#efe6d6"]


def make_render(path: Path, name: str, color: str) -> None:
    fig = Figure(figsize=(16, 10), dpi=80)
    fig.patch.set_facecolor(color)
    fig.text(0.5, 0.55, name.replace("_", " ").title(), ha="center", va="center", fontsize=64, family="serif", color="#3b3024")
    fig.text(0.5, 0.40, "sample render", ha="center", va="center", fontsize=28, color="#5c4c38")
    fig.savefig(path, facecolor=color)


def box(minp, maxp):
    """24 vertices (4 per face, with normals) and 36 indices for a box."""
    (x0, y0, z0), (x1, y1, z1) = minp, maxp
    faces = [
        ((0, 0, 1), [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]),
        ((0, 0, -1), [(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)]),
        ((1, 0, 0), [(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)]),
        ((-1, 0, 0), [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)]),
        ((0, 1, 0), [(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)]),
        ((0, -1, 0), [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]),
    ]
    pos, nor, idx = [], [], []
    for i, (n, quad) in enumerate(faces):
        pos += quad
        nor += [n] * 4
        b = i * 4
        idx += [b, b + 1, b + 2, b, b + 2, b + 3]
    return pos, nor, idx


def make_glb(path: Path) -> None:
    # a 4.2 m x 3.0 m room, 2.7 m high (y is up in glTF)
    parts = [
        ((0, -0.05, 0), (4.2, 0, 3.0), (0.62, 0.50, 0.36)),  # floor
        ((0, 0, 0), (4.2, 2.7, 0.1), (0.93, 0.90, 0.84)),  # back wall
        ((0, 0, 0), (0.1, 2.7, 3.0), (0.90, 0.86, 0.78)),  # left wall
        ((4.1, 0, 0), (4.2, 2.7, 3.0), (0.90, 0.86, 0.78)),  # right wall
        ((1.2, 0, 0.1), (3.0, 0.5, 2.2), (0.80, 0.72, 0.60)),  # bed
        ((1.1, 0, 0.1), (3.1, 1.2, 0.2), (0.55, 0.43, 0.30)),  # headboard
    ]
    blob = bytearray()
    views, accessors, meshes, nodes, materials = [], [], [], [], []

    def add_view(data: bytes, target: int) -> int:
        while len(blob) % 4:
            blob.append(0)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data), "target": target})
        blob.extend(data)
        return len(views) - 1

    for i, (lo, hi, rgb) in enumerate(parts):
        pos, nor, idx = box(lo, hi)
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
        materials.append({"pbrMetallicRoughness": {"baseColorFactor": [*rgb, 1], "metallicFactor": 0, "roughnessFactor": 0.8}})
        meshes.append({"primitives": [{"attributes": {"POSITION": a, "NORMAL": a + 1}, "indices": a + 2, "material": i}]})
        nodes.append({"mesh": i})

    while len(blob) % 4:
        blob.append(0)
    gltf = {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": list(range(len(nodes)))}],
        "nodes": nodes,
        "meshes": meshes,
        "materials": materials,
        "accessors": accessors,
        "bufferViews": views,
        "buffers": [{"byteLength": len(blob)}],
    }
    js = json.dumps(gltf, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    total = 12 + 8 + len(js) + 8 + len(blob)
    out = struct.pack("<4sII", b"glTF", 2, total)
    out += struct.pack("<I4s", len(js), b"JSON") + js
    out += struct.pack("<I4s", len(blob), b"BIN\x00") + bytes(blob)
    path.write_bytes(out)


def main(out_dir: str) -> None:
    out = Path(out_dir)
    (out / "renders").mkdir(parents=True, exist_ok=True)
    for name, color in zip(RENDERS, COLORS):
        make_render(out / "renders" / f"{name}.png", name, color)
    make_glb(out / "model.glb")
    # stand-ins with the right file signatures only
    (out / "project.blend").write_bytes(b"BLENDER-v300" + b"\0" * 64)
    (out / "model.fbx").write_bytes(b"Kaydara FBX Binary  \x00\x1a\x00" + b"\0" * 64)
    print(f"dummy outputs written to {out}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
