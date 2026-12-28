"""
UNBOUND — Headless Blender 4.2 Procedural Asset Pipeline (Phase 1)
Generates beveled, crooked, stylized 3D .glb assets (zero plain boxes!)
matching our Phase 0 Concept Art & Scale Standards.

Run:
  blender --background --python tools/blender/gen_phase1_assets.py
"""
import os
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

OUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "game", "assets", "models"))
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_or_create_mat(name: str, base_color=(0.3, 0.3, 0.3, 1.0), roughness=0.7, metallic=0.0, emission=(0, 0, 0, 1), emission_strength=0.0):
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


def smart_uv_and_smooth(obj, bevel_width=0.0, bevel_segs=2, shade_smooth=True, jitter=0.0, seed=42):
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

    # Box-projected UVs cleanly without requiring interactive viewport context
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * 0.5, co.y * 0.5
            elif ax >= ay and ax >= az:
                u, v = co.y * 0.5, co.z * 0.5
            else:
                u, v = co.x * 0.5, co.z * 0.5
            loop[uv_layer].uv = (u, v)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def make_box(name, size, location=(0, 0, 0), rotation=(0, 0, 0), mat=None, bevel=0.02, jitter=0.0, seed=1):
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
    smart_uv_and_smooth(obj, bevel_width=bevel, bevel_segs=2, shade_smooth=True, jitter=jitter, seed=seed)
    return obj


