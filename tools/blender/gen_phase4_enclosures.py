"""
UNBOUND — Phase 4 Enclosed Diorama Architecture Props (Blender 4.2)
Matches docs/concept_art/the_matron_dormitory.jpg & zone_1c_furnace_kitchen.jpg:
  - dorm_ceiling_rafters.glb : Enclosed dark timber ceiling beams + swaying hanging tattered laundry line
  - kitchen_exhaust_fan.glb  : Giant circular recessed backlit kitchen fan with spinning FanBlades node
"""
import os
import math
import bpy
import bmesh
from mathutils import Vector, Euler

OUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "game", "assets", "models"))
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, color=(0.3, 0.3, 0.3, 1), rough=0.75, metal=0.0, em=(0, 0, 0, 1), em_str=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        if em_str > 0.0 and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = em
            bsdf.inputs["Emission Strength"].default_value = em_str
    return mat


def assign_and_uv(obj, mat, bevel=0.015):
    obj.data.materials.append(mat)
    if bevel > 0.0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    for p in obj.data.polygons:
        p.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops:
            l[uv].uv = (l.vert.co.x * 0.5, l.vert.co.z * 0.5)
    bm.to_mesh(obj.data)
    bm.free()


def make_box(name, sz, loc, rot=(0, 0, 0), mat=None, bevel=0.02):
    m = bpy.data.meshes.new(name + "_m")
    o = bpy.data.objects.new(name, m)
    bpy.context.collection.objects.link(o)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(sz), verts=bm.verts)
    bm.to_mesh(m)
    bm.free()
    o.location = Vector(loc)
    o.rotation_euler = Euler(rot, "XYZ")
    assign_and_uv(o, mat, bevel)
    return o


def build_dorm_ceiling_rafters():
    clear_scene()
    m_wood = make_mat("mat_worn_wood", (0.18, 0.13, 0.10, 1), rough=0.78)
    m_cloth = make_mat("mat_backlit_cloth", (0.45, 0.48, 0.44, 1), rough=0.90)
    m_iron = make_mat("mat_rusted_iron", (0.14, 0.14, 0.15, 1), rough=0.5, metal=0.7)

    # Enclosed dark timber ceiling roof deck + heavy transverse rafters (6m span, Z = 5.1m)
    make_box("CeilingSlab", (6.05, 4.6, 0.28), (0, 0.0, 5.25), mat=m_wood, bevel=0.02)
    for rx in [-2.6, -0.9, 0.9, 2.6]:
        make_box(f"Rafter_{rx}", (0.28, 4.6, 0.36), (rx, 0.0, 4.98), mat=m_wood, bevel=0.02)
    make_box("LongBeam", (6.05, 0.30, 0.34), (0, -1.6, 4.95), mat=m_wood, bevel=0.02)

    # Clothesline wire + 3 hanging tattered orphanage bedsheets (matching the_matron_dormitory.jpg!)
    make_box("LaundryWire", (5.8, 0.025, 0.025), (0, 0.55, 4.15), (0, 0.04, 0), mat=m_iron, bevel=0.0)
    for idx, lx in enumerate([-1.75, 0.15, 1.85]):
        sh_m = bpy.data.meshes.new(f"HangingRag_{idx}_m")
        sh = bpy.data.objects.new(f"HangingRag_{idx}", sh_m)
        bpy.context.collection.objects.link(sh)
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=6, y_segments=6, size=1.0)
        for v in bm.verts:
            xn, yn = v.co.x, v.co.y
            rag = 0.16 * math.sin(xn * 9.0 + idx) if yn < -0.6 else 0.0
            v.co = Vector((lx + xn * 0.48, 0.55 + 0.05 * math.sin(xn * 5.0), 3.60 + yn * 0.56 + rag))
        bm.to_mesh(sh_m)
        bm.free()
        assign_and_uv(sh, m_cloth, bevel=0.0)

    out = os.path.join(OUT_DIR, "dorm_ceiling_rafters.glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True, export_materials="EXPORT")
    print(f"Exported {out} ({os.path.getsize(out)//1024} KB)")


def build_kitchen_exhaust_fan():
    clear_scene()
    m_iron = make_mat("mat_rusted_iron", (0.14, 0.15, 0.16, 1), rough=0.45, metal=0.82)
    m_glow = make_mat("mat_beacon_glow", (0.68, 0.88, 1.0, 1), rough=0.1, em=(0.62, 0.84, 1.0, 1), em_str=5.5)

    # Backlit glowing circular vent disc + dark iron casing ring + protective wire grid
    m_disc = bpy.data.meshes.new("BackGlow_m")
    disc = bpy.data.objects.new("BackGlow", m_disc)
    bpy.context.collection.objects.link(disc)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=22, radius1=0.92, radius2=0.92, depth=0.08)
    bm.to_mesh(m_disc)
    bm.free()
    disc.location = (0, 0.18, 0)
    disc.rotation_euler = Euler((math.radians(90), 0, 0), "XYZ")
    assign_and_uv(disc, m_glow, bevel=0.0)

    # Outer bezel ring segments
    for k in range(16):
        a = k * (math.tau / 16.0)
        make_box(f"Rim_{k}", (0.42, 0.34, 0.14), (math.cos(a) * 0.96, 0.0, math.sin(a) * 0.96),
                 (0, -a + math.pi * 0.5, 0), mat=m_iron, bevel=0.015)

    # Spinning FanBlades pivot node (rotated continuously in Godot!)
    blades_piv = bpy.data.objects.new("FanBlades", None)
    blades_piv.location = (0, -0.02, 0)
    bpy.context.collection.objects.link(blades_piv)
    hub = make_box("FanHub", (0.28, 0.24, 0.28), (0, 0, 0), mat=m_iron, bevel=0.04)
    hub.parent = blades_piv
    for k in range(5):
        a = k * (math.tau / 5.0)
        bl = make_box(f"Blade_{k}", (0.32, 0.04, 0.78), (math.cos(a) * 0.44, 0, math.sin(a) * 0.44),
                      (0.28, -a + math.pi * 0.5, 0), mat=m_iron, bevel=0.01)
        bl.parent = blades_piv

    out = os.path.join(OUT_DIR, "kitchen_exhaust_fan.glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True, export_materials="EXPORT")
    print(f"Exported {out} ({os.path.getsize(out)//1024} KB)")


if __name__ == "__main__":
    build_dorm_ceiling_rafters()
    build_kitchen_exhaust_fan()
    print("Phase 4 enclosed diorama props built!")
