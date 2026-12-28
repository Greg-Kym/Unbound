"""
UNBOUND — Headless Blender 4.2 Procedural Asset Pipeline v2 (Phase 1.5 Visual Overhaul)
Sculpted Catmull-Clark Subsurf miniature characters, rich Victorian attic houses,
multi-layer parallax city rooftops, wrought-iron storm lanterns, detailed Signal Lighthouse,
uneven beveled flagstone roof deck, and crooked brick chimney skylight.

Run:
  blender --background --python tools/blender/gen_phase1_assets.py
"""
import os
import math
import random
import bpy
import bmesh
from mathutils import Vector, Euler

OUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "game", "assets", "models"))
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_or_create_mat(name: str, base_color=(0.3, 0.3, 0.3, 1.0), roughness=0.7, metallic=0.0,
                      emission=(0, 0, 0, 1), emission_strength=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = base_color
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
        if emission_strength > 0.0 and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def assign_mat(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def apply_subsurf(obj, levels=2):
    mod = obj.modifiers.new(name="Subsurf", type="SUBSURF")
    mod.levels = levels
    mod.render_levels = levels
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


def smart_uv_and_smooth(obj, bevel_width=0.0, bevel_segs=2, shade_smooth=True, jitter=0.0, seed=42, uv_scale=0.5):
    if obj.type != "MESH":
        return
    if bevel_width > 0.0:
        mod = obj.modifiers.new(name="Bevel", type="BEVEL")
        mod.width = bevel_width
        mod.segments = bevel_segs
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(32.0)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)

    if jitter > 0.0:
        rng = random.Random(seed)
        for v in obj.data.vertices:
            v.co.x += rng.uniform(-jitter, jitter)
            v.co.y += rng.uniform(-jitter, jitter)
            v.co.z += rng.uniform(-jitter, jitter)

    if shade_smooth:
        for p in obj.data.polygons:
            p.use_smooth = True

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * uv_scale, co.y * uv_scale
            elif ax >= ay and ax >= az:
                u, v = co.y * uv_scale, co.z * uv_scale
            else:
                u, v = co.x * uv_scale, co.z * uv_scale
            loop[uv_layer].uv = (u, v)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def make_box(name, size, location=(0, 0, 0), rotation=(0, 0, 0), mat=None, bevel=0.02, jitter=0.0, seed=1, uv_scale=0.5):
    mesh = bpy.data.meshes.new(name + "_mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    if mat:
        assign_mat(obj, mat)
    smart_uv_and_smooth(obj, bevel_width=bevel, bevel_segs=2, shade_smooth=True, jitter=jitter, seed=seed, uv_scale=uv_scale)
    return obj


def make_cylinder(name, radius1, radius2, depth, segs=14, location=(0, 0, 0), rotation=(0, 0, 0), mat=None, bevel=0.01, uv_scale=0.5):
    mesh = bpy.data.meshes.new(name + "_mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius1, radius2=radius2, depth=depth
    )
    bm.to_mesh(mesh)
    bm.free()
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    if mat:
        assign_mat(obj, mat)
    smart_uv_and_smooth(obj, bevel_width=bevel, bevel_segs=2, shade_smooth=True, uv_scale=uv_scale)
    return obj


def make_sphere(name, radius, segs=16, rings=10, scale=(1, 1, 1), location=(0, 0, 0), mat=None):
    mesh = bpy.data.meshes.new(name + "_mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = Vector(location)
    if mat:
        assign_mat(obj, mat)
    smart_uv_and_smooth(obj, bevel_width=0.0, shade_smooth=True)
    return obj


def make_pitched_roof_prism(name, width, depth, height, location=(0, 0, 0), rotation=(0, 0, 0), mat=None, bevel=0.03):
    """Triangular Victorian gable prism (ridge along X or Y)."""
    mesh = bpy.data.meshes.new(name + "_mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    hw, hd = width * 0.5, depth * 0.5
    v0 = bm.verts.new((-hw, -hd, 0))
    v1 = bm.verts.new((hw, -hd, 0))
    v2 = bm.verts.new((hw, hd, 0))
    v3 = bm.verts.new((-hw, hd, 0))
    v4 = bm.verts.new((-hw, 0, height))
    v5 = bm.verts.new((hw, 0, height))
    bm.faces.new((v0, v1, v2, v3))
    bm.faces.new((v0, v1, v5, v4))
    bm.faces.new((v2, v3, v4, v5))
    bm.faces.new((v3, v0, v4))
    bm.faces.new((v1, v2, v5))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    if mat:
        assign_mat(obj, mat)
    smart_uv_and_smooth(obj, bevel_width=bevel, bevel_segs=2, shade_smooth=False)
    return obj


def export_glb(filename: str):
    path = os.path.join(OUT_DIR, filename)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        export_yup=True,
        export_apply=False,
        export_materials="EXPORT",
    )
    print(f"Exported GLB: {path} ({os.path.getsize(path)} bytes)")


# ---------------------------------------------------------------------------
# 1. SCULPTED SQUAD KID v2 (Organic Subsurf Raincoat, Draped Pointed Hood, Human Limbs)
# ---------------------------------------------------------------------------
def build_squad_kid():
    clear_scene()
    m_cloak = get_or_create_mat("mat_cloak", (0.85, 0.62, 0.05, 1.0), roughness=0.68)
    m_skin = get_or_create_mat("mat_skin", (0.28, 0.22, 0.19, 1.0), roughness=0.80)
    m_void = get_or_create_mat("mat_void_face", (0.008, 0.008, 0.012, 1.0), roughness=0.98)
    m_eye = get_or_create_mat("mat_eye_glow", (1.0, 1.0, 1.0, 1.0), roughness=0.1, emission=(1, 0.99, 0.95, 1), emission_strength=5.0)
    m_iron = get_or_create_mat("mat_rusted_iron", (0.14, 0.13, 0.13, 1.0), roughness=0.45, metallic=0.82)
    m_glow = get_or_create_mat("mat_lantern_glow", (1.0, 0.65, 0.18, 1.0), roughness=0.15, emission=(1, 0.65, 0.18, 1), emission_strength=7.5)

    root = bpy.data.objects.new("SquadKid", None)
    bpy.context.collection.objects.link(root)

    body_pivot = bpy.data.objects.new("BodyPivot", None)
    body_pivot.location = (0, 0, 0.25)
    body_pivot.parent = root
    bpy.context.collection.objects.link(body_pivot)

    # Sculpted organic A-line draped raincoat torso with realistic vertical cloth pleats
    coat_mesh = bpy.data.meshes.new("CloakTorso_mesh")
    coat = bpy.data.objects.new("CloakTorso", coat_mesh)
    bpy.context.collection.objects.link(coat)
    bm = bmesh.new()
    rings = 10
    segs = 22
    ring_verts = []
    for r in range(rings):
        t = r / float(rings - 1)  # 0 = hem, 1 = shoulders/collar
        z = -0.02 + t * 0.40
        # Sculpted hourglass-to-bell raincoat curve
        if t < 0.72:
            rad_x = 0.175 - 0.072 * (t / 0.72) ** 0.85
            rad_y = 0.155 - 0.062 * (t / 0.72) ** 0.85
        else:
            u = (t - 0.72) / 0.28
            rad_x = 0.103 + 0.015 * math.sin(u * math.pi) - 0.022 * u
            rad_y = 0.093 - 0.015 * u
        verts = []
        for s in range(segs):
            a = s * (math.tau / segs)
            # Soft natural vertical fabric folds flaring toward bottom hem
            fold_amp = (1.0 - t) * 0.018
            fold = fold_amp * (math.sin(a * 5.0 + 0.4) * 0.6 + math.cos(a * 3.0 - 0.5) * 0.4)
            # Slight front coat split indent (-Y)
            front_split = -0.008 * max(0.0, -math.sin(a)) * (1.0 - t)
            vx = math.cos(a) * (rad_x + fold)
            vy = math.sin(a) * (rad_y + fold) + front_split + 0.015 * (1.0 - t)  # Slight back cape sweep
            vz = z + (1.0 - t) * 0.014 * math.sin(a * 4.0)
            verts.append(bm.verts.new((vx, vy, vz)))
        ring_verts.append(verts)
    for r in range(rings - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((ring_verts[r][s], ring_verts[r][ns], ring_verts[r + 1][ns], ring_verts[r + 1][s]))
    # Cap top collar & bottom coat underside
    bm.faces.new(ring_verts[-1])
    bm.faces.new(list(reversed(ring_verts[0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(coat_mesh)
    bm.free()
    assign_mat(coat, m_cloak)
    apply_subsurf(coat, levels=1)
    smart_uv_and_smooth(coat, shade_smooth=True, uv_scale=1.6)
    coat.parent = body_pivot

    # Front raincoat toggle fasteners
    for idx, bz in enumerate([0.11, 0.19, 0.27]):
        btn = make_box(f"CoatToggle_{idx}", (0.042, 0.018, 0.013),
                       location=(0, -0.140 + idx * 0.015, bz), mat=m_iron, bevel=0.004)
        btn.parent = body_pivot

    # Sculpted oversized Little-Nightmares pointed raincoat hood + deep cowl rim
    head_pivot = bpy.data.objects.new("HeadPivot", None)
    head_pivot.location = (0, -0.01, 0.37)
    head_pivot.parent = body_pivot
    bpy.context.collection.objects.link(head_pivot)

    hood_mesh = bpy.data.meshes.new("Hood_mesh")
    hood = bpy.data.objects.new("Hood", hood_mesh)
    bpy.context.collection.objects.link(hood)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=0.155)
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        # Sculpt dramatic swept pointed hood peak leaning softly back
        if z > 0.03:
            t = (z - 0.03) / 0.125
            z += 0.125 * (t ** 1.35)
            y += 0.068 * (t ** 1.25)
            x *= (1.0 - 0.36 * t)
            # Soft cloth crease down the back
            y += 0.012 * math.sin(x * 26.0) * t
        # Carve wide dramatic triangular/arched hood opening on front (-Y)
        if y < -0.055 and z < 0.11 and z > -0.11:
            # Push outer cowl lip forward around opening, keep center hollow
            opening_r = math.sqrt((x * 1.1) ** 2 + ((z - 0.01) * 1.0) ** 2)
            if opening_r < 0.11:
                y = -0.035  # Recess inside face cavity!
            else:
                y -= 0.042  # Thick overhanging hood brim!
        # Soft shoulder-draped hood base collar
        if z < -0.075:
            x *= 1.18
            y *= 1.16
            z -= 0.025
        v.co = Vector((x, y, z))
    bm.to_mesh(hood_mesh)
    bm.free()
    hood.location = (0, 0.015, 0.13)
    assign_mat(hood, m_cloak)
    apply_subsurf(hood, levels=1)
    smart_uv_and_smooth(hood, shade_smooth=True, uv_scale=1.6)
    hood.parent = head_pivot

    # Pitch-black Limbo void head nestled cleanly inside the sculpted hood shadow
    face_void = make_sphere("FaceVoid", 0.112, segs=16, rings=12, scale=(0.92, 0.94, 1.0),
                            location=(0, -0.025, 0.12), mat=m_void)
    face_void.parent = head_pivot

    # Crisp glowing white pinprick eyes peeking out from the deep cowl shadow
    eye_l = make_sphere("EyeL", 0.013, segs=10, rings=8, scale=(1.0, 0.7, 1.1),
                        location=(-0.036, -0.132, 0.125), mat=m_eye)
    eye_r = make_sphere("EyeR", 0.013, segs=10, rings=8, scale=(1.0, 0.7, 1.1),
                        location=(0.036, -0.132, 0.125), mat=m_eye)
    eye_l.parent = head_pivot
    eye_r.parent = head_pivot

    # Human-proportioned slender legs with calf taper & sculpted miniature feet
    for side, sx in [("LeftLeg", -0.056), ("RightLeg", 0.056)]:
        leg_piv = bpy.data.objects.new(side, None)
        leg_piv.location = (sx, 0, 0.25)
        leg_piv.parent = root
        bpy.context.collection.objects.link(leg_piv)
        thigh = make_cylinder(side + "_Thigh", 0.026, 0.032, 0.13, segs=10, location=(0, 0, -0.06), mat=m_skin, bevel=0.004)
        thigh.parent = leg_piv
        calf = make_cylinder(side + "_Calf", 0.019, 0.025, 0.13, segs=10, location=(0, 0.005, -0.175), mat=m_skin, bevel=0.004)
        calf.parent = leg_piv
        foot = make_sphere(side + "_Foot", 0.036, segs=10, rings=8, scale=(0.68, 1.35, 0.48),
                           location=(0, -0.024, -0.235), mat=m_skin)
        foot.parent = leg_piv

    # Flared raincoat sleeves + miniature hands + detailed caged brass lantern on RightArm
    for side, sx in [("LeftArm", -0.118), ("RightArm", 0.118)]:
        arm_piv = bpy.data.objects.new(side, None)
        arm_piv.location = (sx, -0.01, 0.32)
        arm_piv.parent = body_pivot
        bpy.context.collection.objects.link(arm_piv)
        # Flared raincoat sleeve wider at cuff!
        sleeve = make_cylinder(side + "_Sleeve", 0.044, 0.030, 0.22, segs=12,
                               location=(0.015 * (1 if sx > 0 else -1), 0, -0.105),
                               rotation=(0, -0.12 * (1 if sx > 0 else -1), 0), mat=m_cloak, bevel=0.006, uv_scale=1.6)
        sleeve.parent = arm_piv
        hand = make_sphere(side + "_Hand", 0.023, segs=10, rings=8, scale=(0.9, 1.0, 1.15),
                           location=(0.025 * (1 if sx > 0 else -1), -0.01, -0.225), mat=m_skin)
        hand.parent = arm_piv

        if side == "RightArm":
            lantern_piv = bpy.data.objects.new("LanternPivot", None)
            lantern_piv.location = (0.025, -0.02, -0.235)
            lantern_piv.parent = arm_piv
            bpy.context.collection.objects.link(lantern_piv)
            _build_lantern_parts(lantern_piv, scale=0.44, m_iron=m_iron, m_glow=m_glow)

    export_glb("squad_kid.glb")


def _build_lantern_parts(parent, scale=1.0, m_iron=None, m_glow=None):
    """Reusable Victorian wrought-iron caged storm lantern (handheld OR ground prop!)."""
    s = scale
    cap = make_cylinder("LanternCap", 0.115 * s, 0.045 * s, 0.075 * s, segs=10, location=(0, 0, -0.095 * s), mat=m_iron, bevel=0.006 * s)
    cap.parent = parent
    ring = make_cylinder("LanternHandle", 0.04 * s, 0.04 * s, 0.015 * s, segs=8, location=(0, 0, -0.035 * s), mat=m_iron, bevel=0.002 * s)
    ring.parent = parent
    base = make_cylinder("LanternBase", 0.125 * s, 0.105 * s, 0.075 * s, segs=10, location=(0, 0, -0.345 * s), mat=m_iron, bevel=0.008 * s)
    base.parent = parent
    core = make_cylinder("LanternCore", 0.068 * s, 0.078 * s, 0.185 * s, segs=12, location=(0, 0, -0.22 * s), mat=m_glow, bevel=0.008 * s)
    core.parent = parent
    for k in range(4):
        ang = k * (math.tau / 4.0) + 0.4
        strut = make_cylinder(f"LanternBar_{k}", 0.011 * s, 0.011 * s, 0.22 * s, segs=6,
                              location=(math.cos(ang) * 0.098 * s, math.sin(ang) * 0.098 * s, -0.22 * s),
                              mat=m_iron, bevel=0.0)
        strut.parent = parent


# ---------------------------------------------------------------------------
# 2. STANDALONE WROUGHT-IRON STORM LANTERN PROP (Replaces ping-pong ball lamps!)
# ---------------------------------------------------------------------------
def build_wrought_iron_lantern():
    clear_scene()
    m_iron = get_or_create_mat("mat_rusted_iron", (0.14, 0.13, 0.13, 1.0), roughness=0.45, metallic=0.82)
    m_glow = get_or_create_mat("mat_lantern_glow", (1.0, 0.72, 0.25, 1.0), roughness=0.15,
                               emission=(1.0, 0.68, 0.22, 1.0), emission_strength=9.0)
    root = bpy.data.objects.new("StormLanternRoot", None)
    root.location = (0, 0, 0.42)  # Base rests cleanly on floor Z=0!
    bpy.context.collection.objects.link(root)
    _build_lantern_parts(root, scale=1.10, m_iron=m_iron, m_glow=m_glow)
    export_glb("wrought_iron_lantern.glb")


# ---------------------------------------------------------------------------
# 3. ROOFTOP BAY v2 (Uneven Beveled Flagstones + Riveted Iron Gutter — NO floating patches!)
# ---------------------------------------------------------------------------
def build_rooftop_bay():
    clear_scene()
    m_slate = get_or_create_mat("mat_wet_slate", (0.15, 0.19, 0.24, 1.0), roughness=0.40)
    m_brick = get_or_create_mat("mat_cellar_brick", (0.26, 0.16, 0.13, 1.0), roughness=0.80)
    m_iron = get_or_create_mat("mat_rusted_iron", (0.15, 0.15, 0.16, 1.0), roughness=0.46, metallic=0.8)

    # Solid roof deck base slightly recessed under real uneven stone flagstones
    make_box("RoofDeckCore", (6.0, 4.2, 0.55), location=(0, 0, -0.30), mat=m_slate, bevel=0.025, uv_scale=0.45)

    # Embedded uneven Victorian slate flagstones across the playable lane (flush top near Z=0.0!)
    rng = random.Random(109)
    for row in range(4):
        for col in range(7):
            fx = -2.58 + col * 0.86 + (row % 2) * 0.16
            if abs(fx) > 2.75:
                continue
            fy = -1.38 + row * 0.92
            h_var = rng.uniform(-0.012, 0.012)
            make_box(f"Flagstone_{row}_{col}", (0.80, 0.84, 0.09),
                     location=(fx, fy, -0.042 + h_var),
                     rotation=(rng.uniform(-0.015, 0.015), rng.uniform(-0.015, 0.015), rng.uniform(-0.02, 0.02)),
                     mat=m_slate, bevel=0.018, jitter=0.005, seed=100 + row * 10 + col, uv_scale=0.6)

    # Heavy weathered foreground stone curb coping + rusted iron gutter & brackets
    for i in range(6):
        cx = -2.5 + i * 1.0
        make_box(f"CopingStone_{i}", (0.95, 0.36, 0.14),
                 location=(cx, -1.96, -0.01 + rng.uniform(-0.01, 0.012)),
                 rotation=(rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02), 0),
                 mat=m_slate, bevel=0.025, jitter=0.007, seed=200 + i)

    # Dark lower building wall drop beneath the roof edge so no open void underneath!
    make_box("FrontFacadeDrop", (6.02, 0.45, 3.8), location=(0, -1.92, -2.0), mat=m_brick, bevel=0.02, uv_scale=0.4)
    make_box("BackFacadeDrop", (6.02, 0.45, 3.8), location=(0, 1.95, -2.0), mat=m_brick, bevel=0.02, uv_scale=0.4)

    # Iconic foreground sagging rusted iron rain gutter + rivets + bent downspout
    make_cylinder("FrontGutter", 0.09, 0.09, 6.06, segs=12,
                  location=(0, -2.24, -0.09), rotation=(0, math.radians(90.3), 0), mat=m_iron, bevel=0.005)
    for bx in [-2.3, -0.8, 0.8, 2.3]:
        make_box(f"GutterBracket_{bx}", (0.06, 0.28, 0.06), location=(bx, -2.10, -0.12), mat=m_iron, bevel=0.008)
    make_cylinder("Downspout", 0.065, 0.065, 3.4, segs=10,
                  location=(-2.62, -2.28, -1.78), rotation=(0.03, 0.02, 0), mat=m_iron, bevel=0.004)

    export_glb("rooftop_bay.glb")


# ---------------------------------------------------------------------------
# 4. VICTORIAN ATTIC GABLE HOUSE (Left & Right Foreground Framing just like Concept Art!)
# ---------------------------------------------------------------------------
def build_victorian_attic_house():
    clear_scene()
    m_slate = get_or_create_mat("mat_wet_slate", (0.14, 0.18, 0.23, 1.0), roughness=0.42)
    m_brick = get_or_create_mat("mat_cellar_brick", (0.26, 0.16, 0.13, 1.0), roughness=0.82)
    m_wood = get_or_create_mat("mat_worn_wood", (0.18, 0.13, 0.10, 1.0), roughness=0.74)
    m_iron = get_or_create_mat("mat_rusted_iron", (0.14, 0.14, 0.15, 1.0), roughness=0.48, metallic=0.78)
    m_wall = get_or_create_mat("mat_dorm_wallpaper", (0.18, 0.21, 0.18, 1.0), roughness=0.84)

    # Main masonry house body (5.0m wide x 4.4m deep x 3.2m high up to eaves)
    make_box("HouseBody", (4.8, 4.2, 3.4), location=(0, 0, 1.15), mat=m_wall, bevel=0.03, jitter=0.01, seed=301, uv_scale=0.35)
    # Brick corner quoins / pilasters for real Victorian detail
    for sx in [-2.35, 2.35]:
        make_box(f"BrickQuoin_{sx}", (0.36, 4.32, 3.45), location=(sx, 0, 1.15), mat=m_brick, bevel=0.025, uv_scale=0.45)

    # Steep overhanging pitched slate roof (ridge along X, sloping down toward camera & back!)
    make_pitched_roof_prism("AtticRoof", 5.5, 5.1, 2.25, location=(0, 0, 2.75), mat=m_slate, bevel=0.035)
    # Overlapping stepped shingle ridge beam & timber eaves fascia
    make_box("RidgeCap", (5.58, 0.26, 0.22), location=(0, 0, 5.02), mat=m_slate, bevel=0.03)
    make_box("FrontFascia", (5.52, 0.16, 0.24), location=(0, -2.52, 2.72), mat=m_wood, bevel=0.02)

    # Recessed dark attic windows on the side/front facade
    for wx in [-1.15, 0.85]:
        make_box(f"WinFrame_{wx}", (0.88, 0.22, 1.32), location=(wx, -2.08, 1.25), mat=m_wood, bevel=0.02)
        make_box(f"WinRecess_{wx}", (0.68, 0.14, 1.10), location=(wx, -2.14, 1.25), mat=m_iron, bevel=0.01)
        make_box(f"WinBarV_{wx}", (0.06, 0.24, 1.12), location=(wx, -2.12, 1.25), mat=m_wood, bevel=0.008)
        make_box(f"WinBarH_{wx}", (0.70, 0.24, 0.06), location=(wx, -2.12, 1.32), mat=m_wood, bevel=0.008)

    # Tall brick chimney jutting from roof + twin clay pots + crooked wire antenna mast!
    make_box("HouseChimney", (1.05, 0.95, 2.2), location=(1.1, -0.35, 4.65), rotation=(0.01, -0.025, 0),
             mat=m_brick, bevel=0.03, jitter=0.01, seed=302)
    make_box("HouseChimneyCap", (1.22, 1.12, 0.16), location=(1.1, -0.35, 5.78), mat=m_brick, bevel=0.025)
    for px in [0.85, 1.35]:
        make_cylinder(f"FluePot_{px}", 0.14, 0.11, 0.58, segs=10, location=(px, -0.35, 6.12), mat=m_brick, bevel=0.012)
    # Crooked iron weathervane / TV aerial
    make_cylinder("AerialPole", 0.025, 0.018, 1.85, segs=8, location=(1.15, -0.35, 6.65), rotation=(0.04, -0.06, 0), mat=m_iron, bevel=0.0)
    make_box("AerialBar1", (0.95, 0.03, 0.03), location=(1.15, -0.35, 7.15), rotation=(0, 0.08, 0.2), mat=m_iron, bevel=0.004)
    make_box("AerialBar2", (0.62, 0.03, 0.03), location=(1.15, -0.35, 6.82), rotation=(0, -0.05, -0.3), mat=m_iron, bevel=0.004)

    # Iconic curved rusted exhaust pipe sticking out the front-right wall (like concept art!)
    make_cylinder("PipeHoriz", 0.14, 0.14, 1.05, segs=12, location=(2.65, -1.65, 0.85),
                  rotation=(0, math.radians(90.0), 0), mat=m_iron, bevel=0.01)
    make_cylinder("PipeVert", 0.14, 0.14, 1.10, segs=12, location=(3.08, -1.65, 0.35), mat=m_iron, bevel=0.01)
    make_sphere("PipeElbow", 0.165, segs=12, rings=8, location=(3.08, -1.65, 0.85), mat=m_iron)

    export_glb("victorian_attic_house.glb")


# ---------------------------------------------------------------------------
# 5. DISTANT PARALLAX CITY ROOFTOP ROW (Fills the Misty Abyss with Layered Depth!)
# ---------------------------------------------------------------------------
def build_distant_city_row():
    clear_scene()
    m_city = get_or_create_mat("mat_wet_slate", (0.14, 0.18, 0.22, 1.0), roughness=0.62)
    m_iron = get_or_create_mat("mat_rusted_iron", (0.10, 0.12, 0.14, 1.0), roughness=0.65, metallic=0.5)

    rng = random.Random(444)
    cursor_x = -15.0
    idx = 0
    while cursor_x < 16.0:
        w = rng.uniform(2.8, 4.8)
        d = rng.uniform(2.6, 4.0)
        h = rng.uniform(3.4, 6.2)
        roof_h = rng.uniform(1.5, 3.1)
        cx = cursor_x + w * 0.5
        cy = rng.uniform(-0.8, 0.8)
        rot_y = rng.uniform(-0.04, 0.04)  # Little Nightmares crooked tilt!

        make_box(f"Bldg_{idx}", (w, d, h), location=(cx, cy, h * 0.5 - 3.0),
                 rotation=(0, rot_y, 0), mat=m_city, bevel=0.04, uv_scale=0.25)
        make_pitched_roof_prism(f"Roof_{idx}", w + 0.35, d + 0.35, roof_h,
                                location=(cx, cy, h - 3.0), rotation=(0, rot_y, 0), mat=m_city, bevel=0.03)
        # Chimney + occasional gothic spire or aerial
        if rng.random() > 0.25:
            ch_h = rng.uniform(1.0, 2.1)
            make_box(f"DistChim_{idx}", (0.55, 0.55, ch_h),
                     location=(cx + rng.uniform(-w * 0.28, w * 0.28), cy, h - 3.0 + roof_h * 0.7 + ch_h * 0.4),
                     rotation=(0, rot_y * 1.4, 0), mat=m_city, bevel=0.02)
        if rng.random() > 0.55:
            make_cylinder(f"DistMast_{idx}", 0.035, 0.02, 2.4, segs=6,
                          location=(cx, cy, h - 3.0 + roof_h + 1.1), mat=m_iron, bevel=0.0)
        cursor_x += w * 0.86
        idx += 1

    # Sagging catenary power cables spanning across the rooftops!
    for wire_i in range(2):
        z_base = 1.4 + wire_i * 1.3
        for seg in range(12):
            t0 = seg / 12.0
            t1 = (seg + 1) / 12.0
            x0 = -10.0 + t0 * 20.0
            x1 = -10.0 + t1 * 20.0
            sag0 = -1.1 * math.sin(t0 * math.pi)
            sag1 = -1.1 * math.sin(t1 * math.pi)
            xm = 0.5 * (x0 + x1)
            zm = z_base + 0.5 * (sag0 + sag1)
            dx, dz = x1 - x0, sag1 - sag0
            seg_len = math.sqrt(dx * dx + dz * dz) + 0.04
            ang = math.atan2(dz, dx)
            make_box(f"Wire_{wire_i}_{seg}", (seg_len, 0.04, 0.04),
                     location=(xm, 0.4, zm), rotation=(0, -ang, 0), mat=m_iron, bevel=0.0)

    export_glb("distant_city_row.glb")


# ---------------------------------------------------------------------------
# 6. RE-SCULPTED SIGNAL LIGHTHOUSE TOWER (Detailed Cupola, Railings, Cables, Perfectly Framed!)
# ---------------------------------------------------------------------------
def build_signal_tower():
    clear_scene()
    m_tower = get_or_create_mat("mat_wet_slate", (0.11, 0.14, 0.18, 1.0), roughness=0.58)
    m_iron = get_or_create_mat("mat_rusted_iron", (0.10, 0.12, 0.15, 1.0), roughness=0.50, metallic=0.72)
    m_beacon = get_or_create_mat("mat_beacon_glow", (0.85, 0.98, 1.0, 1.0), roughness=0.1,
                                 emission=(0.75, 0.97, 1.0, 1.0), emission_strength=16.0)

    # Tapered 18m lighthouse body (sized cleanly so the ENTIRE cupola + spire fits in frame!)
    make_cylinder("TowerLower", 2.35, 1.55, 9.5, segs=12, location=(0, 0, 4.75), mat=m_tower, bevel=0.05)
    make_cylinder("TowerUpper", 1.60, 1.15, 5.2, segs=12, location=(0, 0, 11.8), mat=m_tower, bevel=0.04)
    # Industrial structural buttresses & side scaffolding crane (just like concept art!)
    make_box("LowerGantry", (5.2, 2.8, 0.38), location=(0.2, 0, 8.2), mat=m_iron, bevel=0.03)
    make_box("UpperGallery", (3.6, 3.6, 0.34), location=(0, 0, 14.3), mat=m_iron, bevel=0.03)
    # Gallery railing posts around lighthouse deck
    for k in range(10):
        a = k * (math.tau / 10.0)
        make_cylinder(f"RailPost_{k}", 0.04, 0.04, 0.72, segs=6,
                      location=(math.cos(a) * 1.65, math.sin(a) * 1.65, 14.8), mat=m_iron, bevel=0.0)
    make_cylinder("RailRing", 1.68, 1.68, 0.07, segs=16, location=(0, 0, 15.12), mat=m_iron, bevel=0.01)

    # Blazing glowing Lighthouse Lantern Room + vertical dark iron window mullions!
    make_cylinder("BeaconCore", 0.96, 0.96, 1.65, segs=14, location=(0, 0, 15.35), mat=m_beacon, bevel=0.02)
    for k in range(6):
        a = k * (math.tau / 6.0)
        make_box(f"CupolaMullion_{k}", (0.09, 0.09, 1.72),
                 location=(math.cos(a) * 1.02, math.sin(a) * 1.02, 15.35), mat=m_iron, bevel=0.01)

    # Classic Victorian domed lighthouse roof + tall lightning spire
    make_cylinder("CupolaRoof", 1.38, 0.22, 1.55, segs=12, location=(0, 0, 16.9), mat=m_iron, bevel=0.03)
    make_cylinder("Spire", 0.09, 0.02, 2.2, segs=8, location=(0, 0, 18.7), mat=m_iron, bevel=0.0)

    # Side industrial signal arms & diagonal guy cables
    make_box("SignalArmR", (3.2, 0.22, 0.22), location=(2.1, 0, 11.4), rotation=(0, -0.18, 0), mat=m_iron, bevel=0.02)
    make_box("SignalArmL", (2.4, 0.20, 0.20), location=(-1.65, 0, 12.6), rotation=(0, 0.14, 0), mat=m_iron, bevel=0.02)
    make_box("CableL", (0.06, 0.06, 8.8), location=(-2.9, 0, 7.6), rotation=(0, -0.34, 0), mat=m_iron, bevel=0.0)
    make_box("CableR", (0.06, 0.06, 8.8), location=(3.1, 0, 7.6), rotation=(0, 0.36, 0), mat=m_iron, bevel=0.0)

    export_glb("signal_tower.glb")


# ---------------------------------------------------------------------------
# 7. CHIMNEY & OPEN 4-PANE SKYLIGHT VENT (Matches Zone 1A Right Landmark)
# ---------------------------------------------------------------------------
def build_chimney_vent():
    clear_scene()
    m_brick = get_or_create_mat("mat_cellar_brick", (0.28, 0.17, 0.13, 1.0), roughness=0.82)
    m_iron = get_or_create_mat("mat_rusted_iron", (0.14, 0.14, 0.15, 1.0), roughness=0.45, metallic=0.80)
    m_glass = get_or_create_mat("mat_backlit_cloth", (0.50, 0.64, 0.74, 1.0), roughness=0.30)

    make_box("ChimneyBody", (1.52, 1.32, 1.75), location=(0, 0, 0.875), rotation=(0.012, -0.02, 0),
             mat=m_brick, bevel=0.035, jitter=0.012, seed=40, uv_scale=0.65)
    make_box("ChimneyCrown1", (1.68, 1.46, 0.16), location=(0, 0, 1.78), rotation=(0.01, -0.02, 0),
             mat=m_brick, bevel=0.025, jitter=0.008, seed=41, uv_scale=0.65)
    make_box("ChimneyCrown2", (1.80, 1.56, 0.15), location=(0, 0, 1.93), rotation=(0.01, -0.015, 0),
             mat=m_brick, bevel=0.025, jitter=0.008, seed=42, uv_scale=0.65)

    # Dark hollow skylight vent throat + propped open 4-pane iron glass hatch!
    make_box("VentOpening", (1.08, 0.88, 0.12), location=(-0.05, 0, 2.02), mat=m_iron, bevel=0.01)
    # 4-pane iron skylight frame propped open at 42 degrees
    hatch_piv = bpy.data.objects.new("SkylightHatch", None)
    hatch_piv.location = (0.38, 0, 2.04)
    hatch_piv.rotation_euler = Euler((0, math.radians(-42.0), 0), "XYZ")
    bpy.context.collection.objects.link(hatch_piv)

    for fy in [-0.44, 0.44]:
        b = make_box(f"HatchSide_{fy}", (1.18, 0.08, 0.07), location=(-0.58, fy, 0), mat=m_iron, bevel=0.01)
        b.parent = hatch_piv
    for fx in [-1.14, -0.58, -0.02]:
        b = make_box(f"HatchBar_{fx}", (0.07, 0.94, 0.07), location=(fx, 0, 0), mat=m_iron, bevel=0.01)
        b.parent = hatch_piv
    mid_bar = make_box("HatchMidBar", (1.16, 0.05, 0.06), location=(-0.58, 0, 0), mat=m_iron, bevel=0.008)
    mid_bar.parent = hatch_piv
    pane = make_box("HatchGlass", (1.06, 0.82, 0.02), location=(-0.58, 0, 0), mat=m_glass, bevel=0.0)
    pane.parent = hatch_piv

    for px in [-0.36, 0.46]:
        make_cylinder(f"ChimneyPot_{px}", 0.15, 0.12, 0.56, segs=12,
                      location=(px, 0.48, 2.24), rotation=(0.04, -0.03, 0), mat=m_brick, bevel=0.015)

    export_glb("chimney_vent.glb")


# ---------------------------------------------------------------------------
# 8. GIANT BED, CRATE, GIANT GEAR & DORM WALL (Keep & Polish!)
# ---------------------------------------------------------------------------
def build_giant_bed():
    clear_scene()
    m_wood = get_or_create_mat("mat_worn_wood", (0.24, 0.16, 0.11, 1.0), roughness=0.74)
    m_cloth = get_or_create_mat("mat_backlit_cloth", (0.45, 0.47, 0.42, 1.0), roughness=0.88)

    posts = [(-1.95, -0.95), (1.95, -0.95), (-1.95, 0.95), (1.95, 0.95)]
    rng = random.Random(55)
    for idx, (px, py) in enumerate(posts):
        make_box(f"BedPost_{idx}", (0.22, 0.22, 3.25),
                 location=(px, py, 1.625),
                 rotation=(rng.uniform(-0.025, 0.025), rng.uniform(-0.025, 0.025), 0),
                 mat=m_wood, bevel=0.025, jitter=0.008, seed=60 + idx)
        make_sphere(f"BedFinial_{idx}", 0.145, segs=12, rings=8, scale=(1, 1, 1.25),
                    location=(px, py, 3.34), mat=m_wood)

    make_box("CanopyFront", (4.1, 0.14, 0.16), location=(0, -0.95, 3.05), rotation=(0, 0.012, 0), mat=m_wood, bevel=0.02)
    make_box("CanopyBack", (4.1, 0.14, 0.16), location=(0, 0.95, 3.05), rotation=(0, -0.01, 0), mat=m_wood, bevel=0.02)
    make_box("CanopyLeft", (0.14, 2.0, 0.16), location=(-1.95, 0, 3.05), mat=m_wood, bevel=0.02)
    make_box("CanopyRight", (0.14, 2.0, 0.16), location=(1.95, 0, 3.05), mat=m_wood, bevel=0.02)
    make_box("BedFrameDeck", (4.05, 1.98, 0.24), location=(0, 0, 1.24), mat=m_wood, bevel=0.025, jitter=0.006, seed=65)
    make_box("Headboard", (0.18, 1.94, 1.35), location=(-1.95, 0, 1.85), rotation=(0, 0.02, 0), mat=m_wood, bevel=0.03)
    make_box("Footboard", (0.18, 1.94, 0.85), location=(1.95, 0, 1.55), rotation=(0, -0.025, 0), mat=m_wood, bevel=0.03)

    make_box("Mattress", (3.72, 1.82, 0.34), location=(0, 0, 1.50), mat=m_cloth, bevel=0.08, jitter=0.025, seed=66)
    make_sphere("Pillow", 0.42, segs=14, rings=10, scale=(1.1, 1.7, 0.52), location=(-1.35, 0.05, 1.78), mat=m_cloth)

    # Back tattered sheet panel
    curtain_mesh = bpy.data.meshes.new("BacklitCurtain_mesh")
    curtain = bpy.data.objects.new("BacklitCurtain", curtain_mesh)
    bpy.context.collection.objects.link(curtain)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=16, y_segments=10, size=1.0)
    for v in bm.verts:
        xn, yn = v.co.x, v.co.y
        wave = 0.09 * math.sin(xn * 7.0) * (1.0 - yn * 0.4)
        rag = 0.16 * math.sin(xn * 13.0) * math.cos(xn * 5.0) if yn < -0.7 else 0.0
        v.co = Vector((xn * 1.88, 0.96 + wave, 1.95 + yn * 1.15 + rag))
    bm.to_mesh(curtain_mesh)
    bm.free()
    assign_mat(curtain, m_cloth)
    smart_uv_and_smooth(curtain, shade_smooth=True)

    # High arched tattered skirt so hiding kids stay 100% readable
    skirt_mesh = bpy.data.meshes.new("SheetSkirt_mesh")
    skirt = bpy.data.objects.new("SheetSkirt", skirt_mesh)
    bpy.context.collection.objects.link(skirt)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=14, y_segments=6, size=1.0)
    for v in bm.verts:
        xn, yn = v.co.x, v.co.y
        arch_lift = 0.58 * math.exp(-((xn * 1.45) ** 2)) if yn < 0.35 else 0.0
        wave = 0.05 * math.cos(xn * 9.0)
        v.co = Vector((xn * 1.82, -0.96 + wave, 1.06 + yn * 0.32 + arch_lift))
    bm.to_mesh(skirt_mesh)
    bm.free()
    assign_mat(skirt, m_cloth)
    smart_uv_and_smooth(skirt, shade_smooth=True)

    export_glb("giant_bed.glb")


def build_wooden_crate():
    clear_scene()
    m_wood = get_or_create_mat("mat_worn_wood", (0.28, 0.18, 0.12, 1.0), roughness=0.72)
    m_iron = get_or_create_mat("mat_rusted_iron", (0.16, 0.15, 0.15, 1.0), roughness=0.45, metallic=0.82)
    s = 0.90
    make_box("CrateCore", (s - 0.08, s - 0.08, s - 0.08), location=(0, 0, s * 0.5), mat=m_wood, bevel=0.015)
    for side_y in [-s * 0.47, s * 0.47]:
        make_box(f"RailTop_{side_y}", (s, 0.07, 0.10), location=(0, side_y, s - 0.05), mat=m_wood, bevel=0.012)
        make_box(f"RailBot_{side_y}", (s, 0.07, 0.10), location=(0, side_y, 0.05), mat=m_wood, bevel=0.012)
        make_box(f"Diag_{side_y}", (s * 1.05, 0.06, 0.09), location=(0, side_y, s * 0.5),
                 rotation=(0, math.radians(45.0), 0), mat=m_wood, bevel=0.01)
    for sx in [-s * 0.46, s * 0.46]:
        for sy in [-s * 0.46, s * 0.46]:
            make_box(f"Post_{sx}_{sy}", (0.10, 0.10, s), location=(sx, sy, s * 0.5), mat=m_wood, bevel=0.012)
            for sz in [0.07, s - 0.07]:
                make_box(f"IronCorner_{sx}_{sy}_{sz}", (0.13, 0.13, 0.12), location=(sx, sy, sz), mat=m_iron, bevel=0.008)
    export_glb("wooden_crate.glb")


def build_giant_gear():
    clear_scene()
    m_iron = get_or_create_mat("mat_rusted_iron", (0.10, 0.11, 0.12, 1.0), roughness=0.48, metallic=0.82)
    outer_r, inner_r, depth, segs = 4.2, 3.25, 0.72, 28
    mesh = bpy.data.meshes.new("GearRim_mesh")
    rim = bpy.data.objects.new("GearRim", mesh)
    bpy.context.collection.objects.link(rim)
    bm = bmesh.new()
    rf, rb = [], []
    for i in range(segs):
        a = i * (math.tau / segs)
        ca, sa = math.cos(a), math.sin(a)
        rf.append((bm.verts.new((ca * outer_r, -depth * 0.5, sa * outer_r)),
                   bm.verts.new((ca * inner_r, -depth * 0.5, sa * inner_r))))
        rb.append((bm.verts.new((ca * outer_r, depth * 0.5, sa * outer_r)),
                   bm.verts.new((ca * inner_r, depth * 0.5, sa * inner_r))))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((rf[i][0], rf[j][0], rf[j][1], rf[i][1]))
        bm.faces.new((rb[j][0], rb[i][0], rb[i][1], rb[j][1]))
        bm.faces.new((rf[i][0], rb[i][0], rb[j][0], rf[j][0]))
        bm.faces.new((rf[j][1], rb[j][1], rb[i][1], rf[i][1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    assign_mat(rim, m_iron)
    smart_uv_and_smooth(rim, bevel_width=0.04, bevel_segs=2)
    for i in range(14):
        a = i * (math.tau / 14.0)
        make_box(f"GearTooth_{i}", (0.92, depth * 0.94, 0.95),
                 location=(math.cos(a) * (outer_r + 0.42), 0, math.sin(a) * (outer_r + 0.42)),
                 rotation=(0, -a + math.pi * 0.5, 0), mat=m_iron, bevel=0.045)
    for i in range(6):
        make_box(f"GearSpoke_{i}", (0.48, depth * 0.65, inner_r * 2.04),
                 location=(0, 0, 0), rotation=(0, i * (math.tau / 6.0), 0), mat=m_iron, bevel=0.03)
    make_cylinder("GearHub", 1.05, 1.05, depth * 1.35, segs=16,
                  location=(0, 0, 0), rotation=(math.radians(90.0), 0, 0), mat=m_iron, bevel=0.04)
    export_glb("giant_gear.glb")


def build_dorm_arch_wall():
    clear_scene()
    m_wall = get_or_create_mat("mat_dorm_wallpaper", (0.18, 0.21, 0.17, 1.0), roughness=0.82)
    m_wood = get_or_create_mat("mat_worn_wood", (0.20, 0.13, 0.09, 1.0), roughness=0.72)
    make_box("WallLeft", (2.05, 0.42, 5.4), location=(-1.975, 0, 2.7), mat=m_wall, bevel=0.025)
    make_box("WallRight", (2.05, 0.42, 5.4), location=(1.975, 0, 2.7), mat=m_wall, bevel=0.025)
    make_box("WallBelowWin", (1.95, 0.42, 1.75), location=(0, 0, 0.875), mat=m_wall, bevel=0.025)
    make_box("WallAboveWin", (1.95, 0.42, 0.85), location=(0, 0, 4.975), mat=m_wall, bevel=0.025)
    make_box("Wainscoting", (6.02, 0.52, 0.95), location=(0, -0.04, 0.475), mat=m_wood, bevel=0.02)
    make_box("WindowSill", (2.18, 0.62, 0.14), location=(0, -0.06, 1.72), mat=m_wood, bevel=0.02)
    make_box("WindowTop", (2.18, 0.58, 0.16), location=(0, -0.04, 4.58), mat=m_wood, bevel=0.02)
    make_box("MullionV", (0.10, 0.16, 2.86), location=(0, 0, 3.15), rotation=(0, 0.02, 0), mat=m_wood, bevel=0.012)
    make_box("MullionH1", (1.92, 0.16, 0.10), location=(0, 0, 2.72), rotation=(0, -0.015, 0), mat=m_wood, bevel=0.012)
    make_box("MullionH2", (1.92, 0.16, 0.10), location=(0, 0, 3.68), rotation=(0, 0.015, 0), mat=m_wood, bevel=0.012)
    export_glb("dorm_arch_wall.glb")


if __name__ == "__main__":
    build_squad_kid()
    build_wrought_iron_lantern()
    build_rooftop_bay()
    build_victorian_attic_house()
    build_distant_city_row()
    build_signal_tower()
    build_chimney_vent()
    build_giant_bed()
    build_wooden_crate()
    build_giant_gear()
    build_dorm_arch_wall()
    print("All 11 Phase 1.5 Blender 4.2 GLB assets generated successfully!")
