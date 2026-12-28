"""
UNBOUND — Phase 4 Poly Haven CC0 Prop Packer (Blender 4.2)
Imports downloaded CC0 glTF models from Poly Haven, centers pivot cleanly at floor Z=0,
scales each to exact Little Nightmares diorama proportions, decimates gently if needed
for locked 60 FPS mobile Vulkan, and packs self-contained .glb files into game/assets/models/.
"""
import os
import json
import math
import bpy
from mathutils import Vector

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MANIFEST_PATH = os.path.join(REPO_ROOT, "tools", "assets", "_polyhaven_cache", "models_manifest.json")
OUT_DIR = os.path.join(REPO_ROOT, "game", "assets", "models")

# Exact diorama height targets (in meters — Little Nightmares oversized scale!)
TARGET_HEIGHTS = {
    "ph_lantern":        0.48,  # Ground Victorian storm lantern
    "ph_gothic_bed":     3.35,  # Colossal orphanage bed kids hide under!
    "ph_gothic_cabinet": 4.20,  # Towering crooked dormitory wardrobe
    "ph_vintage_drawer": 3.40,  # Tall antique chest of drawers
    "ph_wooden_crate":   0.92,  # Exact pushable wooden crate
    "ph_wooden_table":   1.55,  # Oversized kitchen butcher prep table
    "ph_enamel_pot":     0.72,  # Oversized kitchen pot
    "ph_wooden_bucket":  0.65,  # Aged wooden cellar bucket
}

# Target triangle budget per prop for smooth Android 60 FPS
MAX_TRIS = {
    "ph_gothic_bed":     12000,
    "ph_gothic_cabinet": 10000,
    "ph_vintage_drawer": 8000,
    "ph_wooden_table":   7000,
    "ph_wooden_crate":   5000,
    "ph_lantern":        6000,
    "ph_enamel_pot":     4000,
    "ph_wooden_bucket":  4000,
}


def pack_one(out_key: str, gltf_path: str):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=gltf_path)

    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        print(f"  [WARN] No meshes in {out_key}")
        return

    # Decimate high-poly scans gently while preserving silhouette & UVs for mobile GPU
    total_polys = sum(len(m.data.polygons) for m in meshes)
    budget = MAX_TRIS.get(out_key, 8000)
    if total_polys > budget:
        ratio = max(0.18, float(budget) / float(total_polys))
        for m in meshes:
            if len(m.data.polygons) > 300:
                mod = m.modifiers.new("MobileDecimate", "DECIMATE")
                mod.ratio = ratio
                bpy.context.view_layer.objects.active = m
                bpy.ops.object.modifier_apply(modifier=mod.name)

    # Compute combined world bounding box
    bpy.context.view_layer.update()
    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    for m in meshes:
        for corner in m.bound_box:
            wc = m.matrix_world @ Vector(corner)
            min_v.x = min(min_v.x, wc.x)
            min_v.y = min(min_v.y, wc.y)
            min_v.z = min(min_v.z, wc.z)
            max_v.x = max(max_v.x, wc.x)
            max_v.y = max(max_v.y, wc.y)
            max_v.z = max(max_v.z, wc.z)

    size = max_v - min_v
    if size.z < 1e-4:
        return

    target_h = TARGET_HEIGHTS.get(out_key, 1.0)
    scale_f = target_h / size.z
    center_x = 0.5 * (min_v.x + max_v.x)
    center_y = 0.5 * (min_v.y + max_v.y)
    floor_z = min_v.z

    # Parent top-level objects under a clean normalized root
    root = bpy.data.objects.new(out_key + "_Root", None)
    bpy.context.collection.objects.link(root)
    top_objs = [o for o in bpy.context.scene.objects if o.parent is None and o != root]
    for o in top_objs:
        o.parent = root
        o.location.x -= center_x
        o.location.y -= center_y
        o.location.z -= floor_z

    root.scale = (scale_f, scale_f, scale_f)

    # Rotate bed/table if longer side is along Y so they face 2.5D side-view cleanly along X!
    if out_key in ("ph_gothic_bed", "ph_wooden_table") and size.y > size.x * 1.15:
        root.rotation_euler.z = math.radians(90.0)

    out_path = os.path.join(OUT_DIR, f"{out_key}.glb")
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        export_yup=True,
        export_materials="EXPORT",
        export_image_format="JPEG",
        export_jpeg_quality=82,
    )
    new_polys = sum(len(m.data.polygons) for m in meshes)
    print(f"  [PACKED] {out_key}.glb | polys: {total_polys} -> {new_polys} | {os.path.getsize(out_path)//1024} KB")


if __name__ == "__main__":
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    for k, p in manifest.items():
        if os.path.exists(p):
            pack_one(k, p)
    print("All Poly Haven CC0 props packed for Godot Mobile!")