def make_cylinder(name, radius1, radius2, depth, segs=14, location=(0, 0, 0), rotation=(0, 0, 0), mat=None, bevel=0.01):
    mesh = bpy.data.meshes.new(name + "_mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=radius1,
        radius2=radius2,
        depth=depth,
    )
    bm.to_mesh(mesh)
    bm.free()
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    if mat:
        assign_mat(obj, mat)
    smart_uv_and_smooth(obj, bevel_width=bevel, bevel_segs=2, shade_smooth=True)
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
# 1. SQUAD KID (0.85m stylized miniature hooded child + glowing eyes + lantern)
#    Clean articulated hierarchy for smooth procedural animation in Godot!
# ---------------------------------------------------------------------------
def build_squad_kid():
    clear_scene()
    m_cloak = get_or_create_mat("mat_cloak", (0.95, 0.72, 0.02, 1.0), roughness=0.58)
    m_skin = get_or_create_mat("mat_skin", (0.28, 0.22, 0.20, 1.0), roughness=0.78)
    m_void = get_or_create_mat("mat_void_face", (0.01, 0.01, 0.015, 1.0), roughness=0.95)
    m_eye = get_or_create_mat("mat_eye_glow", (1.0, 1.0, 1.0, 1.0), roughness=0.1, emission=(1.0, 0.98, 0.94, 1.0), emission_strength=6.0)
    m_iron = get_or_create_mat("mat_rusted_iron", (0.16, 0.14, 0.13, 1.0), roughness=0.45, metallic=0.8)
    m_glow = get_or_create_mat("mat_lantern_glow", (1.0, 0.65, 0.18, 1.0), roughness=0.15, emission=(1.0, 0.65, 0.18, 1.0), emission_strength=8.0)

    root = bpy.data.objects.new("SquadKid", None)
    bpy.context.collection.objects.link(root)

    body_pivot = bpy.data.objects.new("BodyPivot", None)
    body_pivot.location = (0, 0, 0.24)
    body_pivot.parent = root
    bpy.context.collection.objects.link(body_pivot)

    # Flared sculpted raincoat body (Z up in Blender -> Y up in Godot!)
    # Note: In Blender, -Y is forward (which maps to +Z or -Z; we'll face +X in 2.5D side scroller by rotating in Godot!)
    # Let's build character facing +X? Better: standard glTF forward = +Y (maps to -Z in Godot) or -Y (maps to +Z in Godot).
    # In Blender export_yup=True: Blender (X, Y, Z) -> Godot (X, Z, -Y). So Blender -Y -> Godot +Z (towards camera), Blender +X -> Godot +X (right).
    # Let's build character facing -Y (so facing +Z forward in local space; Godot rotates VisualRoot.rotation.y toward movement!).
    cloak = make_cylinder("CloakTorso", 0.165, 0.088, 0.36, segs=18, location=(0, 0, 0.18), mat=m_cloak, bevel=0.012)
    # Add gentle raincoat hem drape folds
    for v in cloak.data.vertices:
        if v.co.z < -0.05:
            ang = math.atan2(v.co.y, v.co.x)
            fold = 1.0 + 0.08 * math.sin(ang * 5.0)
            v.co.x *= fold
            v.co.y *= fold
            v.co.z += 0.012 * math.cos(ang * 4.0)
    cloak.data.update()
    cloak.parent = body_pivot

    # Coat toggles / buttons on front (-Y side)
    for idx, bz in enumerate([0.14, 0.22, 0.29]):
        btn = make_box(f"CoatToggle_{idx}", (0.045, 0.016, 0.014), location=(0, -0.132 + idx * 0.016, bz), mat=m_iron, bevel=0.004)
        btn.parent = body_pivot

    # Head Pivot & Iconic Pointed Hood
    head_pivot = bpy.data.objects.new("HeadPivot", None)
    head_pivot.location = (0, 0, 0.37)
    head_pivot.parent = body_pivot
    bpy.context.collection.objects.link(head_pivot)

    # Oversized pointed hood crafted via bmesh cone/dome deformation
    hood_mesh = bpy.data.meshes.new("Hood_mesh")
    hood = bpy.data.objects.new("Hood", hood_mesh)
    bpy.context.collection.objects.link(hood)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=0.148)
    for v in bm.verts:
        # Sculpt pointed raincoat hood tip upward & slightly backward (+Y)
        if v.co.z > 0.04:
            t = (v.co.z - 0.04) / 0.11
            v.co.z += 0.105 * (t ** 1.45)
            v.co.y += 0.045 * (t ** 1.3)
            v.co.x *= (1.0 - 0.32 * t)
        # Flatten & recess front opening (-Y) into a deep overhanging hood cowl
        if v.co.y < -0.075 and v.co.z < 0.09 and v.co.z > -0.10:
            v.co.y = -0.155
            v.co.x *= 1.08
        # Slight flared collar rim at bottom
        if v.co.z < -0.07:
            v.co.x *= 1.12
            v.co.y *= 1.12
    bm.to_mesh(hood_mesh)
    bm.free()
    hood.location = (0, 0.01, 0.12)
    assign_mat(hood, m_cloak)
    smart_uv_and_smooth(hood, shade_smooth=True)
    hood.parent = head_pivot

    # Pure pitch-black shadow face sphere recessed cleanly inside hood opening
    face_void = make_sphere("FaceVoid", 0.118, segs=16, rings=12, scale=(0.94, 0.96, 1.02), location=(0, -0.032, 0.11), mat=m_void)
    face_void.parent = head_pivot

    # Iconic glowing Limbo pinprick white eyes!
    eye_l = make_sphere("EyeL", 0.0135, segs=10, rings=8, scale=(1.0, 0.7, 1.15), location=(-0.038, -0.143, 0.112), mat=m_eye)
    eye_r = make_sphere("EyeR", 0.0135, segs=10, rings=8, scale=(1.0, 0.7, 1.15), location=(0.038, -0.143, 0.112), mat=m_eye)
    eye_l.parent = head_pivot
    eye_r.parent = head_pivot

    # Articulated Legs (hanging from root hip height 0.25m down to floor 0.0m)
    for side, sx in [("LeftLeg", -0.052), ("RightLeg", 0.052)]:
        leg_piv = bpy.data.objects.new(side, None)
        leg_piv.location = (sx, 0, 0.24)
        leg_piv.parent = root
        bpy.context.collection.objects.link(leg_piv)
        shin = make_cylinder(side + "_Mesh", 0.022, 0.028, 0.22, segs=10, location=(0, 0, -0.11), mat=m_skin, bevel=0.004)
        shin.parent = leg_piv
        foot = make_box(side + "_Foot", (0.044, 0.088, 0.032), location=(0, -0.022, -0.224), mat=m_skin, bevel=0.012)
        foot.parent = leg_piv

    # Articulated Arms (Left free, Right holds dangling storm lantern)
    for side, sx in [("LeftArm", -0.125), ("RightArm", 0.125)]:
        arm_piv = bpy.data.objects.new(side, None)
        arm_piv.location = (sx, -0.01, 0.31)
        arm_piv.parent = body_pivot
        bpy.context.collection.objects.link(arm_piv)
        sleeve = make_cylinder(side + "_Sleeve", 0.034, 0.028, 0.21, segs=10, location=(0, 0, -0.10), mat=m_cloak, bevel=0.005)
        sleeve.parent = arm_piv
        hand = make_sphere(side + "_Hand", 0.024, segs=10, rings=8, location=(0, -0.005, -0.22), mat=m_skin)
        hand.parent = arm_piv

        if side == "RightArm":
            lantern_piv = bpy.data.objects.new("LanternPivot", None)
            lantern_piv.location = (0.0, -0.02, -0.23)
            lantern_piv.parent = arm_piv
            bpy.context.collection.objects.link(lantern_piv)
            # Brass storm lantern cage + HDR emissive core
            cap = make_cylinder("LanternCap", 0.048, 0.022, 0.035, segs=10, location=(0, 0, -0.045), mat=m_iron, bevel=0.003)
            cap.parent = lantern_piv
            base = make_cylinder("LanternBase", 0.046, 0.042, 0.032, segs=10, location=(0, 0, -0.155), mat=m_iron, bevel=0.003)
            base.parent = lantern_piv
            core = make_cylinder("LanternCore", 0.032, 0.034, 0.088, segs=10, location=(0, 0, -0.10), mat=m_glow, bevel=0.004)
            core.parent = lantern_piv
            for k in range(3):
                ang = k * (math.tau / 3.0)
                strut = make_cylinder(f"LanternStrut_{k}", 0.005, 0.005, 0.105, segs=6,
                                      location=(math.cos(ang) * 0.04, math.sin(ang) * 0.04, -0.10), mat=m_iron, bevel=0.0)
                strut.parent = lantern_piv

    export_glb("squad_kid.glb")


