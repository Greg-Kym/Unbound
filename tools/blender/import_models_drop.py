"""
UNBOUND — Automated Hero Sculpt Importer & Mobile 60 FPS Optimizer (Blender 4.2)
Processes any sculpted .glb files dropped into Unbound/models_drop/:
  - the_matron.glb  -> normalized to 4.15m tall, mobile-decimated (~14k tris), floor pivot Z=0
  - kid_ember.glb   -> normalized to 0.88m tall, mobile-decimated (~6.5k tris), auto-rigged with 7 NLA clips if static!
  - kid_moss.glb    -> normalized to 0.88m tall, mobile-decimated (~6.5k tris), auto-rigged with 7 NLA clips if static!
  - kid_rust.glb    -> normalized to 0.88m tall, mobile-decimated (~6.5k tris), auto-rigged with 7 NLA clips if static!
  - kid_ash.glb     -> normalized to 0.88m tall, mobile-decimated (~6.5k tris), auto-rigged with 7 NLA clips if static!

Run:
  blender --background --python tools/blender/import_models_drop.py
"""
import os
import math
import bpy
from mathutils import Vector, Euler

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DROP_DIR = os.path.join(REPO_ROOT, "models_drop")
OUT_DIR = os.path.join(REPO_ROOT, "game", "assets", "models")

SPECS = {
    "the_matron.glb": {"height": 4.15, "max_tris": 14000, "kind": "boss"},
    "kid_ember.glb":  {"height": 0.90, "max_tris": 6500,  "kind": "kid"},
    "kid_moss.glb":   {"height": 0.90, "max_tris": 6500,  "kind": "kid"},
    "kid_rust.glb":   {"height": 0.90, "max_tris": 6500,  "kind": "kid"},
    "kid_ash.glb":    {"height": 0.90, "max_tris": 6500,  "kind": "kid"},
}


def compute_bounds(meshes):
    bpy.context.view_layer.update()
    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    for m in meshes:
        for c in m.bound_box:
            wc = m.matrix_world @ Vector(c)
            min_v.x = min(min_v.x, wc.x)
            min_v.y = min(min_v.y, wc.y)
            min_v.z = min(min_v.z, wc.z)
            max_v.x = max(max_v.x, wc.x)
            max_v.y = max(max_v.y, wc.y)
            max_v.z = max(max_v.z, wc.z)
    return min_v, max_v


def apply_auto_rig_for_kid(meshes, target_h: float):
    """Binds an unrigged sculpted kid mesh to a clean Skeleton3D with smooth spatial weights + 7 animations."""
    import sys
    sys.path.insert(0, os.path.dirname(__file__))
    from gen_rigged_characters import build_kid_armature, bake_kid_animations

    arm = build_kid_armature()
    # Assign smooth height/X-based weights so sculpted coats, heads, arms & legs deform naturally!
    for m in meshes:
        m.parent = arm
        mod = m.modifiers.new("Armature", "ARMATURE")
        mod.object = arm
        vgs = {b.name: m.vertex_groups.new(name=b.name) for b in arm.data.bones}
        for v in m.data.vertices:
            co = m.matrix_world @ v.co
            z = co.z
            x = co.x
            if z > target_h * 0.68:
                vgs["Head"].add([v.index], 1.0, "REPLACE")
            elif z > target_h * 0.34:
                if abs(x) > target_h * 0.16:
                    side = "L" if x < 0 else "R"
                    if z > target_h * 0.50:
                        vgs[f"UpperArm{side}"].add([v.index], 1.0, "REPLACE")
                    else:
                        vgs[f"Forearm{side}"].add([v.index], 1.0, "REPLACE")
                else:
                    t = (z - target_h * 0.34) / (target_h * 0.34)
                    vgs["Pelvis"].add([v.index], max(0.0, 1.0 - t * 2.0), "ADD")
                    vgs["Spine"].add([v.index], 1.0 - abs(t - 0.5) * 2.0, "ADD")
                    vgs["Chest"].add([v.index], max(0.0, (t - 0.5) * 2.0), "ADD")
            else:
                side = "L" if x < 0 else "R"
                if z > target_h * 0.17:
                    vgs[f"Thigh{side}"].add([v.index], 1.0, "REPLACE")
                else:
                    vgs[f"Shin{side}"].add([v.index], 1.0, "REPLACE")
    bake_kid_animations(arm)
    return arm


def process_drop_file(fname: str, cfg: dict):
    src = os.path.join(DROP_DIR, fname)
    if not os.path.exists(src):
        return False

    print(f"=== Importing AI Sculpt: {fname} ===")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)

    armatures = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        print(f"  [WARN] No meshes found in {fname}")
        return False

    # Mobile 60 FPS polycount optimization (preserves UVs and baked PBR textures!)
    total_polys = sum(len(m.data.polygons) for m in meshes)
    max_tris = cfg["max_tris"]
    if total_polys > max_tris:
        ratio = max(0.02, float(max_tris) / float(total_polys))
        for m in meshes:
            if len(m.data.polygons) > 400:
                mod = m.modifiers.new("MobileDecimate", "DECIMATE")
                mod.ratio = ratio
                bpy.context.view_layer.objects.active = m
                bpy.ops.object.modifier_apply(modifier=mod.name)

    # Normalize scale, floor pivot Z=0, and horizontal centering
    min_v, max_v = compute_bounds(meshes)
    size = max_v - min_v
    scale_f = cfg["height"] / max(1e-4, size.z)
    cx = 0.5 * (min_v.x + max_v.x)
    cy = 0.5 * (min_v.y + max_v.y)
    fz = min_v.z

    top_objs = [o for o in bpy.context.scene.objects if o.parent is None]
    for o in top_objs:
        o.location.x = (o.location.x - cx) * scale_f
        o.location.y = (o.location.y - cy) * scale_f
        o.location.z = (o.location.z - fz) * scale_f
        o.scale *= scale_f
    bpy.context.view_layer.update()

    # If unrigged static mesh (e.g. from Hunyuan3D / SPAR3D), apply transforms & auto-rig kids!
    if not armatures:
        bpy.ops.object.select_all(action="DESELECT")
        for m in meshes:
            m.select_set(True)
            bpy.context.view_layer.objects.active = m
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        if cfg["kind"] == "kid":
            apply_auto_rig_for_kid(meshes, cfg["height"])
        else:
            # Wrap Matron in expected TorsoPivot root so MatronBoss.gd animates her lumbering sway cleanly!
            root = bpy.data.objects.new("TheMatron", None)
            bpy.context.collection.objects.link(root)
            torso = bpy.data.objects.new("TorsoPivot", None)
            torso.location = (0, 0, 0.0)
            torso.parent = root
            bpy.context.collection.objects.link(torso)
            for m in meshes:
                m.parent = torso

    out_path = os.path.join(OUT_DIR, fname)
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        export_yup=True,
        export_materials="EXPORT",
        export_animations=True,
        export_nla_strips=True,
        export_image_format="JPEG",
        export_jpeg_quality=85,
    )
    new_polys = sum(len(m.data.polygons) for m in meshes)
    print(f"  [INSTALLED] {out_path} | polys: {total_polys} -> {new_polys} | {os.path.getsize(out_path)//1024} KB")
    return True


if __name__ == "__main__":
    count = 0
    for fname, cfg in SPECS.items():
        if process_drop_file(fname, cfg):
            count += 1
    print(f"Imported {count} custom AI sculpted model(s) into game/assets/models/!")
