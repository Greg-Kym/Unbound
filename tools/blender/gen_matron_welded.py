"""
UNBOUND — Continuous Welded Subsurf Sculpt of THE MATRON (Phase 4.1 Fix)
Replaces disconnected floating spheres/cylinders with ONE continuous, organically welded
hunched caretaker silhouette (matching docs/concept_art/the_matron_dormitory.jpg):
  - Single smooth lofted hunched body + draped filthy apron skirt (zero seams/gaps!)
  - Connected shoulders -> elbows -> forearms -> splayed gnarled claw fingers
  - Connected curved hunch neck -> wrinkled head + subtle smoky antique spectacles (no cartoon glow eyes!)
  - Connected right hand gripping a realistic rusted iron storm lantern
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


def make_mat(name, color=(0.4, 0.4, 0.4, 1), rough=0.75, metal=0.0, em=(0, 0, 0, 1), em_str=0.0):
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


def finish_subsurf_uv(obj, mat, subsurf=2, uv_scale=0.6):
    obj.data.materials.append(mat)
    if subsurf > 0:
        mod = obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    for p in obj.data.polygons:
        p.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for l in f.loops:
            co = l.vert.co
            if az >= ax and az >= ay:
                l[uv].uv = (co.x * uv_scale, co.y * uv_scale)
            elif ax >= ay and ax >= az:
                l[uv].uv = (co.y * uv_scale, co.z * uv_scale)
            else:
                l[uv].uv = (co.x * uv_scale, co.z * uv_scale)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def make_tube_chain(name, pts_radii, segs=14, mat=None, subsurf=1, close_ends=True):
    """Builds ONE continuous organic curved limb/neck/torso loft along (Vector, rx, ry) control stations."""
    mesh = bpy.data.meshes.new(name + "_m")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    rings = []
    n = len(pts_radii)
    for i, (pos, rx, ry, fold_amp) in enumerate(pts_radii):
        p = Vector(pos)
        if i == 0:
            tan = (Vector(pts_radii[1][0]) - p).normalized()
        elif i == n - 1:
            tan = (p - Vector(pts_radii[i - 1][0])).normalized()
        else:
            tan = (Vector(pts_radii[i + 1][0]) - Vector(pts_radii[i - 1][0])).normalized()
        ref = Vector((1, 0, 0)) if abs(tan.x) < 0.85 else Vector((0, 1, 0))
        side_x = ref.cross(tan).normalized()
        side_y = tan.cross(side_x).normalized()
        ring = []
        for s in range(segs):
            a = s * (math.tau / segs)
            fold = fold_amp * (0.6 * math.sin(a * 5.0 + i * 0.4) + 0.4 * math.cos(a * 3.0))
            pt = p + side_x * (math.cos(a) * (rx + fold)) + side_y * (math.sin(a) * (ry + fold))
            ring.append(bm.verts.new(pt))
        rings.append(ring)
    for i in range(n - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i][ns], rings[i + 1][ns], rings[i + 1][s]))
    if close_ends:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    finish_subsurf_uv(obj, mat, subsurf=subsurf)
    return obj


def make_cyl(name, r1, r2, h, loc, rot, mat, segs=14):
    m = bpy.data.meshes.new(name + "_m")
    o = bpy.data.objects.new(name, m)
    bpy.context.collection.objects.link(o)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r1, radius2=r2, depth=h)
    bm.to_mesh(m)
    bm.free()
    o.location = Vector(loc)
    o.rotation_euler = Euler(rot, "XYZ")
    finish_subsurf_uv(o, mat, subsurf=0)
    return o


def make_sphere(name, r, scale, loc, mat, subsurf=1):
    m = bpy.data.meshes.new(name + "_m")
    o = bpy.data.objects.new(name, m)
    bpy.context.collection.objects.link(o)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=r)
    bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
    bm.to_mesh(m)
    bm.free()
    o.location = Vector(loc)
    finish_subsurf_uv(o, mat, subsurf=subsurf)
    return o


def build_the_matron():
    clear_scene()
    m_apron = make_mat("mat_dorm_wallpaper", (0.34, 0.35, 0.30, 1.0), rough=0.88)
    m_dress = make_mat("mat_worn_wood", (0.14, 0.15, 0.14, 1.0), rough=0.90)
    m_skin = make_mat("mat_backlit_cloth", (0.48, 0.44, 0.38, 1.0), rough=0.76)
    m_hair = make_mat("mat_wet_slate", (0.12, 0.13, 0.14, 1.0), rough=0.88)
    m_iron = make_mat("mat_rusted_iron", (0.12, 0.12, 0.13, 1.0), rough=0.45, metal=0.84)
    # Subtle dusty smoky glass spectacles (NOT cartoon bright white ping-pong eyes!)
    m_glass = make_mat("mat_wet_slate", (0.24, 0.28, 0.22, 1.0), rough=0.14, metal=0.15)
    m_lantern = make_mat("mat_matron_lantern", (0.85, 0.96, 0.56, 1.0), rough=0.15, em=(0.82, 0.94, 0.46, 1.0), em_str=7.2)

    root = bpy.data.objects.new("TheMatron", None)
    bpy.context.collection.objects.link(root)

    # 1. Grounded continuous legs tucked solidly UP inside the hem of her long skirt (Z=0.0..1.15m)
    for side, sx in [("LeftLeg", -0.36), ("RightLeg", 0.36)]:
        lp = bpy.data.objects.new(side, None)
        lp.location = (sx, 0.0, 0.95)
        lp.parent = root
        bpy.context.collection.objects.link(lp)
        leg = make_tube_chain(side + "_Tube", [
            ((0, 0, 0.18), 0.17, 0.17, 0.0),
            ((0, -0.02, -0.35), 0.14, 0.15, 0.0),
            ((0, 0.02, -0.78), 0.11, 0.12, 0.0),
            ((0, -0.04, -0.92), 0.15, 0.24, 0.0),
        ], segs=12, mat=m_dress, subsurf=1)
        leg.parent = lp

    # 2. ONE CONTINUOUS WELDED HUNCHED BODY + APRON SKIRT + CURVED NECK (ZERO FLOATING PARTS!)
    torso_piv = bpy.data.objects.new("TorsoPivot", None)
    torso_piv.location = (0, 0, 0.85)
    torso_piv.parent = root
    bpy.context.collection.objects.link(torso_piv)

    body_stations = [
        ((0, 0.06, -0.42), 0.82, 0.72, 0.055),  # Draped frayed skirt hem overlapping legs!
        ((0, 0.05,  0.10), 0.74, 0.66, 0.040),  # Lower skirt
        ((0, 0.02,  0.65), 0.64, 0.58, 0.028),  # Cinched waist (keyring belt wraps here)
        ((0, 0.12,  1.25), 0.78, 0.74, 0.025),  # Heavy hunched chest
        ((0, 0.28,  1.88), 0.88, 0.92, 0.030),  # Massive rounded caretaker humpback!
        ((0, 0.02,  2.22), 0.68, 0.64, 0.020),  # Upper shoulders curving forward
        ((0, -0.45, 2.15), 0.36, 0.38, 0.010),  # Thick hunched neck leaning forward into head
        ((0, -0.78, 2.02), 0.24, 0.24, 0.005),  # Head base junction
    ]
    body_mesh = make_tube_chain("MatronBodyWelded", body_stations, segs=20, mat=m_apron, subsurf=1)
    body_mesh.parent = torso_piv

    # Heavy iron rope belt + rusted keyring snugly around waist (Z = 0.65 in torso space)
    belt = make_cyl("WaistBelt", 0.68, 0.69, 0.10, (0, 0.02, 0.65), (0, 0, 0), m_iron, segs=20)
    belt.parent = torso_piv
    for k in range(3):
        key = make_cyl(f"Key_{k}", 0.022, 0.030, 0.32, (-0.52 + k * 0.06, -0.44, 0.44), (0.1, 0.1 * k, 0), m_iron, segs=8)
        key.parent = torso_piv

    # 3. HEAD CONNECTED DIRECTLY TO NECK JUNCTION (0, -0.78, 2.02)
    head_piv = bpy.data.objects.new("HeadPivot", None)
    head_piv.location = (0, -0.76, 2.04)
    head_piv.parent = torso_piv
    bpy.context.collection.objects.link(head_piv)

    head_mesh = make_tube_chain("MatronHeadSculpt", [
        ((0,  0.14,  0.04), 0.26, 0.26, 0.0),
        ((0, -0.10,  0.18), 0.44, 0.48, 0.015),  # Broad hunched cranium
        ((0, -0.34,  0.06), 0.38, 0.44, 0.018),  # Wrinkled face / cheeks
        ((0, -0.42, -0.18), 0.26, 0.28, 0.010),  # Jutting chin
    ], segs=16, mat=m_skin, subsurf=1)
    head_mesh.parent = head_piv

    nose = make_sphere("CrookedNose", 0.11, (0.8, 1.45, 0.9), (0, -0.62, 0.02), m_skin, subsurf=1)
    nose.parent = head_piv
    hair = make_sphere("MessyBun", 0.36, (1.1, 1.15, 0.85), (0, 0.22, 0.34), m_hair, subsurf=1)
    hair.parent = head_piv

    # Vintage round dark-rimmed spectacles with dim smoky glass lenses (realistic eerie glint!)
    for side, gx in [("SpecL", -0.19), ("SpecR", 0.19)]:
        rim = make_cyl(side + "_Rim", 0.175, 0.175, 0.055, (gx, -0.56, 0.14), (math.radians(90), 0, 0), m_iron, segs=18)
        rim.parent = head_piv
        lens = make_cyl(side + "_Lens", 0.145, 0.145, 0.03, (gx, -0.57, 0.14), (math.radians(90), 0, 0), m_glass, segs=18)
        lens.parent = head_piv

    # 4. CONTINUOUS CONNECTED LEFT CLAW ARM (Anchored solidly inside left shoulder!)
    l_arm = bpy.data.objects.new("LeftArm", None)
    l_arm.location = (-0.64, 0.05, 1.82)
    l_arm.parent = torso_piv
    bpy.context.collection.objects.link(l_arm)

    l_tube = make_tube_chain("LeftArmWelded", [
        ((0.18,  0.00,  0.02), 0.22, 0.22, 0.0),   # Embedded inside shoulder
        ((-0.14, -0.16, -0.42), 0.15, 0.16, 0.01), # Upper arm
        ((-0.22, -0.34, -0.96), 0.12, 0.12, 0.01), # Bent elbow
        ((-0.24, -0.78, -1.52), 0.10, 0.10, 0.0),  # Long gaunt forearm
        ((-0.24, -0.94, -1.72), 0.13, 0.10, 0.0),  # Palm
    ], segs=12, mat=m_skin, subsurf=1)
    l_tube.parent = l_arm
    for fi in range(4):
        fx = -0.34 + fi * 0.068
        f_tube = make_tube_chain(f"LFinger_{fi}", [
            ((fx, -0.94, -1.72), 0.026, 0.026, 0.0),
            ((fx, -1.04, -1.94), 0.020, 0.020, 0.0),
            ((fx, -1.02, -2.14), 0.012, 0.012, 0.0),
        ], segs=8, mat=m_skin, subsurf=0)
        f_tube.parent = l_arm

    # 5. CONTINUOUS CONNECTED RIGHT LANTERN ARM (Anchored solidly inside right shoulder -> gripping lantern!)
    r_arm = bpy.data.objects.new("RightArm", None)
    r_arm.location = (0.64, 0.05, 1.82)
    r_arm.parent = torso_piv
    bpy.context.collection.objects.link(r_arm)

    r_tube = make_tube_chain("RightArmWelded", [
        ((-0.18,  0.00,  0.02), 0.22, 0.22, 0.0),  # Embedded inside shoulder
        ((0.12,  -0.36, -0.26), 0.15, 0.16, 0.01), # Upper arm reaching forward
        ((0.10,  -0.84, -0.48), 0.12, 0.12, 0.01), # Elbow
        ((0.02,  -1.44, -0.44), 0.095, 0.095, 0.0),# Forearm holding lantern out ahead
        ((0.00,  -1.66, -0.42), 0.12, 0.12, 0.0),  # Clenched hand gripping handle
    ], segs=12, mat=m_skin, subsurf=1)
    r_tube.parent = r_arm

    # Hanging wrought-iron boss storm lantern connected cleanly to clenched hand (0, -1.66, -0.46)!
    lan_piv = bpy.data.objects.new("BossLanternPivot", None)
    lan_piv.location = (0.0, -1.66, -0.48)
    lan_piv.parent = r_arm
    bpy.context.collection.objects.link(lan_piv)
    for part in [
        make_cyl("LanRing", 0.07, 0.07, 0.03, (0, 0, -0.05), (math.radians(90), 0, 0), m_iron, 10),
        make_cyl("LanCap", 0.30, 0.12, 0.20, (0, 0, -0.22), (0, 0, 0), m_iron, 12),
        make_cyl("LanBase", 0.32, 0.28, 0.18, (0, 0, -0.86), (0, 0, 0), m_iron, 12),
        make_cyl("LanCore", 0.18, 0.20, 0.48, (0, 0, -0.54), (0, 0, 0), m_lantern, 12),
    ]:
        part.parent = lan_piv
    for k in range(4):
        a = k * (math.tau / 4.0)
        b = make_cyl(f"LanBar_{k}", 0.022, 0.022, 0.56, (math.cos(a) * 0.25, math.sin(a) * 0.25, -0.54), (0, 0, 0), m_iron, 6)
        b.parent = lan_piv

    out_path = os.path.join(OUT_DIR, "the_matron.glb")
    bpy.ops.export_scene.gltf(filepath=out_path, export_format="GLB", export_yup=True, export_materials="EXPORT")
    print(f"Exported WELDED The Matron: {out_path} ({os.path.getsize(out_path)//1024} KB)")


if __name__ == "__main__":
    build_the_matron()
