"""Basic shapes and colours for the 3D build (runs inside Blender). Sizes in metres."""
import math
import os

import bmesh
import bpy

_materials = {}


def hex_rgba(code: str):
    code = code.lstrip("#")
    r, g, b = (int(code[i:i + 2], 16) / 255 for i in (0, 2, 4))
    # colours in the files are sRGB; Blender works in linear colour
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b)]
    return (*lin, 1.0)


def material(code: str, rough=0.7, metal=0.0, one_sided=False, group="furn", role=""):
    """One material per colour and group. One-sided ones hide from behind (walls).
    The name starts with the group ("room_" or "furn_") so the 3D viewer can hide furniture
    or switch colours off; `role` marks special parts (e.g. "glass")."""
    key = (code, rough, metal, one_sided, group, role)
    if key in _materials:
        return _materials[key]
    name = f"{group}_{role + '_' if role else ''}{code.lstrip('#')}{'_1s' if one_sided else ''}"
    mat = bpy.data.materials.new(name)
    rgba = hex_rgba(code)
    mat.diffuse_color = rgba  # used by the solid-colour renders
    mat.roughness = rough
    mat.metallic = metal
    if mat.node_tree:  # used by the GLB/FBX export
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = rgba
            bsdf.inputs["Roughness"].default_value = rough
            bsdf.inputs["Metallic"].default_value = metal
    mat.use_backface_culling = one_sided
    _materials[key] = mat
    return mat


# Real-world material values from physicallybased.info (CC0): colour in linear RGB, metalness,
# roughness (the database lists perfectly polished metals; home fittings are lightly brushed, so
# roughness is raised a little), IOR and transmission for glass.
FINISHES = {
    "steel": {"color": (0.669, 0.639, 0.598), "metal": 1.0, "rough": 0.32},      # stainless, brushed
    "chrome": {"color": (0.654, 0.685, 0.701), "metal": 1.0, "rough": 0.08},     # taps, shower
    "brass": {"color": (0.910, 0.778, 0.423), "metal": 1.0, "rough": 0.3},       # lamps, frames
    "aluminium": {"color": (0.916, 0.923, 0.924), "metal": 1.0, "rough": 0.25},
    "mirror": {"color": (0.991, 0.985, 0.974), "metal": 1.0, "rough": 0.02},     # silver
    "porcelain": {"color": (0.745, 0.745, 0.723), "metal": 0.0, "rough": 0.06, "ior": 1.5},
    "marble": {"color": (0.830, 0.791, 0.753), "metal": 0.0, "rough": 0.15, "ior": 1.5},
    "concrete": {"color": (0.510, 0.510, 0.510), "metal": 0.0, "rough": 0.6, "ior": 1.5},
    "glass": {"color": (0.984, 0.995, 0.995), "metal": 0.0, "rough": 0.0, "ior": 1.52, "transmission": 1.0},
    "rubber": {"color": (0.023, 0.023, 0.023), "metal": 0.0, "rough": 0.7, "ior": 1.5},
}


def finish(kind: str, group="furn", one_sided=False):
    """A material with real-world values (see FINISHES). Glass lets light through in the 3D viewer."""
    key = ("finish", kind, group, one_sided)
    if key in _materials:
        return _materials[key]
    f = FINISHES[kind]
    role = "glass_" if kind in ("glass", "mirror") else ""
    mat = bpy.data.materials.new(f"{group}_{role}{kind}{'_1s' if one_sided else ''}")
    rgba = (*f["color"], 1.0)
    # the solid-colour renders cannot show see-through glass: give it a light blue tint there
    mat.diffuse_color = (0.62, 0.74, 0.8, 1.0) if kind == "glass" else rgba
    mat.metallic = f["metal"]
    mat.roughness = f["rough"]
    if mat.node_tree:
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            values = {"Base Color": rgba, "Metallic": f["metal"], "Roughness": f["rough"],
                      "IOR": f.get("ior"), "Transmission Weight": f.get("transmission")}
            for name, value in values.items():
                if value is not None and name in bsdf.inputs:
                    bsdf.inputs[name].default_value = value
    mat.use_backface_culling = one_sided
    _materials[key] = mat
    return mat


# Surface textures from ambientCG (CC0), see textures/CREDITS.txt. Each is a grey "detail" picture
# (grain, weave, tile lines) that is multiplied with the item's own colour, plus a normal map for relief.
# Values: (metres covered by one copy of the picture, relief strength).
TEXTURES = {"wood_floor": (1.8, 0.5), "wood": (1.2, 0.35), "fabric": (0.5, 0.6), "tiles": (1.8, 0.4)}
TEXTURE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
DETAIL_MEAN = 0.694  # average of the detail pictures (sRGB 217) in linear colour


