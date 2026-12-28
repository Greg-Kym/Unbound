"""
UNBOUND — Phase 3 Chapter 1 Production Blender 4.2 Asset Generator
Generates all hero assets for Zones 1B, 1C, and 1D + Chapter 1 Boss:
  - the_matron.glb      : 4.4m hunched grotesque caretaker boss (spectacles, keyring, swinging iron lantern, claw arm)
  - furnace_stove.glb   : Colossal Victorian cast-iron coal furnace + glowing core + twin cauldrons
  - kitchen_table.glb   : Giant wooden butcher prep table (open hide tunnel underneath) + hanging pot rack
  - cellar_arch_bay.glb : Flooded subterranean brick vault arches + overhead iron light grates + catwalk
  - sluice_gate.glb     : Heavy rusted iron floodgate & hand-crank wheel mechanism
  - tin_can.glb         : Throwable distractor rusted tin can

Run:
  blender --background --python tools/blender/gen_chapter1_boss_and_zones.py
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


def make_mat(name, color=(0.4, 0.4, 0.4, 1), rough=0.72, metal=0.0, em=(0, 0, 0, 1), em_str=0.0):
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


def finish_mesh(obj, bevel_w=0.0, subsurf=0, uv_scale=0.5, jitter=0.0, seed=1):
    if bevel_w > 0.0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel_w
        mod.segments = 2
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(32.0)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    if subsurf > 0:
        mod = obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    if jitter > 0.0:
        rng = random.Random(seed)
        for v in obj.data.vertices:
            v.co.x += rng.uniform(-jitter, jitter)
            v.co.y += rng.uniform(-jitter, jitter)
            v.co.z += rng.uniform(-jitter, jitter)
    for p in obj.data.polygons:
        p.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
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


def make_box(name, size, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=0.025, jitter=0.0, seed=1, uv=0.5):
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
    if mat:
        assign_mat(obj, mat)
    finish_mesh(obj, bevel_w=bevel, jitter=jitter, seed=seed, uv_scale=uv)
    return obj


def make_cyl(name, r1, r2, h, segs=14, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=0.01, uv=0.5):
    mesh = bpy.data.meshes.new(name + "_m")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")
    if mat:
        assign_mat(obj, mat)
    finish_mesh(obj, bevel_w=bevel, uv_scale=uv)
    return obj


def make_sphere(name, r, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), mat=None, segs=16, rings=12, subsurf=0):
    mesh = bpy.data.meshes.new(name + "_m")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r)
    bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")
    if mat:
        assign_mat(obj, mat)
    finish_mesh(obj, subsurf=subsurf, uv_scale=1.0)
    return obj


def export_glb(filename: str):
    path = os.path.join(OUT_DIR, filename)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, export_apply=False, export_materials="EXPORT")
    print(f"Exported Chapter 1 GLB: {path} ({os.path.getsize(path)} bytes)")


# ---------------------------------------------------------------------------
# 1. THE MATRON — Chapter 1 Towering Grotesque Caretaker Boss (~4.2m hunched)
#    Directly matches docs/concept_art/the_matron_dormitory.jpg!
# ---------------------------------------------------------------------------
def build_the_matron():
    clear_scene()
    m_apron = make_mat("mat_dorm_wallpaper", (0.36, 0.37, 0.32, 1.0), rough=0.86)
    m_dress = make_mat("mat_worn_wood", (0.16, 0.17, 0.16, 1.0), rough=0.88)
    m_skin = make_mat("mat_backlit_cloth", (0.56, 0.52, 0.45, 1.0), rough=0.72)
    m_hair = make_mat("mat_wet_slate", (0.18, 0.19, 0.20, 1.0), rough=0.85)
    m_iron = make_mat("mat_rusted_iron", (0.14, 0.13, 0.13, 1.0), rough=0.42, metal=0.85)
    m_lens = make_mat("mat_beacon_glow", (0.78, 0.88, 0.62, 1.0), rough=0.12, em=(0.76, 0.85, 0.52, 1), em_str=2.6)
    m_lantern = make_mat("mat_matron_lantern", (0.85, 0.96, 0.58, 1.0), rough=0.1, em=(0.82, 0.94, 0.48, 1), em_str=11.0)

    root = bpy.data.objects.new("TheMatron", None)
    bpy.context.collection.objects.link(root)

    # Heavy stubby legs under long stained skirt (Z=0..1.1m)
    for side, sx in [("LeftLeg", -0.44), ("RightLeg", 0.44)]:
        lp = bpy.data.objects.new(side, None)
        lp.location = (sx, 0, 1.10)
        lp.parent = root
        bpy.context.collection.objects.link(lp)
        shin = make_cyl(side + "_Shin", 0.15, 0.21, 0.98, segs=12, loc=(0, 0, -0.50), mat=m_skin)
        shin.parent = lp
        shoe = make_sphere(side + "_Shoe", 0.24, scale=(0.85, 1.45, 0.55), loc=(0, -0.14, -1.00), mat=m_dress)
        shoe.parent = lp

    # Massive Hunched Torso Pivot (Z=1.15m)
    torso_piv = bpy.data.objects.new("TorsoPivot", None)
    torso_piv.location = (0, 0, 1.15)
    torso_piv.parent = root
    bpy.context.collection.objects.link(torso_piv)

    # Bell-shaped filthy apron & tattered dress skirt
    skirt = make_cyl("ApronSkirt", 0.96, 0.72, 1.55, segs=18, loc=(0, 0.05, 0.52), mat=m_apron, bevel=0.04)
    skirt.parent = torso_piv
    # Enormous grotesque hunched back hump!
    hump = make_sphere("HunchBack", 0.96, scale=(0.95, 1.18, 1.12), loc=(0, 0.36, 1.72), mat=m_dress, subsurf=1)
    hump.parent = torso_piv
    chest = make_sphere("Chest", 0.78, scale=(1.02, 0.92, 1.05), loc=(0, -0.18, 1.38), mat=m_apron, subsurf=1)
    chest.parent = torso_piv

    # Rusted Keyring Belt dangling at her waist!
    belt = make_cyl("WaistBelt", 0.79, 0.80, 0.12, segs=18, loc=(0, -0.02, 0.92), mat=m_iron, bevel=0.01)
    belt.parent = torso_piv
    key_ring = make_cyl("KeyRing", 0.16, 0.16, 0.03, segs=12, loc=(-0.56, -0.62, 0.76), rot=(math.radians(90), 0, 0.3), mat=m_iron)
    key_ring.parent = torso_piv
    for k in range(4):
        key = make_box(f"IronKey_{k}", (0.045, 0.025, 0.34), loc=(-0.64 + k * 0.06, -0.65, 0.54),
                       rot=(0.1 * k, -0.15 + k * 0.1, 0), mat=m_iron, bevel=0.005)
        key.parent = torso_piv

    # Head jutting forward from hunch with oversized creepy round spectacles!
    head_piv = bpy.data.objects.new("HeadPivot", None)
    head_piv.location = (0, -0.78, 1.88)
    head_piv.parent = torso_piv
    bpy.context.collection.objects.link(head_piv)

    cranium = make_sphere("Skull", 0.52, scale=(0.96, 1.08, 1.06), loc=(0, -0.10, 0.16), mat=m_skin, subsurf=1)
    cranium.parent = head_piv
    jaw = make_sphere("ChinJaw", 0.36, scale=(0.92, 1.02, 0.82), loc=(0, -0.24, -0.20), mat=m_skin)
    jaw.parent = head_piv
    nose = make_sphere("CrookedNose", 0.13, scale=(0.82, 1.45, 0.95), loc=(0, -0.62, 0.04), rot=(0.25, 0, 0), mat=m_skin)
    nose.parent = head_piv
    hair_bun = make_sphere("HairBun", 0.36, scale=(1.05, 1.15, 0.88), loc=(0, 0.42, 0.32), mat=m_hair)
    hair_bun.parent = head_piv

    # Giant Thick Tortoiseshell Spectacles catching eerie glowing reflections!
    for side, gx in [("SpecL", -0.22), ("SpecR", 0.22)]:
        rim = make_cyl(side + "_Rim", 0.205, 0.205, 0.065, segs=16, loc=(gx, -0.58, 0.18),
                       rot=(math.radians(90), 0, 0), mat=m_iron, bevel=0.01)
        rim.parent = head_piv
        lens = make_cyl(side + "_Lens", 0.165, 0.165, 0.04, segs=16, loc=(gx, -0.60, 0.18),
                        rot=(math.radians(90), 0, 0), mat=m_lens, bevel=0.005)
        lens.parent = head_piv
    bridge = make_box("SpecBridge", (0.14, 0.05, 0.05), loc=(0, -0.60, 0.20), mat=m_iron, bevel=0.008)
    bridge.parent = head_piv

    # Left Arm: Unnaturally long gnarled reaching claw arm!
    l_arm = bpy.data.objects.new("LeftArm", None)
    l_arm.location = (-0.86, -0.12, 1.66)
    l_arm.parent = torso_piv
    bpy.context.collection.objects.link(l_arm)
    l_up = make_cyl("LArmUpper", 0.14, 0.18, 1.10, segs=10, loc=(-0.10, -0.18, -0.48), rot=(0.28, -0.12, 0), mat=m_apron)
    l_up.parent = l_arm
    l_low = make_cyl("LArmFore", 0.11, 0.14, 1.15, segs=10, loc=(-0.16, -0.55, -1.35), rot=(0.45, -0.05, 0), mat=m_skin)
    l_low.parent = l_arm
    l_palm = make_sphere("LPalm", 0.15, scale=(0.85, 1.15, 0.75), loc=(-0.18, -0.86, -1.92), mat=m_skin)
    l_palm.parent = l_arm
    for f_i in range(4):
        fx = -0.28 + f_i * 0.07
        finger = make_cyl(f"LFinger_{f_i}", 0.024, 0.036, 0.42, segs=8,
                          loc=(fx, -0.96, -2.18), rot=(0.35 + f_i * 0.04, 0, 0), mat=m_skin)
        finger.parent = l_arm

    # Right Arm: Extended forward holding the MASSIVE swinging wrought-iron storm lantern!
    r_arm = bpy.data.objects.new("RightArm", None)
    r_arm.location = (0.86, -0.18, 1.66)
    r_arm.parent = torso_piv
    bpy.context.collection.objects.link(r_arm)
    r_up = make_cyl("RArmUpper", 0.14, 0.18, 1.05, segs=10, loc=(0.06, -0.42, -0.22), rot=(0.95, 0.08, 0), mat=m_apron)
    r_up.parent = r_arm
    r_low = make_cyl("RArmFore", 0.11, 0.14, 1.10, segs=10, loc=(0.02, -1.25, -0.32), rot=(1.35, 0.0, 0), mat=m_skin)
    r_low.parent = r_arm
    r_hand = make_sphere("RHand", 0.15, loc=(0.0, -1.78, -0.36), mat=m_skin)
    r_hand.parent = r_arm

    # Boss Lantern Pivot dangling directly from her outstretched right hand!
    lan_piv = bpy.data.objects.new("BossLanternPivot", None)
    lan_piv.location = (0.0, -1.82, -0.42)
    lan_piv.parent = r_arm
    bpy.context.collection.objects.link(lan_piv)
    cap = make_cyl("BossLanCap", 0.34, 0.14, 0.22, segs=12, loc=(0, 0, -0.28), mat=m_iron)
    cap.parent = lan_piv
    base = make_cyl("BossLanBase", 0.36, 0.30, 0.20, segs=12, loc=(0, 0, -0.96), mat=m_iron)
    base.parent = lan_piv
    core = make_cyl("BossLanCore", 0.21, 0.23, 0.52, segs=12, loc=(0, 0, -0.62), mat=m_lantern)
    core.parent = lan_piv
    for k in range(4):
        a = k * (math.tau / 4.0)
        bar = make_cyl(f"BossLanBar_{k}", 0.028, 0.028, 0.62, segs=6,
                       loc=(math.cos(a) * 0.28, math.sin(a) * 0.28, -0.62), mat=m_iron)
        bar.parent = lan_piv

    export_glb("the_matron.glb")


# ---------------------------------------------------------------------------
# 2. COLOSSAL FURNACE STOVE (Zone 1C — Roaring Hearth Fire + Twin Cauldrons)
# ---------------------------------------------------------------------------
def build_furnace_stove():
    clear_scene()
    m_iron = make_mat("mat_rusted_iron", (0.12, 0.12, 0.13, 1.0), rough=0.48, metal=0.82)
    m_brick = make_mat("mat_cellar_brick", (0.24, 0.15, 0.12, 1.0), rough=0.82)
    m_fire = make_mat("mat_furnace_fire", (1.0, 0.42, 0.08, 1.0), rough=0.1, em=(1.0, 0.45, 0.08, 1.0), em_str=13.0)

    # Heavy cast-iron stove body (4.2m wide x 2.0m deep x 2.1m tall)
    make_box("StoveBody", (4.2, 1.9, 2.05), loc=(0, 0, 1.025), mat=m_iron, bevel=0.04, jitter=0.008, seed=10)
    make_box("StoveTopSlab", (4.45, 2.15, 0.18), loc=(0, 0, 2.12), mat=m_iron, bevel=0.03)
    # Recessed glowing furnace firebox + cracked-open iron door pouring warm bloom!
    make_box("FireCore", (1.35, 0.35, 1.05), loc=(0.0, -0.82, 0.92), mat=m_fire, bevel=0.02)
    make_box("FurnaceDoorOpen", (1.15, 0.12, 1.15), loc=(-1.12, -1.28, 0.94), rot=(0, 0, math.radians(-58.0)), mat=m_iron, bevel=0.02)
    make_box("OvenDoorRight", (1.10, 0.10, 1.05), loc=(1.32, -0.96, 0.94), mat=m_iron, bevel=0.02)
    # Iron hood canopy & brick exhaust flue chimney
    make_box("ExhaustHood", (3.6, 1.85, 0.95), loc=(0, 0.1, 4.35), mat=m_iron, bevel=0.05)
    make_box("BrickChimneyFlue", (2.1, 1.3, 2.6), loc=(0, 0.2, 5.9), mat=m_brick, bevel=0.03)
    # Twin colossal blackened iron cauldrons simmering on top!
    for cx, r in [(-1.25, 0.72), (1.15, 0.85)]:
        make_sphere(f"Cauldron_{cx}", r, scale=(1.0, 1.0, 0.86), loc=(cx, 0.0, 2.68), mat=m_iron)
        make_cyl(f"CauldronRim_{cx}", r * 0.92, r * 0.98, 0.16, segs=16, loc=(cx, 0.0, 3.22), mat=m_iron)
        make_cyl(f"BurnerGlow_{cx}", r * 0.75, r * 0.75, 0.06, segs=14, loc=(cx, 0.0, 2.22), mat=m_fire)

    export_glb("furnace_stove.glb")


# ---------------------------------------------------------------------------
# 3. GIANT KITCHEN PREP TABLE (3.6m wide, 1.18m hiding clearance under!)
# ---------------------------------------------------------------------------
def build_kitchen_table():
    clear_scene()
    m_wood = make_mat("mat_worn_wood", (0.24, 0.16, 0.11, 1.0), rough=0.72)
    m_iron = make_mat("mat_rusted_iron", (0.14, 0.14, 0.15, 1.0), rough=0.45, metal=0.82)

    make_box("TableTop", (3.65, 1.75, 0.22), loc=(0, 0, 1.32), mat=m_wood, bevel=0.03, jitter=0.008, seed=21)
    for lx in [-1.58, 1.58]:
        for ly in [-0.68, 0.68]:
            make_box(f"Leg_{lx}_{ly}", (0.20, 0.20, 1.24), loc=(lx, ly, 0.62), mat=m_wood, bevel=0.02)
    # Giant butcher cleaver & metal mixing bowl on top for terrifying scale!
    make_box("CleaverBlade", (0.58, 0.03, 0.26), loc=(-0.75, -0.15, 1.52), rot=(0.2, 0.0, 0.35), mat=m_iron, bevel=0.005)
    make_cyl("CleaverHandle", 0.045, 0.04, 0.32, segs=8, loc=(-1.12, -0.28, 1.50), rot=(0, math.radians(90), 0.35), mat=m_wood)
    make_sphere("MetalBowl", 0.36, scale=(1.0, 1.0, 0.55), loc=(0.85, 0.12, 1.54), mat=m_iron)
    # Overhead hanging wooden pot rack suspended by rusted chains
    make_box("PotRack", (3.4, 1.35, 0.14), loc=(0, 0, 3.85), mat=m_wood, bevel=0.02)
    for cx in [-1.45, 1.45]:
        make_cyl(f"RackChain_{cx}", 0.035, 0.035, 2.2, segs=8, loc=(cx, 0, 4.95), mat=m_iron)
    for hx in [-1.0, 0.0, 0.95]:
        make_cyl(f"Hook_{hx}", 0.025, 0.025, 0.55, segs=8, loc=(hx, -0.3, 3.55), mat=m_iron)

    export_glb("kitchen_table.glb")


# ---------------------------------------------------------------------------
# 4. FLOODED CELLAR VAULTED ARCH BAY (Zone 1D — Brick Arches + Overhead Grates)
# ---------------------------------------------------------------------------
def build_cellar_arch_bay():
    clear_scene()
    m_brick = make_mat("mat_cellar_brick", (0.20, 0.14, 0.12, 1.0), rough=0.78)
    m_wood = make_mat("mat_worn_wood", (0.18, 0.13, 0.09, 1.0), rough=0.76)
    m_iron = make_mat("mat_rusted_iron", (0.12, 0.13, 0.14, 1.0), rough=0.45, metal=0.82)

    # Submerged stone cellar floor slab (top at Z = -0.35 so water sits at Z = 0.0!)
    make_box("CellarFloor", (6.0, 5.4, 0.50), loc=(0, 0, -0.60), mat=m_brick, bevel=0.02)
    # Deep vaulted rear masonry wall + heavy stone buttress pillars
    make_box("CellarBackWall", (6.02, 0.55, 6.2), loc=(0, 2.15, 2.6), mat=m_brick, bevel=0.03, uv=0.4)
    for px in [-2.65, 2.65]:
        make_box(f"ArchPillar_{px}", (0.78, 1.15, 5.4), loc=(px, 1.65, 2.2), mat=m_brick, bevel=0.04)
    # Upper vaulted brick arch lintel & heavy iron ceiling grate bars letting light shafts down!
    make_box("CeilingBeamL", (2.1, 4.6, 0.55), loc=(-1.95, 0.2, 5.2), mat=m_brick, bevel=0.03)
    make_box("CeilingBeamR", (2.1, 4.6, 0.55), loc=(1.95, 0.2, 5.2), mat=m_brick, bevel=0.03)
    for gx in [-0.75, -0.38, 0.0, 0.38, 0.75]:
        make_box(f"GrateBar_{gx}", (0.08, 3.8, 0.12), loc=(gx, 0.2, 5.18), mat=m_iron, bevel=0.01)
    # Narrow mossy wooden sluice catwalk deck hovering just above mirror water (top at Z = 0.05!)
    make_box("CatwalkPlanks", (6.0, 1.45, 0.14), loc=(0, -0.45, -0.02), mat=m_wood, bevel=0.02, jitter=0.008, seed=77)
    for sx in [-2.4, 0.0, 2.4]:
        make_box(f"CatwalkPost_{sx}", (0.16, 0.16, 0.65), loc=(sx, -1.05, -0.25), mat=m_wood, bevel=0.015)

    export_glb("cellar_arch_bay.glb")


# ---------------------------------------------------------------------------
# 5. IRON SLUICE GATE & CRANK WHEEL (Zone 1D Escape Climax!)
# ---------------------------------------------------------------------------
def build_sluice_gate():
    clear_scene()
    m_iron = make_mat("mat_rusted_iron", (0.13, 0.14, 0.15, 1.0), rough=0.46, metal=0.84)
    m_brick = make_mat("mat_cellar_brick", (0.20, 0.14, 0.12, 1.0), rough=0.80)

    # Heavy masonry gate archway
    make_box("GatePillarF", (0.65, 0.65, 4.4), loc=(0, -1.35, 2.1), mat=m_brick, bevel=0.03)
    make_box("GatePillarB", (0.65, 0.65, 4.4), loc=(0, 1.35, 2.1), mat=m_brick, bevel=0.03)
    make_box("GateLintel", (0.75, 3.5, 0.85), loc=(0, 0, 4.2), mat=m_brick, bevel=0.03)

    # Movable Portcullis Bars sub-node (animated upward in Godot when cranked!)
    port = bpy.data.objects.new("GateBars", None)
    port.location = (0, 0, 0)
    bpy.context.collection.objects.link(port)
    for gy in [-0.95, -0.48, 0.0, 0.48, 0.95]:
        bar = make_cyl(f"PortBar_{gy}", 0.055, 0.055, 3.6, segs=8, loc=(0, gy, 1.8), mat=m_iron)
        bar.parent = port
    for gz in [0.5, 1.8, 3.1]:
        cross = make_box(f"PortCross_{gz}", (0.12, 2.35, 0.12), loc=(0, 0, gz), mat=m_iron, bevel=0.015)
        cross.parent = port

    # Crank Wheel Pedestal positioned right in front of the gate (X = -1.6)
    make_box("CrankBox", (0.48, 0.48, 0.92), loc=(-1.65, -0.55, 0.46), mat=m_iron, bevel=0.025)
    wheel = bpy.data.objects.new("CrankWheel", None)
    wheel.location = (-1.65, -0.82, 0.68)
    bpy.context.collection.objects.link(wheel)
    for k in range(4):
        a = k * (math.tau / 4.0)
        sp = make_box(f"WheelSpoke_{k}", (0.78, 0.06, 0.06), loc=(0, 0, 0), rot=(0, a, 0), mat=m_iron, bevel=0.01)
        sp.parent = wheel
    rim = make_cyl("WheelHub", 0.12, 0.12, 0.16, segs=12, loc=(0, 0, 0), rot=(math.radians(90), 0, 0), mat=m_iron)
    rim.parent = wheel

    export_glb("sluice_gate.glb")


# ---------------------------------------------------------------------------
# 6. THROWABLE DISTRACTOR TIN CAN
# ---------------------------------------------------------------------------
def build_tin_can():
    clear_scene()
    m_iron = make_mat("mat_rusted_iron", (0.28, 0.25, 0.22, 1.0), rough=0.38, metal=0.86)
    make_cyl("CanBody", 0.09, 0.09, 0.22, segs=14, loc=(0, 0, 0.11), mat=m_iron, bevel=0.008)
    export_glb("tin_can.glb")


if __name__ == "__main__":
    build_the_matron()
    build_furnace_stove()
    build_kitchen_table()
    build_cellar_arch_bay()
    build_sluice_gate()
    build_tin_can()
    print("All 6 Phase 3 Chapter 1 hero GLB assets generated!")