# ---------------------------------------------------------------------------
# 2. ROOFTOP BAY (6m x 4.2m rain-soaked Victorian slate deck + parapet + gutter)
# ---------------------------------------------------------------------------
def build_rooftop_bay():
    clear_scene()
    m_slate = get_or_create_mat("mat_wet_slate", (0.12, 0.16, 0.21, 1.0), roughness=0.35)
    m_brick = get_or_create_mat("mat_cellar_brick", (0.22, 0.14, 0.12, 1.0), roughness=0.78)
    m_iron = get_or_create_mat("mat_rusted_iron", (0.16, 0.15, 0.15, 1.0), roughness=0.45, metallic=0.8)

    # Main solid roof deck (top face exactly at Z=0.0!)
    make_box("RoofDeck", (6.0, 4.2, 0.45), location=(0, 0, -0.225), mat=m_slate, bevel=0.035, jitter=0.006, seed=10)

    # Raised beveled slate stone coping stones along front foreground edge (-Y)
    rng = random.Random(11)
    for i in range(6):
        cx = -2.5 + i * 1.0
        tilt = rng.uniform(-0.025, 0.025)
        make_box(f"CopingStone_{i}", (0.94, 0.42, 0.16),
                 location=(cx, -1.96, 0.02 + rng.uniform(-0.01, 0.015)),
                 rotation=(rng.uniform(-0.02, 0.02), tilt, rng.uniform(-0.02, 0.02)),
                 mat=m_brick, bevel=0.025, jitter=0.008, seed=20 + i)

    # Slanted decorative attic roof eaves along back edge (+Y) for silhouette layering
    make_box("BackEaveSlope", (6.08, 1.65, 0.26), location=(0, 2.35, 0.48),
             rotation=(math.radians(-26.0), 0, 0), mat=m_slate, bevel=0.03, jitter=0.008, seed=30)
    make_box("BackWallDrop", (6.0, 0.45, 2.6), location=(0, 2.15, -1.35), mat=m_brick, bevel=0.03)

    # Crooked foreground rain gutter + support brackets + bent downspout
    make_cylinder("FrontGutter", 0.085, 0.085, 6.04, segs=12,
                  location=(0, -2.26, -0.06), rotation=(0, math.radians(90.5), 0), mat=m_iron, bevel=0.005)
    for bx in [-2.2, 0.0, 2.2]:
        make_box(f"GutterBracket_{bx}", (0.07, 0.24, 0.06), location=(bx, -2.14, -0.10), mat=m_iron, bevel=0.008)
    make_cylinder("Downspout", 0.06, 0.06, 2.6, segs=10,
                  location=(-2.65, -2.28, -1.38), rotation=(0.04, 0.02, 0), mat=m_iron, bevel=0.005)

    # Low stone chimney curb & uneven layered shingle accents on playable lane
    for i in range(5):
        sx = -2.2 + i * 1.15
        sy = rng.uniform(-0.9, 1.0)
        make_box(f"SlatePatch_{i}", (0.85, 0.65, 0.035),
                 location=(sx, sy, 0.012), rotation=(0, rng.uniform(-0.015, 0.015), rng.uniform(-0.04, 0.04)),
                 mat=m_slate, bevel=0.01)

    export_glb("rooftop_bay.glb")