def _image(file, colour_data):
    img = bpy.data.images.load(os.path.join(TEXTURE_DIR, file), check_existing=True)
    img.colorspace_settings.name = "sRGB" if colour_data else "Non-Color"
    return img


def textured(code: str, kind: str, rough=0.6, group="furn"):
    """Material in the given colour with a surface texture (kind: wood_floor, wood, fabric, tiles).
    Needs texture coordinates: call add_texture_coords() once everything is built."""
    key = ("tex", code, kind, rough, group)
    if key in _materials:
        return _materials[key]
    mat = material(code, rough, group=group, role=kind)
    _materials[key] = mat
    tile, strength = TEXTURES[kind]
    mat["tile_m"] = tile
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    # colour = detail picture x item colour (scaled so the average comes out as the item colour)
    detail = nodes.new("ShaderNodeTexImage")
    detail.image = _image(f"{kind}_detail.jpg", True)
    mix = nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    rgba = hex_rgba(code)
    mix.inputs[7].default_value = (*[min(1.0, c / DETAIL_MEAN) for c in rgba[:3]], 1.0)
    links.new(detail.outputs["Color"], mix.inputs[6])
    links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    # relief
    normal = nodes.new("ShaderNodeTexImage")
    normal.image = _image(f"{kind}_normal.jpg", False)
    nmap = nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = strength
    links.new(normal.outputs["Color"], nmap.inputs["Color"])
    links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def add_texture_coords():
    """Give every textured object texture coordinates from its position in the room (box projection),
    so the grain is the same size on every item and lines up across neighbours."""
    bpy.context.view_layer.update()
    for obj in bpy.data.objects:
        if obj.type != "MESH" or not obj.data.materials or not obj.data.materials[0]:
            continue
        tile = obj.data.materials[0].get("tile_m")
        if not tile:
            continue
        me, mw = obj.data, obj.matrix_world
        rot = mw.to_3x3()
        uv = me.uv_layers.new(name="UVMap").data
        for poly in me.polygons:
            nx, ny, nz = (abs(c) for c in rot @ poly.normal)
            for li in poly.loop_indices:
                p = mw @ me.vertices[me.loops[li].vertex_index].co
                u, v = (p.x, p.y) if nz >= max(nx, ny) else (p.x, p.z) if ny >= nx else (p.y, p.z)
                uv[li].uv = (u / tile, v / tile)


def mesh_object(name, verts, faces, mat, parent=None, collection=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    obj = bpy.data.objects.new(name, me)
    (collection or bpy.context.scene.collection).objects.link(obj)
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


BOX_FACES = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def box(name, x0, y0, z0, x1, y1, z1, mat, parent=None, bevel=0.0, collection=None):
    """Axis-aligned box (in the parent's space). bevel > 0 softens the edges (cushions)."""
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    obj = mesh_object(name, v, BOX_FACES, mat, parent, collection)
    if bevel > 0:
        mod = obj.modifiers.new("soft", "BEVEL")
        mod.width = min(bevel, (x1 - x0) / 2.2, (y1 - y0) / 2.2, (z1 - z0) / 2.2)
        mod.segments = 3
    return obj


def cylinder(name, cx, cy, z0, z1, radius, mat, parent=None, segments=16, collection=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius, radius2=radius, depth=z1 - z0)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    (collection or bpy.context.scene.collection).objects.link(obj)
    obj.location = (cx, cy, (z0 + z1) / 2)
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def sphere(name, cx, cy, cz, radius, mat, parent=None, collection=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=radius)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    (collection or bpy.context.scene.collection).objects.link(obj)
    obj.location = (cx, cy, cz)
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def wall_piece(name, a, u, n, t0, t1, z0, z1, thick, mat, collection=None):
    """A piece of wall along a room edge: from a, along unit u (t0..t1), outward along n.
    The face that looks out of the room is left off, so from outside you see in (doll's-house view)."""
    def p(t, s, z):
        return (a[0] + u[0] * t + n[0] * s, a[1] + u[1] * t + n[1] * s, z)
    v = [p(t0, 0, z0), p(t1, 0, z0), p(t1, thick, z0), p(t0, thick, z0),
         p(t0, 0, z1), p(t1, 0, z1), p(t1, thick, z1), p(t0, thick, z1)]
    # inner face (looks into the room), top and bottom; no outer face and no end faces
    # (ends would show as posts at doors and corners when looking in from outside).
    # Corner order sets which way each face looks (needed for the one-sided walls).
    faces = [(0, 4, 5, 1), (7, 6, 5, 4), (1, 2, 3, 0)]
    return mesh_object(name, v, faces, mat, collection=collection)


def empty(name, x, y, z, rot_deg, collection=None):
    obj = bpy.data.objects.new(name, None)
    (collection or bpy.context.scene.collection).objects.link(obj)
    obj.location = (x, y, z)
    obj.rotation_euler = (0, 0, math.radians(rot_deg))
    return obj
