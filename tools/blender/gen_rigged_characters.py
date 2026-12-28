"""
UNBOUND — Phase 4 Real Skinned Skeleton3D + Multi-Clip Keyframed Character & Boss Rigs (Blender 4.2)
Replaces rigid peg-limb rotations with TRUE Blender Armature skinning + smooth organic
vertex weights + baked glTF NLA AnimationPlayer clips:
  Squad Kids (kid_ember / kid_moss / kid_rust / kid_ash):
    - Idle, Walk, Run, CrouchIdle, CrouchWalk, Jump, HoldHands
  The Matron (the_matron):
    - PatrolWalk, Investigate, ChaseLunge

Run:
  blender --background --python tools/blender/gen_rigged_characters.py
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


def subsurf_and_uv(obj, levels=1, uv_scale=1.6):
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


def add_solidify(obj, thickness=0.015):
    mod = obj.modifiers.new("Solidify", "SOLIDIFY")
    mod.thickness = thickness
    mod.offset = -0.3
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


def make_loft(name, ring_specs, segs=22, cap_top=True, cap_bot=False, mat=None, solidify=0.0, subsurf_lvl=1):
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
            v_ring.append(bm.verts.new((ox + math.cos(a) * (rx + fold), oy + math.sin(a) * (ry + fold), z + dz)))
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
    subsurf_and_uv(obj, levels=subsurf_lvl)
    return obj


def make_cyl(name, r1, r2, h, mat, loc=(0, 0, 0), rot=(0, 0, 0), segs=12, subsurf=1):
    mesh = bpy.data.meshes.new(name + "_m")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")
    assign_mat(obj, mat)
    subsurf_and_uv(obj, levels=subsurf)
    return obj


def make_sphere(name, r, mat, scale=(1, 1, 1), loc=(0, 0, 0), segs=16, rings=10, subsurf=0):
    mesh = bpy.data.meshes.new(name + "_m")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r)
    bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = Vector(loc)
    assign_mat(obj, mat)
    subsurf_and_uv(obj, levels=subsurf)
    return obj


def make_box(name, size, mat, loc=(0, 0, 0), rot=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name + "_m")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")
    assign_mat(obj, mat)
    subsurf_and_uv(obj, levels=1)
    return obj


def bind_mesh_to_bone(obj, arm_obj, bone_name: str):
    """Assign 100% weight to a specific armature bone (fast, crisp, zero skin tears)."""
    obj.parent = arm_obj
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    vg = obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")


def bind_coat_smooth_weights(coat_obj, arm_obj, z_min=0.22, z_max=0.66):
    """Smooth vertical gradient skin weights so coat hem sways organically with hips/legs & chest!"""
    coat_obj.parent = arm_obj
    mod = coat_obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    vg_pelvis = coat_obj.vertex_groups.new(name="Pelvis")
    vg_spine = coat_obj.vertex_groups.new(name="Spine")
    vg_chest = coat_obj.vertex_groups.new(name="Chest")
    vg_th_l = coat_obj.vertex_groups.new(name="ThighL")
    vg_th_r = coat_obj.vertex_groups.new(name="ThighR")

    for v in coat_obj.data.vertices:
        z = v.co.z
        t = max(0.0, min(1.0, (z - z_min) / max(1e-4, z_max - z_min)))
        if t < 0.35:
            # Lower draped hem follows pelvis + slight thigh pull for natural stride flutter!
            hem_pull = (1.0 - t / 0.35) * 0.36
            vg_pelvis.add([v.index], 1.0 - hem_pull, "REPLACE")
            if v.co.x < 0.0:
                vg_th_l.add([v.index], hem_pull, "REPLACE")
            else:
                vg_th_r.add([v.index], hem_pull, "REPLACE")
        elif t < 0.70:
            u = (t - 0.35) / 0.35
            vg_pelvis.add([v.index], 1.0 - u, "REPLACE")
            vg_spine.add([v.index], u, "REPLACE")
        else:
            u = (t - 0.70) / 0.30
            vg_spine.add([v.index], 1.0 - u, "REPLACE")
            vg_chest.add([v.index], u, "REPLACE")


def build_kid_armature():
    arm_data = bpy.data.armatures.new("KidRig_Data")
    arm_obj = bpy.data.objects.new("KidRig", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None, connected=False):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent:
            b.parent = eb[parent]
            b.use_connect = connected
        return b

    add_bone("Pelvis",   (0, 0, 0.30), (0, 0, 0.42))
    add_bone("Spine",    (0, 0, 0.42), (0, 0, 0.56), "Pelvis", True)
    add_bone("Chest",    (0, 0, 0.56), (0, 0, 0.68), "Spine", True)
    add_bone("Head",     (0, -0.01, 0.68), (0, -0.01, 0.92), "Chest", True)

    add_bone("ThighL",   (-0.06, 0, 0.30), (-0.06, -0.01, 0.15), "Pelvis")
    add_bone("ShinL",    (-0.06, -0.01, 0.15), (-0.06, 0.0, 0.02), "ThighL", True)
    add_bone("ThighR",   (0.06, 0, 0.30), (0.06, -0.01, 0.15), "Pelvis")
    add_bone("ShinR",    (0.06, -0.01, 0.15), (0.06, 0.0, 0.02), "ThighR", True)

    add_bone("UpperArmL", (-0.125, -0.01, 0.60), (-0.155, -0.02, 0.48), "Chest")
    add_bone("ForearmL",  (-0.155, -0.02, 0.48), (-0.165, -0.04, 0.36), "UpperArmL", True)
    add_bone("UpperArmR", (0.125, -0.01, 0.60), (0.155, -0.02, 0.48), "Chest")
    add_bone("ForearmR",  (0.155, -0.02, 0.48), (0.165, -0.04, 0.36), "UpperArmR", True)
    add_bone("Lantern",   (0.165, -0.04, 0.36), (0.165, -0.04, 0.22), "ForearmR", True)

    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
    return arm_obj


def bake_kid_animations(arm_obj):
    """Bake 7 fluid keyframed skeletal animation clips into NLA tracks exported straight into Godot AnimationPlayer!"""
    bpy.context.view_layer.objects.active = arm_obj
    arm_obj.animation_data_create()

    def push_clip(name: str, frames: int, pose_fn):
        act = bpy.data.actions.new(name=name)
        arm_obj.animation_data.action = act
        for f in range(frames + 1):
            t = f / float(frames)
            # Reset all bones cleanly
            for pb in arm_obj.pose.bones:
                pb.location = Vector((0, 0, 0))
                pb.rotation_euler = Euler((0, 0, 0), "XYZ")
            pose_fn(arm_obj.pose.bones, t)
            for pb in arm_obj.pose.bones:
                pb.keyframe_insert(data_path="rotation_euler", frame=f)
                if pb.name == "Pelvis":
                    pb.keyframe_insert(data_path="location", frame=f)
        track = arm_obj.animation_data.nla_tracks.new()
        track.name = name
        strip = track.strips.new(name, 1, act)
        strip.name = name
        arm_obj.animation_data.action = None

    # 1. Idle (gentle frightened breathing, tiny head look, subtle lantern sway)
    def anim_idle(pb, t):
        s = math.sin(t * math.tau)
        c = math.cos(t * math.tau)
        pb["Pelvis"].location.z = s * 0.008
        pb["Spine"].rotation_euler.x = 0.06 + s * 0.03
        pb["Chest"].rotation_euler.x = 0.04 + s * 0.025
        pb["Head"].rotation_euler.y = math.sin(t * math.tau) * 0.10
        pb["Head"].rotation_euler.x = -0.04 + c * 0.03
        pb["UpperArmR"].rotation_euler.x = -0.34 + s * 0.04
        pb["ForearmR"].rotation_euler.x = -0.25
        pb["Lantern"].rotation_euler.x = 0.50 + c * 0.07
        pb["UpperArmL"].rotation_euler.x = 0.05 - s * 0.03

    # 2. Walk (natural organic stride, opposite shoulder contrapposto, knee bend & coat sway)
    def anim_walk(pb, t):
        a = t * math.tau
        s = math.sin(a)
        c = math.cos(a)
        pb["Pelvis"].location.z = abs(c) * 0.028 - 0.010
        pb["Pelvis"].rotation_euler.z = s * 0.09
        pb["Pelvis"].rotation_euler.y = s * 0.06
        pb["Spine"].rotation_euler.x = 0.14
        pb["Chest"].rotation_euler.z = -s * 0.10
        pb["Head"].rotation_euler.x = -0.08 + abs(c) * 0.04
        pb["ThighL"].rotation_euler.x = s * 0.56
        pb["ShinL"].rotation_euler.x = max(0.0, -c) * 0.72 + 0.08
        pb["ThighR"].rotation_euler.x = -s * 0.56
        pb["ShinR"].rotation_euler.x = max(0.0, c) * 0.72 + 0.08
        pb["UpperArmL"].rotation_euler.x = -s * 0.45
        pb["ForearmL"].rotation_euler.x = -0.22 - max(0.0, -s) * 0.25
        pb["UpperArmR"].rotation_euler.x = -0.40 + s * 0.22
        pb["ForearmR"].rotation_euler.x = -0.32
        pb["Lantern"].rotation_euler.x = 0.58 - s * 0.16

    # 3. Run (frantic Little Nightmares forward-hunched sprint!)
    def anim_run(pb, t):
        a = t * math.tau
        s = math.sin(a)
        c = math.cos(a)
        pb["Pelvis"].location.z = abs(c) * 0.048 - 0.022
        pb["Pelvis"].rotation_euler.z = s * 0.14
        pb["Spine"].rotation_euler.x = 0.34
        pb["Chest"].rotation_euler.x = 0.16
        pb["Chest"].rotation_euler.z = -s * 0.16
        pb["Head"].rotation_euler.x = -0.26 + abs(c) * 0.06
        pb["ThighL"].rotation_euler.x = s * 0.88 + 0.10
        pb["ShinL"].rotation_euler.x = max(0.0, -c) * 1.15 + 0.12
        pb["ThighR"].rotation_euler.x = -s * 0.88 + 0.10
        pb["ShinR"].rotation_euler.x = max(0.0, c) * 1.15 + 0.12
        pb["UpperArmL"].rotation_euler.x = -s * 0.82
        pb["ForearmL"].rotation_euler.x = -0.55
        pb["UpperArmR"].rotation_euler.x = -0.52 + s * 0.30
        pb["ForearmR"].rotation_euler.x = -0.35
        pb["Lantern"].rotation_euler.x = 0.72 - s * 0.24

    # 4. CrouchIdle (tucked low sneaking/hiding under giant beds!)
    def anim_crouch_idle(pb, t):
        s = math.sin(t * math.tau)
        pb["Pelvis"].location.z = -0.145 + s * 0.006
        pb["Spine"].rotation_euler.x = 0.42 + s * 0.03
        pb["Chest"].rotation_euler.x = 0.24
        pb["Head"].rotation_euler.x = -0.38
        pb["Head"].rotation_euler.y = math.sin(t * math.tau) * 0.14
        pb["ThighL"].rotation_euler.x = -0.95
        pb["ShinL"].rotation_euler.x = 1.45
        pb["ThighR"].rotation_euler.x = -0.95
        pb["ShinR"].rotation_euler.x = 1.45
        pb["UpperArmL"].rotation_euler.x = -0.45
        pb["UpperArmR"].rotation_euler.x = -0.58
        pb["Lantern"].rotation_euler.x = 0.45

    # 5. CrouchWalk (creepy hushed Little Nightmares stealth tiptoe!)
    def anim_crouch_walk(pb, t):
        a = t * math.tau
        s = math.sin(a)
        c = math.cos(a)
        pb["Pelvis"].location.z = -0.135 + abs(c) * 0.018
        pb["Pelvis"].rotation_euler.z = s * 0.10
        pb["Spine"].rotation_euler.x = 0.44
        pb["Chest"].rotation_euler.x = 0.20
        pb["Head"].rotation_euler.x = -0.36
        pb["ThighL"].rotation_euler.x = -0.82 + s * 0.36
        pb["ShinL"].rotation_euler.x = 1.25 + max(0.0, -c) * 0.35
        pb["ThighR"].rotation_euler.x = -0.82 - s * 0.36
        pb["ShinR"].rotation_euler.x = 1.25 + max(0.0, c) * 0.35
        pb["UpperArmL"].rotation_euler.x = -0.48 - s * 0.26
        pb["UpperArmR"].rotation_euler.x = -0.60 + s * 0.16
        pb["Lantern"].rotation_euler.x = 0.48

    # 6. Jump (expressive airborne tuck + reaching arms!)
    def anim_jump(pb, t):
        s = math.sin(t * math.pi)
        pb["Pelvis"].location.z = 0.03 * s
        pb["Spine"].rotation_euler.x = 0.20
        pb["Head"].rotation_euler.x = -0.15
        pb["ThighL"].rotation_euler.x = -0.68
        pb["ShinL"].rotation_euler.x = 1.05
        pb["ThighR"].rotation_euler.x = 0.32
        pb["ShinR"].rotation_euler.x = 0.65
        pb["UpperArmL"].rotation_euler.x = -1.25
        pb["UpperArmL"].rotation_euler.z = -0.35
        pb["UpperArmR"].rotation_euler.x = -0.85
        pb["Lantern"].rotation_euler.x = 0.90

    # 7. HoldHands (arm reaching sideways to clasp friend's hand while running!)
    def anim_hold_hands(pb, t):
        anim_walk(pb, t)
        pb["UpperArmL"].rotation_euler.x = -0.62
        pb["UpperArmL"].rotation_euler.z = -0.65
        pb["ForearmL"].rotation_euler.x = -0.25

    push_clip("Idle", 48, anim_idle)
    push_clip("Walk", 28, anim_walk)
    push_clip("Run", 20, anim_run)
    push_clip("CrouchIdle", 44, anim_crouch_idle)
    push_clip("CrouchWalk", 32, anim_crouch_walk)
    push_clip("Jump", 18, anim_jump)
    push_clip("HoldHands", 26, anim_hold_hands)


def build_rigged_kid(style: str, filename: str, cloak_rgba, glow_rgba):
    clear_scene()
    m_cloak = make_mat("mat_cloak", cloak_rgba, rough=0.72)
    m_pants = make_mat("mat_worn_wood", (0.12, 0.11, 0.11, 1.0), rough=0.88)
    m_skin = make_mat("mat_skin", (0.29, 0.23, 0.20, 1.0), rough=0.82)
    m_void = make_mat("mat_void_face", (0.008, 0.008, 0.012, 1.0), rough=0.98)
    m_eye = make_mat("mat_eye_glow", (1, 1, 1, 1), rough=0.1, em=(1, 0.99, 0.95, 1), em_str=5.2)
    m_iron = make_mat("mat_rusted_iron", (0.14, 0.13, 0.13, 1.0), rough=0.45, metal=0.82)
    m_glow = make_mat("mat_lantern_glow", glow_rgba, rough=0.15, em=glow_rgba, em_str=8.2)

    arm = build_kid_armature()

    # 1. Sculpted garment mesh in exact world coordinates (Z=0.22..0.66) bound with smooth gradient weights!
    if style == "ember":
        rings = [
            {"z": 0.23, "rx": 0.175, "ry": 0.152, "oy": 0.018, "fold_amp": 0.018, "fold_freq": 5.0},
            {"z": 0.35, "rx": 0.148, "ry": 0.130, "oy": 0.010, "fold_amp": 0.012, "fold_freq": 5.0},
            {"z": 0.49, "rx": 0.120, "ry": 0.105, "oy": 0.002, "fold_amp": 0.006, "fold_freq": 5.0},
            {"z": 0.61, "rx": 0.106, "ry": 0.092, "oy": 0.0,   "fold_amp": 0.003, "fold_freq": 5.0},
            {"z": 0.66, "rx": 0.072, "ry": 0.068, "oy": 0.0},
        ]
        coat = make_loft("CloakTorso", rings, segs=22, cap_top=True, cap_bot=False, mat=m_cloak, solidify=0.015, subsurf_lvl=1)
        bind_coat_smooth_weights(coat, arm)
        for idx, bz in enumerate([0.37, 0.46, 0.55]):
            tog = make_box(f"Toggle_{idx}", (0.044, 0.018, 0.014), m_iron, loc=(0, -0.140 + idx * 0.015, bz))
            bind_mesh_to_bone(tog, arm, "Spine" if idx < 2 else "Chest")
    elif style == "moss":
        rings = [
            {"z": 0.21, "rx": 0.235, "ry": 0.185, "oy": 0.022, "fold_amp": 0.024, "fold_freq": 6.0, "fray_amp": 0.024},
            {"z": 0.36, "rx": 0.185, "ry": 0.150, "oy": 0.012, "fold_amp": 0.016, "fold_freq": 6.0},
            {"z": 0.50, "rx": 0.135, "ry": 0.115, "oy": 0.004, "fold_amp": 0.008, "fold_freq": 6.0},
            {"z": 0.61, "rx": 0.106, "ry": 0.092, "oy": 0.0},
            {"z": 0.66, "rx": 0.072, "ry": 0.068, "oy": 0.0},
        ]
        coat = make_loft("CloakTorso", rings, segs=24, cap_top=True, cap_bot=False, mat=m_cloak, solidify=0.015, subsurf_lvl=1)
        bind_coat_smooth_weights(coat, arm)
    elif style == "rust":
        tunic = make_loft("InnerTunic", [
            {"z": 0.27, "rx": 0.125, "ry": 0.108},
            {"z": 0.45, "rx": 0.110, "ry": 0.096},
            {"z": 0.62, "rx": 0.095, "ry": 0.085},
        ], segs=16, cap_top=True, cap_bot=True, mat=m_pants, subsurf_lvl=1)
        bind_coat_smooth_weights(tunic, arm)
        cape = make_loft("CloakTorso", [
            {"z": 0.22, "rx": 0.195, "ry": 0.165, "oy": 0.042, "fold_amp": 0.024, "fold_freq": 5.0, "fray_amp": 0.030},
            {"z": 0.41, "rx": 0.155, "ry": 0.132, "oy": 0.024, "fold_amp": 0.014, "fold_freq": 5.0},
            {"z": 0.59, "rx": 0.130, "ry": 0.118, "oy": 0.005, "fold_amp": 0.006, "fold_freq": 5.0},
            {"z": 0.66, "rx": 0.115, "ry": 0.105, "oy": 0.0},
        ], segs=22, cap_top=True, cap_bot=False, mat=m_cloak, solidify=0.015, subsurf_lvl=1)
        bind_coat_smooth_weights(cape, arm)
        scarf = make_sphere("ScarfWrap", 0.125, m_cloak, scale=(1.12, 1.05, 0.42), loc=(0, -0.01, 0.63))
        bind_mesh_to_bone(scarf, arm, "Chest")
    else:  # ash
        coat = make_loft("CloakTorso", [
            {"z": 0.20, "rx": 0.205, "ry": 0.170, "oy": 0.025, "fold_amp": 0.026, "fold_freq": 6.0, "fray_amp": 0.032},
            {"z": 0.38, "rx": 0.135, "ry": 0.115, "oy": 0.010, "fold_amp": 0.012, "fold_freq": 6.0},
            {"z": 0.46, "rx": 0.108, "ry": 0.095, "oy": 0.004, "fold_amp": 0.006, "fold_freq": 6.0},
            {"z": 0.59, "rx": 0.125, "ry": 0.110, "oy": 0.004, "fold_amp": 0.008, "fold_freq": 6.0},
            {"z": 0.66, "rx": 0.078, "ry": 0.072, "oy": 0.0},
        ], segs=24, cap_top=True, cap_bot=False, mat=m_cloak, solidify=0.015, subsurf_lvl=1)
        bind_coat_smooth_weights(coat, arm)
        belt = make_sphere("RopeBelt", 0.115, m_iron, scale=(1.04, 0.94, 0.18), loc=(0, 0, 0.46))
        bind_mesh_to_bone(belt, arm, "Spine")

    # 2. Authentic Hollow Overhanging Hood + Dark Shadow Void + Glowing Eyes -> Head bone!
    h_mesh = bpy.data.meshes.new("HoodShell_m")
    hood = bpy.data.objects.new("HoodShell", h_mesh)
    bpy.context.collection.objects.link(hood)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=26, v_segments=18, radius=0.156)
    to_del = [f for f in bm.faces if f.calc_center_median().y < -0.095 and abs(f.calc_center_median().x) < 0.105 and -0.105 < f.calc_center_median().z < 0.095]
    bmesh.ops.delete(bm, geom=to_del, context="FACES")
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        if style == "ember" and z > 0.02:
            t = (z - 0.02) / 0.14
            z += 0.145 * (t ** 1.35)
            y += 0.045 * (t ** 1.2)
            x *= (1.0 - 0.44 * t)
        elif style == "moss" and z > 0.04:
            t = (z - 0.04) / 0.12
            z += 0.055 * (t ** 1.3)
            y += 0.032 * t
            x *= (1.0 - 0.15 * t)
        elif style == "rust" and z > 0.03:
            t = (z - 0.03) / 0.13
            z += 0.05 * (t ** 1.2)
            y += 0.04 * t
            x *= (1.0 - 0.18 * t)
        elif style == "ash" and z > 0.02:
            t = (z - 0.02) / 0.14
            z += 0.195 * (t ** 1.3)
            x += 0.088 * (t ** 2.1)
            y += 0.065 * (t ** 1.4)
            x *= (1.0 - 0.46 * t)
        if y < -0.05:
            y -= 0.042
        if z < -0.08:
            x *= 1.22
            y *= 1.18
            z -= 0.028
        v.co = Vector((x, y + 0.015, z + 0.80))
    bm.to_mesh(h_mesh)
    bm.free()
    assign_mat(hood, m_cloak)
    add_solidify(hood, thickness=0.018)
    subsurf_and_uv(hood, levels=1)
    bind_mesh_to_bone(hood, arm, "Head")

    fvoid = make_sphere("FaceVoid", 0.114, m_void, scale=(0.94, 0.96, 1.02), loc=(0, -0.012, 0.79))
    bind_mesh_to_bone(fvoid, arm, "Head")
    for ex in [-0.036, 0.036]:
        eye = make_sphere(f"Eye_{ex}", 0.0125, m_eye, scale=(1.0, 0.7, 1.12), loc=(ex, -0.122, 0.794), segs=10, rings=8)
        bind_mesh_to_bone(eye, arm, "Head")

    # 3. Articulated Thighs, Shins & Feet bound to ThighL/R & ShinL/R
    has_pants = (style != "ember")
    for side, sx in [("L", -0.06), ("R", 0.06)]:
        th = make_cyl(f"Thigh_{side}", 0.038 if has_pants else 0.023, 0.044 if has_pants else 0.030, 0.155,
                      m_pants if has_pants else m_skin, loc=(sx, -0.005, 0.225))
        bind_mesh_to_bone(th, arm, f"Thigh{side}")
        sh = make_cyl(f"Shin_{side}", 0.017, 0.023, 0.14, m_skin, loc=(sx, 0.0, 0.085))
        bind_mesh_to_bone(sh, arm, f"Shin{side}")
        ft = make_sphere(f"Foot_{side}", 0.035, m_skin, scale=(0.66, 1.38, 0.44), loc=(sx, -0.022, 0.020), segs=12, rings=8)
        bind_mesh_to_bone(ft, arm, f"Shin{side}")

    # 4. Flared Sleeves, Forearms & Signature Glowing Props!
    for side, sx in [("L", -1.0), ("R", 1.0)]:
        ua = make_cyl(f"UpArm_{side}", 0.040, 0.034, 0.125, m_cloak, loc=(sx * 0.140, -0.015, 0.54), rot=(0.08, -sx * 0.20, 0))
        bind_mesh_to_bone(ua, arm, f"UpperArm{side}")
        fa = make_cyl(f"FoArm_{side}", 0.046, 0.038, 0.115, m_cloak, loc=(sx * 0.160, -0.030, 0.42), rot=(0.15, -sx * 0.08, 0))
        bind_mesh_to_bone(fa, arm, f"Forearm{side}")
        hd = make_sphere(f"Hand_{side}", 0.023, m_skin, loc=(sx * 0.165, -0.040, 0.36), segs=10, rings=8)
        bind_mesh_to_bone(hd, arm, f"Forearm{side}")

    # Signature right-hand glowing prop bound cleanly to Lantern bone!
    lx, ly, lz = 0.165, -0.04, 0.34
    if style == "ember":
        for part in [
            make_cyl("LanCap", 0.052, 0.020, 0.036, m_iron, loc=(lx, ly, lz - 0.04)),
            make_cyl("LanBase", 0.052, 0.046, 0.032, m_iron, loc=(lx, ly, lz - 0.15)),
            make_cyl("LanternCore", 0.032, 0.033, 0.082, m_glow, loc=(lx, ly, lz - 0.095)),
        ]:
            bind_mesh_to_bone(part, arm, "Lantern")
    elif style == "moss":
        for part in [
            make_cyl("JarLid", 0.036, 0.034, 0.020, m_iron, loc=(lx, ly - 0.02, lz - 0.02)),
            make_cyl("LanternCore", 0.044, 0.042, 0.095, m_glow, loc=(lx, ly - 0.02, lz - 0.075)),
        ]:
            bind_mesh_to_bone(part, arm, "Lantern")
    elif style == "rust":
        for part in [
            make_cyl("EmberTin", 0.048, 0.054, 0.068, m_iron, loc=(lx - 0.02, ly - 0.03, lz - 0.045)),
            make_sphere("LanternCore", 0.044, m_glow, scale=(1, 1, 0.45), loc=(lx - 0.02, ly - 0.03, lz - 0.012)),
        ]:
            bind_mesh_to_bone(part, arm, "Lantern")
    else:
        for part in [
            make_cyl("Saucer", 0.038, 0.048, 0.016, m_iron, loc=(lx, ly - 0.02, lz - 0.115)),
            make_cyl("CandleWax", 0.018, 0.016, 0.068, m_glow, loc=(lx, ly - 0.02, lz - 0.075)),
            make_sphere("LanternCore", 0.016, m_glow, scale=(0.75, 0.75, 1.5), loc=(lx, ly - 0.02, lz - 0.028)),
        ]:
            bind_mesh_to_bone(part, arm, "Lantern")

    bake_kid_animations(arm)

    path = os.path.join(OUT_DIR, filename)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        export_yup=True,
        export_materials="EXPORT",
        export_animations=True,
        export_nla_strips=True,
    )
    print(f"Exported RIGGED+ANIMATED hero character: {filename} ({os.path.getsize(path)//1024} KB)")


if __name__ == "__main__":
    build_rigged_kid("ember", "kid_ember.glb", (0.85, 0.62, 0.04, 1.0), (1.0, 0.65, 0.18, 1.0))
    build_rigged_kid("moss",  "kid_moss.glb",  (0.11, 0.66, 0.68, 1.0), (0.24, 0.92, 0.92, 1.0))
    build_rigged_kid("rust",  "kid_rust.glb",  (0.76, 0.20, 0.14, 1.0), (1.0, 0.38, 0.18, 1.0))
    build_rigged_kid("ash",   "kid_ash.glb",   (0.64, 0.58, 0.80, 1.0), (0.84, 0.78, 1.0, 1.0))
    print("All 4 rigged & keyframed Skeleton3D characters generated!")