# ---------------------------------------------------------------------------
# 3. BRICK CHIMNEY & OPEN SKYLIGHT VENT (Landmark climb/boost prop)
# ---------------------------------------------------------------------------
def build_chimney_vent():
    clear_scene()
    m_brick = get_or_create_mat("mat_cellar_brick", (0.24, 0.14, 0.12, 1.0), roughness=0.76)
    m_iron = get_or_create_mat("mat_rusted_iron", (0.16, 0.15, 0.15, 1.0), roughness=0.42, metallic=0.82)
    m_glass = get_or_create_mat("mat_backlit_cloth", (0.55, 0.68, 0.78, 1.0), roughness=0.25)

    # Slightly crooked Victorian chimney base (1.7m tall -> climbable with crate or boost!)
    make_box("ChimneyBody", (1.45, 1.25, 1.65), location=(0, 0, 0.825), rotation=(0.015, -0.022, 0),
             mat=m_brick, bevel=0.035, jitter=0.012, seed=40)
    # Corbeled stepped brick crown
    make_box("ChimneyCrown1", (1.62, 1.40, 0.16), location=(0, 0, 1.68), rotation=(0.01, -0.02, 0),
             mat=m_brick, bevel=0.025, jitter=0.008, seed=41)
    make_box("ChimneyCrown2", (1.72, 1.48, 0.14), location=(0, 0, 1.82), rotation=(0.01, -0.015, 0),
             mat=m_brick, bevel=0.025, jitter=0.008, seed=42)

    # Iron skylight hatch propped open at 38 degrees!
    hatch_frame = make_box("SkylightFrame", (1.18, 0.96, 0.08),
                           location=(-0.18, 0, 2.25), rotation=(0, math.radians(-38.0), 0),
                           mat=m_iron, bevel=0.015)
    make_box("SkylightPane", (1.02, 0.82, 0.03),
             location=(-0.18, 0, 2.25), rotation=(0, math.radians(-38.0), 0),
             mat=m_glass, bevel=0.005)
    # Twin clay chimney pots behind hatch
    for px in [-0.42, 0.42]:
        make_cylinder(f"ChimneyPot_{px}", 0.16, 0.13, 0.55, segs=12,
                      location=(px, 0.35, 2.15), rotation=(0.04, -0.03, 0), mat=m_brick, bevel=0.015)

    export_glb("chimney_vent.glb")


