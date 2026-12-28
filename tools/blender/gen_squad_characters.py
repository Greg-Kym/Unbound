"""
UNBOUND — Phase 2 Dedicated Character Sculptor (Blender 4.2)
Generates 4 genuinely distinct, richly proportioned, Catmull-Clark sculpted miniature
characters directly matching docs/concept_art/squad_lineup.jpg:
  - kid_ember.glb : Saffron yellow pointed raincoat + toggle buttons + brass storm lantern
  - kid_moss.glb  : Storm cyan wide buttoned rain poncho + frayed hem + glowing teal glass jar
  - kid_rust.glb  : Signal crimson wrapped scarf & split tattered cloak + patched pants + ember tin
  - kid_ash.glb   : Crooked bent pointed lavender hood + rope-belted tattered cape + violet candle

Articulated hierarchy preserved cleanly in glTF for smooth procedural animation:
  SquadKid -> BodyPivot -> (Torso/Cloak, HeadPivot -> Hood/FaceVoid/Eyes, LeftArm, RightArm -> HeldProp)
           -> LeftLeg -> (Thigh, KneePivot -> Calf/Foot)
           -> RightLeg -> (Thigh, KneePivot -> Calf/Foot)

Run:
  blender --background --python tools/blender/gen_squad_characters.py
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


def make_mat(name, color=(0.5, 0.5, 0.5, 1.0), rough=0.72, metal=0.0, em=(0, 0, 0, 1), em_str=0.0):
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


def assign_mat(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def subsurf_and_uv(obj, levels=2, uv_scale=1.5):
    if levels > 0:
        mod = obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = levels
        mod.render_levels = levels
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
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


def add_solidify(obj, thickness=0.014):
    mod = obj.modifiers.new("Solidify", "SOLIDIFY")
    mod.thickness = thickness
    mod.offset = -0.3
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


def make_loft(name, ring_specs, segs=22, cap_top=True, cap_bot=False, mat=None, solidify=0.0, subsurf_lvl=1):
    """
    ring_specs: list of dicts {z, rx, ry, ox, oy, fold_amp, fold_freq, fray_amp}
    Builds organic cloth cones/cloaks/hoods with real thickness & folds.
    """
    mesh = bpy.data.meshes.new(name + "_mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    rings = []
    for ri, spec in enumerate(ring_specs):
        z = spec["z"]
        rx = spec["rx"]
        ry = spec["ry"]
        ox = spec.get("ox", 0.0)
        oy = spec.get("oy", 0.0)
        famp = spec.get("fold_amp", 0.0)
        ffreq = spec.get("fold_freq", 5.0)
        fray = spec.get("fray_amp", 0.0)
        v_ring = []
        for s in range(segs):
            a = s * (math.tau / segs)
            fold = famp * (0.65 * math.sin(a * ffreq + ri * 0.15) + 0.35 * math.cos(a * (ffreq - 2.0) - 0.6))
            dz = fray * (math.sin(a * 9.0) * 0.6 + math.cos(a * 13.0) * 0.4)
            vx = ox + math.cos(a) * (rx + fold)
            vy = oy + math.sin(a) * (ry + fold)
            v_ring.append(bm.verts.new((vx, vy, z + dz)))
        rings.append(v_ring)
    for r in range(len(rings) - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((rings[r][s], rings[r][ns], rings[r + 1][ns], rings[r + 1][s]))
    if cap_top:
        bm.faces.new(rings[-1])
    if cap_bot:
        bm.faces.new(list(reversed(rings[0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    if mat:
        assign_mat(obj, mat)
    if solidify > 0.0:
        add_solidify(obj, thickness=solidify)
    subsurf_and_uv(obj, levels=subsurf_lvl, uv_scale=1.8)
    return obj


def make_capsule_limb(name, r_top, r_bot, length, mat, location=(0, 0, 0), rotation=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name + "_mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=r_bot, radius2=r_top, depth=length)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    assign_mat(obj, mat)
    subsurf_and_uv(obj, levels=1, uv_scale=2.0)
    return obj


def make_sphere_part(name, r, scale=(1, 1, 1), location=(0, 0, 0), mat=None, segs=16, rings=10):
    mesh = bpy.data.meshes.new(name + "_mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r)
    bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = Vector(location)
    if mat:
        assign_mat(obj, mat)
    subsurf_and_uv(obj, levels=0, uv_scale=1.8)
    return obj


def make_box_part(name, size, location=(0, 0, 0), rotation=(0, 0, 0), mat=None):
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
    subsurf_and_uv(obj, levels=1, uv_scale=2.0)
    return obj


def build_sculpted_hood(parent, style: str, m_cloak, m_void, m_eye):
    """
    Creates an authentic hollow overhanging cloth cowl (separate sculpted outer hood shell
    opening cleanly at -Y) around the pitch-black shadow head + glowing white Limbo eyes!
    """
    mesh = bpy.data.meshes.new("HoodShell_mesh")
    hood = bpy.data.objects.new("HoodShell", mesh)
    bpy.context.collection.objects.link(hood)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=26, v_segments=18, radius=0.156)

    # Remove front-facing opening polygons so the hood is a TRUE hollow fabric cowl!
    to_del = []
    for f in bm.faces:
        c = f.calc_center_median()
        if c.y < -0.095 and abs(c.x) < 0.105 and c.z < 0.095 and c.z > -0.105:
            to_del.append(f)
    bmesh.ops.delete(bm, geom=to_del, context="FACES")

    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        # Style-specific silhouette sculpting matching squad_lineup.jpg!
        if style == "ember":
            # Crisp Little Nightmares pointed yellow raincoat hood!
            if z > 0.02:
                t = (z - 0.02) / 0.14
                z += 0.145 * (t ** 1.35)
                y += 0.045 * (t ** 1.2)
                x *= (1.0 - 0.44 * t)
            if y < -0.05:
                y -= 0.042  # Deep overhanging visor brim
        elif style == "moss":
            # Rounded puffy rain-poncho hood with thick soft rim
            if z > 0.04:
                t = (z - 0.04) / 0.12
                z += 0.055 * (t ** 1.3)
                y += 0.032 * t
                x *= (1.0 - 0.15 * t)
            if y < -0.05:
                y -= 0.035
        elif style == "rust":
            # Snug draped crimson scarf-hood folded tightly around neck
            if z > 0.03:
                t = (z - 0.03) / 0.13
                z += 0.05 * (t ** 1.2)
                y += 0.04 * t
                x *= (1.0 - 0.18 * t)
            if z < -0.06:
                x *= 1.16
                y *= 1.15
        elif style == "ash":
            # Tall crooked witchy/orphan pointed hood curling sideways (+X) & back!
            if z > 0.02:
                t = (z - 0.02) / 0.14
                z += 0.195 * (t ** 1.3)
                x += 0.088 * (t ** 2.1)  # Iconic crooked bend to the side!
                y += 0.065 * (t ** 1.4)
                x *= (1.0 - 0.46 * t)
            if y < -0.05:
                y -= 0.048

        # Soft draped hood rim thickness flares gently around the neck base
        if z < -0.08:
            x *= 1.22
            y *= 1.18
            z -= 0.028
        # Gentle organic cloth wrinkles
        w = 0.008 * math.sin(x * 24.0 + z * 18.0)
        v.co = Vector((x + w, y + w * 0.6, z))

    bm.to_mesh(mesh)
    bm.free()
    hood.location = (0, 0.015, 0.13)
    assign_mat(hood, m_cloak)
    add_solidify(hood, thickness=0.018)
    subsurf_and_uv(hood, levels=1, uv_scale=1.8)
    hood.parent = parent

    # Pitch-black shadow face sphere recessed deeply inside the REAL hollow cowl!
    face_void = make_sphere_part("FaceVoid", 0.114, scale=(0.94, 0.96, 1.02),
                                 location=(0, -0.012, 0.118), mat=m_void)
    face_void.parent = parent

    # Iconic tiny glowing white Limbo pinprick eyes peering from the dark cowl!
    eye_l = make_sphere_part("EyeL", 0.0125, scale=(1.0, 0.7, 1.12),
                             location=(-0.036, -0.122, 0.122), mat=m_eye, segs=10, rings=8)
    eye_r = make_sphere_part("EyeR", 0.0125, scale=(1.0, 0.7, 1.12),
                             location=(0.036, -0.122, 0.122), mat=m_eye, segs=10, rings=8)
    eye_l.parent = parent
    eye_r.parent = parent


def build_human_legs(root, has_pants: bool, m_skin, m_pants):
    """Articulated slender miniature legs with real hip, knee, calf & sculpted bare feet."""
    for side, sx in [("LeftLeg", -0.058), ("RightLeg", 0.058)]:
        leg_piv = bpy.data.objects.new(side, None)
        leg_piv.location = (sx, 0.0, 0.29)
        leg_piv.parent = root
        bpy.context.collection.objects.link(leg_piv)

        thigh_mat = m_pants if has_pants else m_skin
        r_top = 0.044 if has_pants else 0.030
        r_mid = 0.038 if has_pants else 0.023
        thigh = make_capsule_limb(side + "_Thigh", r_top, r_mid, 0.15, thigh_mat,
                                  location=(0, -0.004, -0.072), rotation=(0.06, 0, 0))
        thigh.parent = leg_piv

        knee_piv = bpy.data.objects.new(side + "_Knee", None)
        knee_piv.location = (0, -0.008, -0.145)
        knee_piv.parent = leg_piv
        bpy.context.collection.objects.link(knee_piv)

        calf = make_capsule_limb(side + "_Calf", 0.023, 0.017, 0.14, m_skin,
                                 location=(0, 0.005, -0.068), rotation=(-0.05, 0, 0))
        calf.parent = knee_piv

        foot = make_sphere_part(side + "_Foot", 0.035, scale=(0.66, 1.38, 0.44),
                                location=(0, -0.022, -0.136), mat=m_skin, segs=12, rings=8)
        foot.parent = knee_piv


def build_arms_and_prop(body_pivot, style: str, m_cloak, m_skin, m_iron, m_glow):
    """Natural sloped shoulders, flared sleeves, expressive hands + signature glowing prop!"""
    for side, sx in [("LeftArm", -0.125), ("RightArm", 0.125)]:
        arm_piv = bpy.data.objects.new(side, None)
        arm_piv.location = (sx, -0.008, 0.335)
        arm_piv.parent = body_pivot
        bpy.context.collection.objects.link(arm_piv)

        out_sign = 1.0 if sx > 0 else -1.0
        # Flared raincoat/cloak sleeve with elbow bend
        sleeve = make_capsule_limb(
            side + "_Sleeve", 0.034, 0.048, 0.215, m_cloak,
            location=(out_sign * 0.020, -0.012, -0.102),
            rotation=(0.14, -out_sign * 0.16, 0),
        )
        sleeve.parent = arm_piv

        hand = make_sphere_part(
            side + "_Hand", 0.024, scale=(0.86, 1.05, 1.18),
            location=(out_sign * 0.036, -0.030, -0.218), mat=m_skin, segs=10, rings=8
        )
        hand.parent = arm_piv

        if side == "RightArm":
            prop_piv = bpy.data.objects.new("LanternPivot", None)
            prop_piv.location = (0.038, -0.042, -0.232)
            prop_piv.parent = arm_piv
            bpy.context.collection.objects.link(prop_piv)
            _attach_signature_prop(prop_piv, style, m_iron, m_glow)


def _attach_signature_prop(parent, style: str, m_iron, m_glow):
    if style == "ember":
        # Classic hanging brass storm lantern
        cap = make_capsule_limb("LanternCap", 0.020, 0.052, 0.036, m_iron, location=(0, 0, -0.045))
        cap.parent = parent
        base = make_capsule_limb("LanternBase", 0.046, 0.052, 0.032, m_iron, location=(0, 0, -0.155))
        base.parent = parent
        core = make_capsule_limb("LanternCore", 0.033, 0.030, 0.082, m_glow, location=(0, 0, -0.10))
        core.parent = parent
        for k in range(4):
            a = k * (math.tau / 4.0)
            bar = make_capsule_limb(f"Bar_{k}", 0.0045, 0.0045, 0.105, m_iron,
                                    location=(math.cos(a) * 0.044, math.sin(a) * 0.044, -0.10))
            bar.parent = parent
    elif style == "moss":
        # Glowing teal bioluminescent glass jar!
        lid = make_capsule_limb("JarLid", 0.034, 0.036, 0.020, m_iron, location=(0, -0.02, -0.015))
        lid.parent = parent
        jar = make_capsule_limb("LanternCore", 0.042, 0.044, 0.095, m_glow, location=(0, -0.02, -0.072))
        jar.parent = parent
    elif style == "rust":
        # Glowing hearth-orange metal ember tin!
        tin = make_capsule_limb("EmberTin", 0.054, 0.048, 0.068, m_iron, location=(-0.02, -0.03, -0.045))
        tin.parent = parent
        coals = make_sphere_part("LanternCore", 0.044, scale=(1.0, 1.0, 0.45), location=(-0.02, -0.03, -0.012), mat=m_glow)
        coals.parent = parent
    elif style == "ash":
        # Hanging iron saucer with glowing pale-violet candle!
        saucer = make_capsule_limb("Saucer", 0.048, 0.038, 0.016, m_iron, location=(0, -0.02, -0.115))
        saucer.parent = parent
        wax = make_capsule_limb("CandleWax", 0.016, 0.018, 0.068, m_glow, location=(0, -0.02, -0.075))
        wax.parent = parent
        flame = make_sphere_part("LanternCore", 0.016, scale=(0.75, 0.75, 1.5), location=(0, -0.02, -0.028), mat=m_glow)
        flame.parent = parent


def build_character(style: str, filename: str, cloak_rgba, glow_rgba):
    clear_scene()
    m_cloak = make_mat("mat_cloak", cloak_rgba, rough=0.70)
    m_pants = make_mat("mat_worn_wood", (0.12, 0.11, 0.11, 1.0), rough=0.88)
    m_skin = make_mat("mat_skin", (0.29, 0.23, 0.20, 1.0), rough=0.82)
    m_void = make_mat("mat_void_face", (0.008, 0.008, 0.012, 1.0), rough=0.98)
    m_eye = make_mat("mat_eye_glow", (1, 1, 1, 1), rough=0.1, em=(1, 0.99, 0.95, 1), em_str=5.0)
    m_iron = make_mat("mat_rusted_iron", (0.14, 0.13, 0.13, 1.0), rough=0.45, metal=0.82)
    m_glow = make_mat("mat_lantern_glow", glow_rgba, rough=0.15, em=glow_rgba, em_str=8.0)

    root = bpy.data.objects.new("SquadKid", None)
    bpy.context.collection.objects.link(root)

    body_pivot = bpy.data.objects.new("BodyPivot", None)
    body_pivot.location = (0, 0, 0.27)
    body_pivot.parent = root
    bpy.context.collection.objects.link(body_pivot)

    # Style-specific sculpted torso garment (ZERO generic cylinders!)
    if style == "ember":
        rings = [
            {"z": -0.04, "rx": 0.172, "ry": 0.150, "oy": 0.018, "fold_amp": 0.016, "fold_freq": 5.0},
            {"z": 0.08,  "rx": 0.146, "ry": 0.128, "oy": 0.010, "fold_amp": 0.011, "fold_freq": 5.0},
            {"z": 0.22,  "rx": 0.118, "ry": 0.104, "oy": 0.002, "fold_amp": 0.006, "fold_freq": 5.0},
            {"z": 0.34,  "rx": 0.104, "ry": 0.090, "oy": 0.0,   "fold_amp": 0.003, "fold_freq": 5.0},
            {"z": 0.38,  "rx": 0.072, "ry": 0.068, "oy": 0.0,   "fold_amp": 0.0,   "fold_freq": 5.0},
        ]
        torso = make_loft("CloakTorso", rings, segs=22, cap_top=True, cap_bot=False, mat=m_cloak, solidify=0.014, subsurf_lvl=1)
        torso.parent = body_pivot
        # Classic Little Nightmares front raincoat toggle fasteners
        for idx, bz in enumerate([0.10, 0.19, 0.28]):
            tog = make_box_part(f"Toggle_{idx}", (0.042, 0.018, 0.014),
                                location=(0, -0.140 + idx * 0.016, bz), mat=m_iron)
            tog.parent = body_pivot

    elif style == "moss":
        # Wide dramatic flared rain poncho with frayed uneven lower hem!
        rings = [
            {"z": -0.06, "rx": 0.235, "ry": 0.185, "oy": 0.022, "fold_amp": 0.024, "fold_freq": 6.0, "fray_amp": 0.024},
            {"z": 0.09,  "rx": 0.185, "ry": 0.150, "oy": 0.012, "fold_amp": 0.016, "fold_freq": 6.0},
            {"z": 0.23,  "rx": 0.135, "ry": 0.115, "oy": 0.004, "fold_amp": 0.008, "fold_freq": 6.0},
            {"z": 0.34,  "rx": 0.105, "ry": 0.092, "oy": 0.0,   "fold_amp": 0.003, "fold_freq": 6.0},
            {"z": 0.38,  "rx": 0.072, "ry": 0.068, "oy": 0.0},
        ]
        torso = make_loft("CloakTorso", rings, segs=24, cap_top=True, cap_bot=False, mat=m_cloak, solidify=0.014, subsurf_lvl=1)
        torso.parent = body_pivot
        # Two small poncho collar toggles & hanging drawstrings
        for sx in [-0.028, 0.028]:
            dr = make_capsule_limb(f"Drawstring_{sx}", 0.006, 0.005, 0.11, m_iron, location=(sx, -0.115, 0.29))
            dr.parent = body_pivot

    elif style == "rust":
        # Inner dark tunic + bulky wrapped crimson scarf collar + tattered trailing cloak!
        inner_rings = [
            {"z": 0.00, "rx": 0.125, "ry": 0.108},
            {"z": 0.18, "rx": 0.110, "ry": 0.096},
            {"z": 0.35, "rx": 0.095, "ry": 0.085},
        ]
        tunic = make_loft("InnerTunic", inner_rings, segs=16, cap_top=True, cap_bot=True, mat=m_pants, subsurf_lvl=1)
        tunic.parent = body_pivot

        cape_rings = [
            {"z": -0.05, "rx": 0.195, "ry": 0.165, "oy": 0.042, "fold_amp": 0.024, "fold_freq": 5.0, "fray_amp": 0.030},
            {"z": 0.14,  "rx": 0.155, "ry": 0.132, "oy": 0.024, "fold_amp": 0.014, "fold_freq": 5.0},
            {"z": 0.32,  "rx": 0.130, "ry": 0.118, "oy": 0.005, "fold_amp": 0.006, "fold_freq": 5.0},
            {"z": 0.39,  "rx": 0.115, "ry": 0.105, "oy": 0.0},
        ]
        cape = make_loft("CloakTorso", cape_rings, segs=22, cap_top=True, cap_bot=False, mat=m_cloak, solidify=0.015, subsurf_lvl=1)
        cape.parent = body_pivot
        # Chunky wrapped scarf ring around neck!
        scarf = make_sphere_part("ScarfWrap", 0.125, scale=(1.12, 1.05, 0.42), location=(0, -0.01, 0.355), mat=m_cloak)
        scarf.parent = body_pivot

    elif style == "ash":
        # Rope-cinched waist tunic + flowing tattered layered cape!
        rings = [
            {"z": -0.07, "rx": 0.205, "ry": 0.170, "oy": 0.025, "fold_amp": 0.026, "fold_freq": 6.0, "fray_amp": 0.032},
            {"z": 0.11,  "rx": 0.135, "ry": 0.115, "oy": 0.010, "fold_amp": 0.012, "fold_freq": 6.0},
            {"z": 0.19,  "rx": 0.108, "ry": 0.095, "oy": 0.004, "fold_amp": 0.006, "fold_freq": 6.0},
            {"z": 0.32,  "rx": 0.125, "ry": 0.110, "oy": 0.004, "fold_amp": 0.008, "fold_freq": 6.0},
            {"z": 0.38,  "rx": 0.078, "ry": 0.072, "oy": 0.0},
        ]
        torso = make_loft("CloakTorso", rings, segs=24, cap_top=True, cap_bot=False, mat=m_cloak, solidify=0.014, subsurf_lvl=1)
        torso.parent = body_pivot
        # Rope waist belt
        belt = make_sphere_part("RopeBelt", 0.115, scale=(1.04, 0.94, 0.18), location=(0, 0.0, 0.19), mat=m_iron)
        belt.parent = body_pivot

    # Head Pivot + Authentic Hollow Sculpted Hood + Limbo Glowing Eyes
    head_pivot = bpy.data.objects.new("HeadPivot", None)
    head_pivot.location = (0, -0.01, 0.37)
    head_pivot.parent = body_pivot
    bpy.context.collection.objects.link(head_pivot)
    build_sculpted_hood(head_pivot, style, m_cloak, m_void, m_eye)

    # Human legs (Rust, Moss & Ash wear dark cropped trousers; Ember bare legs matching concept!)
    build_human_legs(root, has_pants=(style != "ember"), m_skin=m_skin, m_pants=m_pants)
    build_arms_and_prop(body_pivot, style, m_cloak, m_skin, m_iron, m_glow)

    path = os.path.join(OUT_DIR, filename)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, export_apply=False, export_materials="EXPORT")
    print(f"Exported hero character: {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    build_character("ember", "kid_ember.glb", (0.85, 0.62, 0.04, 1.0), (1.0, 0.65, 0.18, 1.0))
    build_character("moss",  "kid_moss.glb",  (0.11, 0.66, 0.68, 1.0), (0.24, 0.92, 0.92, 1.0))
    build_character("rust",  "kid_rust.glb",  (0.76, 0.20, 0.14, 1.0), (1.0, 0.38, 0.18, 1.0))
    build_character("ash",   "kid_ash.glb",   (0.64, 0.58, 0.80, 1.0), (0.84, 0.78, 1.0, 1.0))
    print("All 4 sculpted Phase 2 squad characters generated!")