# ---------------------------------------------------------------------------
# 4. GIANT ORPHANAGE FOUR-POSTER BED (4.2m wide, 1.25m under-bed crouch space!)
# ---------------------------------------------------------------------------
def build_giant_bed():
    clear_scene()
    m_wood = get_or_create_mat("mat_worn_wood", (0.24, 0.16, 0.11, 1.0), roughness=0.72)
    m_cloth = get_or_create_mat("mat_backlit_cloth", (0.70, 0.69, 0.62, 1.0), roughness=0.88)

    # Four towering crooked wooden corner posts
    posts = [(-1.95, -0.95), (1.95, -0.95), (-1.95, 0.95), (1.95, 0.95)]
    rng = random.Random(55)
    for idx, (px, py) in enumerate(posts):
        make_box(f"BedPost_{idx}", (0.22, 0.22, 3.25),
                 location=(px, py, 1.625),
                 rotation=(rng.uniform(-0.025, 0.025), rng.uniform(-0.025, 0.025), 0),
                 mat=m_wood, bevel=0.025, jitter=0.008, seed=60 + idx)
        # Carved wooden finial knobs on top
        make_sphere(f"BedFinial_{idx}", 0.145, segs=12, rings=8, scale=(1, 1, 1.25),
                    location=(px, py, 3.34), mat=m_wood)

    # Upper canopy rails (3.0m high)
    make_box("CanopyFront", (4.1, 0.14, 0.16), location=(0, -0.95, 3.05), rotation=(0, 0.012, 0), mat=m_wood, bevel=0.02)
    make_box("CanopyBack", (4.1, 0.14, 0.16), location=(0, 0.95, 3.05), rotation=(0, -0.01, 0), mat=m_wood, bevel=0.02)
    make_box("CanopyLeft", (0.14, 2.0, 0.16), location=(-1.95, 0, 3.05), mat=m_wood, bevel=0.02)
    make_box("CanopyRight", (0.14, 2.0, 0.16), location=(1.95, 0, 3.05), mat=m_wood, bevel=0.02)

    # Bed deck rails at Z=1.22m (giving comfortable 1.12m under-bed hiding space for 0.85m kids!)
    make_box("BedFrameDeck", (4.05, 1.98, 0.24), location=(0, 0, 1.24), mat=m_wood, bevel=0.025, jitter=0.006, seed=65)
    make_box("Headboard", (0.18, 1.94, 1.35), location=(-1.95, 0, 1.85), rotation=(0, 0.02, 0), mat=m_wood, bevel=0.03)
    make_box("Footboard", (0.18, 1.94, 0.85), location=(1.95, 0, 1.55), rotation=(0, -0.025, 0), mat=m_wood, bevel=0.03)

    # Rumpled overhanging mattress & oversized lumpy pillow
    mattress = make_box("Mattress", (3.72, 1.82, 0.34), location=(0, 0, 1.50), mat=m_cloth, bevel=0.08, jitter=0.025, seed=66)
    make_sphere("Pillow", 0.42, segs=14, rings=10, scale=(1.1, 1.7, 0.52), location=(-1.35, 0.05, 1.78), mat=m_cloth)

    # Backlit tattered bedsheet & canopy curtain drapes (showcase for lightweight SSS shader!)
    curtain_mesh = bpy.data.meshes.new("BacklitCurtain_mesh")
    curtain = bpy.data.objects.new("BacklitCurtain", curtain_mesh)
    bpy.context.collection.objects.link(curtain)
    bm = bmesh.new()
    # Create subdivided wavy hanging sheet panels on back & hanging canopy
    bmesh.ops.create_grid(bm, x_segments=16, y_segments=10, size=1.0)
    for v in bm.verts:
        x_norm = v.co.x  # -1..1
        y_norm = v.co.y  # -1..1
        wave = 0.09 * math.sin(x_norm * 7.0) * (1.0 - y_norm * 0.4)
        # Tattered ragged bottom edge
        rag = 0.0
        if y_norm < -0.7:
            rag = 0.16 * math.sin(x_norm * 13.0) * math.cos(x_norm * 5.0)
        v.co = Vector((x_norm * 1.88, 0.96 + wave, 1.95 + y_norm * 1.15 + rag))
    bm.to_mesh(curtain_mesh)
    bm.free()
    assign_mat(curtain, m_cloth)
    smart_uv_and_smooth(curtain, shade_smooth=True)

    # Front overhanging tattered sheet skirt (partially framing kids hiding under bed!)
    skirt_mesh = bpy.data.meshes.new("SheetSkirt_mesh")
    skirt = bpy.data.objects.new("SheetSkirt", skirt_mesh)
    bpy.context.collection.objects.link(skirt)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=14, y_segments=6, size=1.0)
    for v in bm.verts:
        x_norm = v.co.x
        y_norm = v.co.y
        # Wide open arch gap in center so kids hiding under bed are 100% readable!
        arch_lift = 0.58 * math.exp(-((x_norm * 1.45) ** 2)) if y_norm < 0.35 else 0.0
        wave = 0.05 * math.cos(x_norm * 9.0)
        v.co = Vector((x_norm * 1.82, -0.96 + wave, 1.06 + y_norm * 0.32 + arch_lift))
    bm.to_mesh(skirt_mesh)
    bm.free()
    assign_mat(skirt, m_cloth)
    smart_uv_and_smooth(skirt, shade_smooth=True)

    export_glb("giant_bed.glb")


# ---------------------------------------------------------------------------
# 5. PUSHABLE BEVELED WOODEN CRATE (0.92m cube with iron brackets)
# ---------------------------------------------------------------------------
def build_wooden_crate():
    clear_scene()
    m_wood = get_or_create_mat("mat_worn_wood", (0.28, 0.18, 0.12, 1.0), roughness=0.72)
    m_iron = get_or_create_mat("mat_rusted_iron", (0.16, 0.15, 0.15, 1.0), roughness=0.45, metallic=0.82)

    s = 0.90
    make_box("CrateCore", (s - 0.08, s - 0.08, s - 0.08), location=(0, 0, s * 0.5), mat=m_wood, bevel=0.015)
    # Raised outer perimeter frame rails & diagonal braces on front/back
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


# ---------------------------------------------------------------------------
# 6. DISTANT MONOLITHIC SIGNAL TOWER (28m silhouette + glowing beacon cupola)
# ---------------------------------------------------------------------------
def build_signal_tower():
    clear_scene()
    m_tower = get_or_create_mat("mat_wet_slate", (0.06, 0.08, 0.11, 1.0), roughness=0.6)
    m_iron = get_or_create_mat("mat_rusted_iron", (0.09, 0.10, 0.12, 1.0), roughness=0.5, metallic=0.7)
    m_beacon = get_or_create_mat("mat_beacon_glow", (0.75, 0.96, 1.0, 1.0), roughness=0.1,
                                 emission=(0.65, 0.95, 1.0, 1.0), emission_strength=14.0)

    # Tapered brutalist dark lighthouse shaft
    make_cylinder("TowerBase", 3.4, 2.3, 14.0, segs=10, location=(0, 0, 7.0), mat=m_tower, bevel=0.08)
    make_cylinder("TowerUpper", 2.4, 1.65, 9.5, segs=10, location=(0, 0, 18.2), mat=m_tower, bevel=0.06)
    # Industrial cantilevered walkways & crane ribs
    make_box("GalleryDeck1", (6.2, 5.2, 0.55), location=(0, 0, 13.8), mat=m_iron, bevel=0.05)
    make_box("GalleryDeck2", (4.8, 4.4, 0.45), location=(0, 0, 22.8), mat=m_iron, bevel=0.05)
    # Piercing glowing lantern room cupola
    make_cylinder("BeaconCore", 1.15, 1.15, 2.1, segs=12, location=(0, 0, 24.1), mat=m_beacon, bevel=0.02)
    make_cylinder("BeaconRoof", 1.75, 0.25, 2.2, segs=10, location=(0, 0, 26.2), mat=m_iron, bevel=0.04)
    make_cylinder("Spire", 0.12, 0.03, 3.5, segs=8, location=(0, 0, 28.8), mat=m_iron, bevel=0.0)
    # Side antenna arms
    make_box("SideCrane", (4.2, 0.35, 0.35), location=(2.6, 0, 17.5), rotation=(0, -0.25, 0), mat=m_iron, bevel=0.03)
    make_box("SideAntenna", (3.2, 0.28, 0.28), location=(-2.2, 0, 20.2), rotation=(0, 0.18, 0), mat=m_iron, bevel=0.03)

    export_glb("signal_tower.glb")


# ---------------------------------------------------------------------------
# 7. COLOSSAL LIMBO IRON GEAR WHEEL (10m diameter, 14 beveled teeth)
# ---------------------------------------------------------------------------
def build_giant_gear():
    clear_scene()
    m_iron = get_or_create_mat("mat_rusted_iron", (0.10, 0.11, 0.12, 1.0), roughness=0.48, metallic=0.82)

    # Outer thick rim ring (built in X-Z plane so it faces camera along Y!)
    outer_r = 4.2
    inner_r = 3.25
    depth = 0.72
    segs = 28

    mesh = bpy.data.meshes.new("GearRim_mesh")
    rim = bpy.data.objects.new("GearRim", mesh)
    bpy.context.collection.objects.link(rim)
    bm = bmesh.new()
    ring_verts_f = []
    ring_verts_b = []
    for i in range(segs):
        a = i * (math.tau / segs)
        ca, sa = math.cos(a), math.sin(a)
        v_of = bm.verts.new((ca * outer_r, -depth * 0.5, sa * outer_r))
        v_if = bm.verts.new((ca * inner_r, -depth * 0.5, sa * inner_r))
        v_ob = bm.verts.new((ca * outer_r, depth * 0.5, sa * outer_r))
        v_ib = bm.verts.new((ca * inner_r, depth * 0.5, sa * inner_r))
        ring_verts_f.append((v_of, v_if))
        ring_verts_b.append((v_ob, v_ib))
    for i in range(segs):
        j = (i + 1) % segs
        of0, if0 = ring_verts_f[i]
        of1, if1 = ring_verts_f[j]
        ob0, ib0 = ring_verts_b[i]
        ob1, ib1 = ring_verts_b[j]
        bm.faces.new((of0, of1, if1, if0))
        bm.faces.new((ob1, ob0, ib0, ib1))
        bm.faces.new((of0, ob0, ob1, of1))
        bm.faces.new((if1, ib1, ib0, if0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    assign_mat(rim, m_iron)
    smart_uv_and_smooth(rim, bevel_width=0.04, bevel_segs=2)

    # 14 bold beveled trapezoidal gear teeth around perimeter
    num_teeth = 14
    for i in range(num_teeth):
        a = i * (math.tau / num_teeth)
        r_mid = outer_r + 0.42
        tooth = make_box(
            f"GearTooth_{i}",
            (0.92, depth * 0.94, 0.95),
            location=(math.cos(a) * r_mid, 0, math.sin(a) * r_mid),
            rotation=(0, -a + math.pi * 0.5, 0),
            mat=m_iron,
            bevel=0.045,
        )

    # 6 heavy industrial spokes + central axle hub
    for i in range(6):
        a = i * (math.tau / 6.0)
        make_box(f"GearSpoke_{i}", (0.48, depth * 0.65, inner_r * 2.04),
                 location=(0, 0, 0), rotation=(0, a, 0), mat=m_iron, bevel=0.03)
    make_cylinder("GearHub", 1.05, 1.05, depth * 1.35, segs=16,
                  location=(0, 0, 0), rotation=(math.radians(90.0), 0, 0), mat=m_iron, bevel=0.04)

    export_glb("giant_gear.glb")


# ---------------------------------------------------------------------------
# 8. DORMITORY CROOKED GOTHIC WINDOW WALL (Backdrop alcove for volumetric beams)
# ---------------------------------------------------------------------------
def build_dorm_arch_wall():
    clear_scene()
    m_wall = get_or_create_mat("mat_dorm_wallpaper", (0.18, 0.21, 0.17, 1.0), roughness=0.82)
    m_wood = get_or_create_mat("mat_worn_wood", (0.20, 0.13, 0.09, 1.0), roughness=0.72)

    # Wall flanking a tall recessed Gothic window opening (window from X=-0.95..0.95, Z=1.7..4.6)
    make_box("WallLeft", (2.05, 0.42, 5.4), location=(-1.975, 0, 2.7), mat=m_wall, bevel=0.025)
    make_box("WallRight", (2.05, 0.42, 5.4), location=(1.975, 0, 2.7), mat=m_wall, bevel=0.025)
    make_box("WallBelowWin", (1.95, 0.42, 1.75), location=(0, 0, 0.875), mat=m_wall, bevel=0.025)
    make_box("WallAboveWin", (1.95, 0.42, 0.85), location=(0, 0, 4.975), mat=m_wall, bevel=0.025)

    # Dark wainscoting trim & crooked window mullions
    make_box("Wainscoting", (6.02, 0.52, 0.95), location=(0, -0.04, 0.475), mat=m_wood, bevel=0.02)
    make_box("WindowSill", (2.18, 0.62, 0.14), location=(0, -0.06, 1.72), mat=m_wood, bevel=0.02)
    make_box("WindowTop", (2.18, 0.58, 0.16), location=(0, -0.04, 4.58), mat=m_wood, bevel=0.02)
    # Cross mullions casting real shadow bars inside the volumetric shaft!
    make_box("MullionV", (0.10, 0.16, 2.86), location=(0, 0, 3.15), rotation=(0, 0.02, 0), mat=m_wood, bevel=0.012)
    make_box("MullionH1", (1.92, 0.16, 0.10), location=(0, 0, 2.72), rotation=(0, -0.015, 0), mat=m_wood, bevel=0.012)
    make_box("MullionH2", (1.92, 0.16, 0.10), location=(0, 0, 3.68), rotation=(0, 0.015, 0), mat=m_wood, bevel=0.012)

    export_glb("dorm_arch_wall.glb")


if __name__ == "__main__":
    build_squad_kid()
    build_rooftop_bay()
    build_chimney_vent()
    build_giant_bed()
    build_wooden_crate()
    build_signal_tower()
    build_giant_gear()
    build_dorm_arch_wall()
    print("All 8 Phase 1 Blender 4.2 GLB assets generated successfully!")
