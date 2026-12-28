extends Node3D

# UNBOUND — FULL CHAPTER 1: THE DORMITORY OF STILL WATER (Zones 1A -> 1B -> 1C -> 1D)
# Continuous 2.5D Atmospheric Co-op Journey (X = -3 .. +64):
#   Zone 1A (-3..10)  : Stormy Slate Rooftops (Midnight clouds, Lighthouse, Mirror Puddle, Crate + Chimney)
#   Zone 1B (10..28)  : The Crooked Dormitory (2 Giant Beds to hide under, Tin Cans, THE MATRON Boss AI!)
#   Zone 1C (28..44)  : The Furnace Kitchen (Checkered tiles, Roaring Coal Furnace, Sparks/Steam, Prep Tables)
#   Zone 1D (44..64)  : The Flooded Cellar & Sluice Escape (Vaulted Arches, Mirror Water + Caustics,
#                       10m Rotating Limbo Gear Wheel, Co-op Iron Sluice Crank Escape!)

var _camera: DioramaCamera
var _hud: TouchHUD
var _lobby: LobbyOverlay
var _toast_label: Label
var _escape_panel: Control

var _matron: MatronBoss
var _giant_gear: Node3D
var _fan_blades: Array[Node3D] = []
var _cinema_mat: ShaderMaterial
var _thunder_light: DirectionalLight3D
var _sky_mat: ShaderMaterial
var _thunder_timer: float = 8.0
var _rain_particles: GPUParticles3D
var _dust_particles: GPUParticles3D
var _pushable_crate: RigidBody3D
var _crate_sync_timer: float = 0.0

var _squad_root: Node3D
var _spawned_members: Array[SquadMemberController] = []
var _active_checkpoint: Vector3 = Vector3(-1.1, 0.2, 0.15)


func _ready() -> void:
	_squad_root = Node3D.new()
	_squad_root.name = "SquadRoot"
	add_child(_squad_root)

	_setup_environment_and_lights()
	_build_zone_1a_rooftops()
	_build_zone_1b_dormitory()
	_build_zone_1c_furnace_kitchen()
	_build_zone_1d_flooded_cellar()
	_setup_camera_and_planar_waters()
	_setup_boss_and_interactive_props()
	_setup_particles_and_mist()
	_setup_ui_overlays()

	_spawn_title_preview()
	GraphicsManager.preset_changed.connect(_on_graphics_preset_changed)
	NetworkManager.squad_roster_changed.connect(_on_roster_changed_in_game)


func _setup_environment_and_lights() -> void:
	var world_env := WorldEnvironment.new()
	world_env.name = "WorldEnvironment"
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY

	var sky := Sky.new()
	_sky_mat = ShaderMaterial.new()
	_sky_mat.shader = preload("res://shaders/storm_sky.gdshader")
	_sky_mat.set_shader_parameter("beacon_direction", Vector3(-0.08, 0.24, -0.97).normalized())
	sky.sky_material = _sky_mat
	env.sky = sky

	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.96
	env.tonemap_white = 6.0

	env.glow_enabled = true
	env.glow_normalized = true
	env.glow_intensity = 0.85
	env.glow_strength = 1.12
	env.glow_bloom = 0.30
	env.glow_hdr_threshold = 1.05
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT

	env.fog_enabled = true
	env.fog_light_color = Color("#152331")
	env.fog_light_energy = 0.78
	env.fog_density = 0.028
	env.fog_aerial_perspective = 0.55
	env.fog_height = -0.8
	env.fog_height_density = 0.18

	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_color = Color("#19293A")
	env.ambient_light_energy = 0.25
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.14
	env.adjustment_saturation = 1.12

	world_env.environment = env
	add_child(world_env)
	GraphicsManager.register_world_environment(world_env)

	var moon := DirectionalLight3D.new()
	moon.name = "StormMoonLight"
	moon.light_color = Color("#87B2DC")
	moon.light_energy = 0.76
	moon.shadow_enabled = true
	moon.shadow_blur = 2.0
	moon.shadow_opacity = 0.90
	moon.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	moon.directional_shadow_max_distance = 24.0
	moon.rotation_degrees = Vector3(-44.0, -32.0, 0.0)
	add_child(moon)

	_thunder_light = DirectionalLight3D.new()
	_thunder_light.name = "ThunderFlashLight"
	_thunder_light.light_color = Color("#C8E6FF")
	_thunder_light.light_energy = 0.0
	_thunder_light.shadow_enabled = false
	_thunder_light.rotation_degrees = Vector3(-28.0, 22.0, 0.0)
	add_child(_thunder_light)


# ---------------------------------------------------------------------------
# ZONE 1A: STORMY SLATE ROOFTOPS (X = -3 .. +10)
# ---------------------------------------------------------------------------
func _build_zone_1a_rooftops() -> void:
	for i in range(2):
		_spawn_glb("res://assets/models/rooftop_bay.glb", Vector3(i * 6.0, 0.0, 0.0), Vector3.ZERO, Vector3.ONE, 0.24)
		_add_static_box_collider(Vector3(i * 6.0, -0.275, 0.0), Vector3(6.0, 0.55, 4.2))

	_add_static_box_collider(Vector3(-3.0, 2.2, 0.0), Vector3(0.6, 5.4, 4.4))
	_spawn_glb("res://assets/models/victorian_attic_house.glb", Vector3(-5.5, -0.35, -0.15), Vector3(0, 0.06, 0), Vector3(0.95, 0.95, 0.95), 0.25)

	# Midground roof backdrop cleanly behind playable Z lane (Z = -5.4 -> ZERO clipping!)
	_spawn_glb("res://assets/models/victorian_attic_house.glb", Vector3(5.6, -2.0, -5.4), Vector3(0, -0.04, 0), Vector3(0.95, 0.95, 0.95), 0.2)

	# Climbable Brick Chimney & Skylight Vent
	_spawn_glb("res://assets/models/chimney_vent.glb", Vector3(4.35, 0.0, -0.20), Vector3.ZERO, Vector3.ONE, 0.15)
	_add_static_box_collider(Vector3(4.35, 0.98, -0.20), Vector3(1.56, 1.96, 1.38))

	_add_wrought_iron_lantern(Vector3(-2.35, 0.0, -0.70), Color("#FF9C38"), 3.6)
	_add_wrought_iron_lantern(Vector3(6.2, 0.0, -0.55), Color("#FF8826"), 3.6)

	# Distant Misty City Silhouettes & Framed Signal Lighthouse
	_spawn_glb("res://assets/models/distant_city_row.glb", Vector3(2.0, -2.8, -11.0), Vector3.ZERO, Vector3(0.95, 0.95, 0.95), 0.1)
	_spawn_glb("res://assets/models/distant_city_row.glb", Vector3(7.5, -1.6, -18.5), Vector3(0, 0.06, 0), Vector3(1.25, 1.25, 1.25), 0.0)
	_spawn_glb("res://assets/models/signal_tower.glb", Vector3(-0.85, -4.6, -17.5), Vector3(0, 0.18, 0), Vector3(0.68, 0.68, 0.68), 0.1)

	var beacon_omni := OmniLight3D.new()
	beacon_omni.position = Vector3(-0.85, 5.85, -16.0)
	beacon_omni.light_color = Color("#7CEEFF")
	beacon_omni.light_energy = 11.0
	beacon_omni.omni_range = 26.0
	add_child(beacon_omni)

	_spawn_volumetric_shaft(Vector3(2.8, 5.9, -17.3), Vector3(0, 0, -86), 0.55, 2.6, 9.2, Color("#7CEBFF"), 0.44)
	_spawn_volumetric_shaft(Vector3(-4.5, 5.9, -17.3), Vector3(0, 0, 86), 0.55, 2.6, 9.2, Color("#7CEBFF"), 0.44)


# ---------------------------------------------------------------------------
# ZONE 1B: THE CROOKED DORMITORY (X = 10 .. 28) — Stealth & Giant Beds!
# ---------------------------------------------------------------------------
func _build_zone_1b_dormitory() -> void:
	# Solid masonry transition facade dividing Outdoor Rooftop (1A) from Indoor Dormitory (1B) with open doorway arch!
	_add_textured_wall(Vector3(9.1, 3.8, 0.0), Vector3(0.45, 2.8, 4.4), "cellar_brick", Color("#706460"), 0.20)
	_add_textured_wall(Vector3(9.1, 1.2, -1.65), Vector3(0.45, 2.4, 1.1), "cellar_brick", Color("#706460"), 0.20)

	# Three aged wooden dormitory floor bays + solid 4m lower foundation walls + Gothic peeling olive walls + ENCLOSED RAFTERS!
	for i in range(3):
		var bx: float = 12.0 + i * 6.0
		_add_textured_floor(Vector3(bx, -0.25, 0.0), Vector3(6.0, 0.5, 4.2), "worn_wood", Color("#9E9288"), 0.12)
		_add_foundation_apron(Vector3(bx, -2.3, 0.0), Vector3(6.02, 4.0, 4.2))
		_spawn_glb("res://assets/models/dorm_arch_wall.glb", Vector3(bx, 0.0, -2.1), Vector3.ZERO, Vector3.ONE, 0.0)
		_spawn_glb("res://assets/models/dorm_ceiling_rafters.glb", Vector3(bx, 0.0, 0.0), Vector3.ZERO, Vector3.ONE, 0.0)
		_add_static_box_collider(Vector3(bx, 2.7, -2.1), Vector3(6.0, 5.4, 0.45))
		_spawn_volumetric_shaft(Vector3(bx, 2.9, -0.7), Vector3(24.0, 0.0, -18.0), 1.25, 3.1, 6.2, Color("#7CB6E6"), 0.36)

	# Real Poly Haven CC0 Antique Tilted Wardrobes & Towering Chest of Drawers (matching the_matron_dormitory.jpg!)
	_spawn_cc0_prop("res://assets/models/ph_gothic_cabinet.glb", Vector3(17.4, 0.0, -1.65), Vector3(0.0, 0.18, -0.05), Vector3(0.88, 0.88, 0.88))
	_spawn_cc0_prop("res://assets/models/ph_vintage_drawer.glb", Vector3(19.6, 0.0, -1.55), Vector3(0.0, -0.14, 0.06), Vector3(0.85, 0.85, 0.85))
	_spawn_cc0_prop("res://assets/models/ph_gothic_cabinet.glb", Vector3(26.2, 0.0, -1.65), Vector3(0.0, -0.22, 0.04), Vector3(0.92, 0.92, 0.92))

	# Static ReflectionProbe for realistic bounced wood/wall sheen at 0 per-frame GPU cost!
	_add_zone_reflection_probe(Vector3(18.5, 2.2, 0.0), Vector3(19.0, 6.5, 6.0))

	# Two Giant Four-Poster Orphanage Beds (Safe crouch hiding tunnels against The Matron!)
	for bed_x in [14.2, 23.2]:
		_spawn_glb("res://assets/models/giant_bed.glb", Vector3(bed_x, 0.0, -0.45), Vector3.ZERO, Vector3.ONE, 0.0)
		_add_static_box_collider(Vector3(bed_x, 1.44, -0.45), Vector3(4.0, 0.48, 1.92))
		_add_static_box_collider(Vector3(bed_x - 1.95, 1.6, -1.40), Vector3(0.28, 3.2, 0.28))
		_add_static_box_collider(Vector3(bed_x + 1.95, 1.6, -1.40), Vector3(0.28, 3.2, 0.28))
		_add_static_box_collider(Vector3(bed_x - 1.95, 1.6, 0.50), Vector3(0.28, 3.2, 0.28))
		_add_static_box_collider(Vector3(bed_x + 1.95, 1.6, 0.50), Vector3(0.28, 3.2, 0.28))

		var back := SpotLight3D.new()
		back.position = Vector3(bed_x, 3.8, -3.5)
		back.look_at_from_position(back.position, Vector3(bed_x, 1.5, 0.2), Vector3.UP)
		back.light_color = Color("#7EAAD6")
		back.light_energy = 1.9
		back.spot_range = 11.0
		back.spot_angle = 42.0
		add_child(back)

	# Checkpoint Lantern entering the Dormitory
	_add_checkpoint(Vector3(10.2, 0.0, -0.65), "Zone 1B · The Crooked Dormitory")


# ---------------------------------------------------------------------------
# ZONE 1C: THE FURNACE KITCHEN (X = 28 .. 44) — Roaring Fire Bloom & Steam!
# ---------------------------------------------------------------------------
func _build_zone_1c_furnace_kitchen() -> void:
	for i in range(3):
		var kx: float = 30.0 + i * 5.6
		_add_textured_floor(Vector3(kx, -0.25, 0.0), Vector3(5.6, 0.5, 4.2), "kitchen_tile", Color.WHITE, 0.34)
		_add_foundation_apron(Vector3(kx, -2.3, 0.0), Vector3(5.62, 4.0, 4.2))
		_add_textured_wall(Vector3(kx, 2.7, -2.1), Vector3(5.6, 5.4, 0.4), "cellar_brick", Color("#8C7D76"), 0.15)
		_spawn_glb("res://assets/models/dorm_ceiling_rafters.glb", Vector3(kx, 0.15, 0.0), Vector3.ZERO, Vector3.ONE, 0.0)

	# TWO GIANT BACKLIT SPINNING CIRCULAR EXHAUST FANS high on the kitchen wall (straight out of Zone 1C Concept Art!)
	for fx in [30.6, 37.2]:
		var fan := _spawn_glb("res://assets/models/kitchen_exhaust_fan.glb", Vector3(fx, 4.05, -1.88), Vector3.ZERO, Vector3(0.92, 0.92, 0.92), 0.1)
		var blades := fan.find_child("FanBlades", true, false) as Node3D
		if blades:
			_fan_blades.append(blades)
		_spawn_volumetric_shaft(Vector3(fx, 2.6, -0.55), Vector3(28.0, 0.0, 0.0), 0.85, 2.5, 5.2, Color("#8CC8F2"), 0.44)

	# Real Poly Haven CC0 Enamel Pots & Aged Wooden Buckets for Kitchen storytelling clutter!
	_spawn_cc0_prop("res://assets/models/ph_enamel_pot.glb", Vector3(30.4, 1.45, -0.25), Vector3(0, 0.4, 0), Vector3(0.95, 0.95, 0.95))
	_spawn_cc0_prop("res://assets/models/ph_wooden_bucket.glb", Vector3(36.2, 0.0, -1.2), Vector3(0, 0.2, 0), Vector3(0.95, 0.95, 0.95))
	_add_zone_reflection_probe(Vector3(35.5, 2.2, 0.0), Vector3(17.5, 6.5, 6.0))

	# Colossal Cast-Iron Coal Furnace Stove pouring rich fiery orange ACES bloom!
	_spawn_glb("res://assets/models/furnace_stove.glb", Vector3(33.5, 0.0, -1.15), Vector3.ZERO, Vector3.ONE, 0.1)
	_add_static_box_collider(Vector3(33.5, 1.05, -1.15), Vector3(4.2, 2.1, 1.9))

	var furnace_light := OmniLight3D.new()
	furnace_light.position = Vector3(33.5, 1.15, 0.35)
	furnace_light.light_color = Color("#FF6A1A")
	furnace_light.light_energy = 6.8
	furnace_light.omni_range = 10.5
	furnace_light.omni_attenuation = 1.45
	add_child(furnace_light)

	# Rising Glowing Furnace Embers & Boiling Cauldron Steam
	_spawn_ember_sparks(Vector3(33.5, 0.9, -0.1))

	# Two Oversized Real Poly Haven CC0 Timber Butcher Tables (open crouch hide tunnel underneath!)
	for tx in [29.4, 39.2]:
		var tbl_path := "res://assets/models/ph_wooden_table.glb" if ResourceLoader.exists("res://assets/models/ph_wooden_table.glb") else "res://assets/models/kitchen_table.glb"
		if tbl_path.contains("ph_"):
			_spawn_cc0_prop(tbl_path, Vector3(tx, 0.0, -0.25), Vector3.ZERO, Vector3(1.12, 1.05, 1.05))
		else:
			_spawn_glb(tbl_path, Vector3(tx, 0.0, -0.25), Vector3.ZERO, Vector3.ONE, 0.1)
		_add_static_box_collider(Vector3(tx, 1.38, -0.25), Vector3(3.4, 0.26, 1.75))

	_add_checkpoint(Vector3(27.8, 0.0, -0.65), "Zone 1C · The Furnace Kitchen")


# ---------------------------------------------------------------------------
# ZONE 1D: THE FLOODED CELLAR & SLUICE ESCAPE (X = 44 .. 64)
# ---------------------------------------------------------------------------
func _build_zone_1d_flooded_cellar() -> void:
	for i in range(4):
		var cx: float = 47.0 + i * 6.0
		_spawn_glb("res://assets/models/cellar_arch_bay.glb", Vector3(cx, 0.0, 0.0), Vector3.ZERO, Vector3.ONE, 0.42)
		_add_foundation_apron(Vector3(cx, -2.6, 0.0), Vector3(6.02, 4.0, 4.4))
		# Walkable wooden catwalk & flooded shallow floor collider (at Y = 0.02!)
		_add_static_box_collider(Vector3(cx, -0.25, 0.0), Vector3(6.0, 0.5, 4.2))
		_add_static_box_collider(Vector3(cx, 2.6, -2.15), Vector3(6.0, 5.6, 0.5))
		# Overhead iron ceiling grate volumetric light shaft!
		_spawn_volumetric_shaft(Vector3(cx, 2.9, -0.2), Vector3(8.0, 0.0, -6.0), 0.95, 2.1, 5.8, Color("#73B4DC"), 0.42)

	# Colossal 10m Slowly Rotating Limbo Iron Gear Wheel half-submerged in mirror cellar water!
	_giant_gear = _spawn_glb("res://assets/models/giant_gear.glb", Vector3(54.2, 0.4, -1.55), Vector3(0, 0.04, 0), Vector3(1.15, 1.15, 1.15), 0.35)
	_giant_gear.name = "ColossalCellarGear"

	# Warm cellar iron lantern illuminating the giant gear & sluice crank
	_add_wrought_iron_lantern(Vector3(57.2, 0.05, -0.75), Color("#FF9028"), 4.2)
	_add_checkpoint(Vector3(44.5, 0.05, -0.65), "Zone 1D · The Flooded Cellar")

	# Co-op Sluice Gate & Crank Wheel Escape Finale at X = 60.5!
	var sluice := SluiceGatePuzzle.new()
	sluice.name = "SluiceGateFinale"
	sluice.position = Vector3(60.5, 0.0, 0.0)
	sluice.gate_opened.connect(func(): _show_toast("THE SLUICE GATE IS OPEN — ESCAPE THROUGH THE ARCH!"))
	sluice.chapter_escaped.connect(_on_chapter_escaped)
	add_child(sluice)

	# Solid far-right exit backstop beyond escape trigger
	_add_static_box_collider(Vector3(64.5, 2.0, 0.0), Vector3(0.8, 5.0, 4.4))


func _setup_camera_and_planar_waters() -> void:
	_camera = DioramaCamera.new()
	_camera.name = "DioramaCamera"
	_camera.fov = 40.0
	_camera.min_x = -1.6
	_camera.max_x = 62.5
	_camera.current = true
	_camera.position = Vector3(0.0, 2.35, 8.2)
	add_child(_camera)

	# 1. Zone 1A Rooftop Rain Mirror Puddle
	var rooftop_puddle := PlanarWaterRig.new()
	rooftop_puddle.name = "RooftopMirrorPuddle"
	rooftop_puddle.main_camera = _camera
	rooftop_puddle.water_size = Vector2(5.4, 2.3)
	rooftop_puddle.feather_edges = true
	rooftop_puddle.position = Vector3(0.2, 0.022, 0.12)
	add_child(rooftop_puddle)

	# 2. Zone 1D Continuous Flooded Cellar Mirror Water + Shimmering Caustics!
	var cellar_water := PlanarWaterRig.new()
	cellar_water.name = "FloodedCellarWater"
	cellar_water.main_camera = _camera
	cellar_water.water_size = Vector2(21.0, 4.2)
	cellar_water.feather_edges = false
	cellar_water.position = Vector3(54.5, 0.032, 0.05)
	add_child(cellar_water)


func _setup_boss_and_interactive_props() -> void:
	# Pushable wooden crate on Zone 1A Rooftop
	_pushable_crate = RigidBody3D.new()
	_pushable_crate.name = "PushableCrate"
	_pushable_crate.add_to_group("pushable")
	_pushable_crate.collision_layer = 4
	_pushable_crate.collision_mask = 1 | 2 | 4
	_pushable_crate.mass = 24.0
	_pushable_crate.axis_lock_angular_x = true
	_pushable_crate.axis_lock_angular_y = true
	_pushable_crate.axis_lock_angular_z = true
	_pushable_crate.axis_lock_linear_z = true
	_pushable_crate.position = Vector3(2.45, 0.48, -0.20)
	var ccol := CollisionShape3D.new()
	var cbox := BoxShape3D.new()
	cbox.size = Vector3(0.90, 0.90, 0.90)
	ccol.shape = cbox
	_pushable_crate.add_child(ccol)
	var crate_glb := "res://assets/models/ph_wooden_crate.glb" if ResourceLoader.exists("res://assets/models/ph_wooden_crate.glb") else "res://assets/models/wooden_crate.glb"
	var cmesh: Node3D
	if crate_glb.contains("ph_"):
		cmesh = _spawn_cc0_prop(crate_glb, Vector3(0, -0.45, 0), Vector3.ZERO, Vector3.ONE)
	else:
		cmesh = _spawn_glb(crate_glb, Vector3(0, -0.45, 0), Vector3.ZERO, Vector3.ONE, 0.12)
	cmesh.reparent(_pushable_crate, false)
	add_child(_pushable_crate)

	# Throwable Distractor Tin Cans placed strategically across Dormitory & Kitchen!
	for can_x in [11.4, 18.8, 28.6, 36.4]:
		var can := DistractorCan.new()
		can.position = Vector3(can_x, 0.18, 0.35)
		add_child(can)

	# THE MATRON — Patrolling Boss strictly inside Dormitory (1B) & Furnace Kitchen (1C) (never pokes onto rooftop!)
	_matron = MatronBoss.new()
	_matron.name = "TheMatronBoss"
	_matron.position = Vector3(22.5, 0.0, -0.35)
	_matron.patrol_min_x = 15.8
	_matron.patrol_max_x = 38.2
	_matron.player_caught.connect(_on_player_caught)
	_matron.step_thud.connect(func(_p): _camera.add_trauma(0.18))
	add_child(_matron)


func _setup_particles_and_mist() -> void:
	_spawn_mist_sheet(Vector3(3.5, 0.8, -6.2), Vector2(28.0, 7.5), Color("#243A4E"), 0.36, 0.024, 3.0)
	_spawn_mist_sheet(Vector3(4.5, 2.4, -14.2), Vector2(36.0, 11.0), Color("#2E485E"), 0.40, -0.018, 2.4)
	_spawn_mist_sheet(Vector3(54.0, 1.5, -1.9), Vector2(22.0, 5.2), Color("#223848"), 0.28, 0.018, 2.8)

	# Zone 1A Rooftop Slanted Midnight Rain
	_rain_particles = GPUParticles3D.new()
	_rain_particles.name = "StormRainParticles"
	_rain_particles.layers = 1 << 2
	_rain_particles.position = Vector3(3.2, 8.8, 0.4)
	_rain_particles.amount = 460
	_rain_particles.lifetime = 0.78
	_rain_particles.visibility_aabb = AABB(Vector3(-12, -12, -8), Vector3(24, 16, 16))
	var rproc := ParticleProcessMaterial.new()
	rproc.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	rproc.emission_box_extents = Vector3(8.5, 0.6, 5.0)
	rproc.direction = Vector3(-0.24, -1.0, 0.0).normalized()
	rproc.spread = 2.0
	rproc.initial_velocity_min = 16.0
	rproc.initial_velocity_max = 21.0
	rproc.gravity = Vector3(-1.4, -8.5, 0.0)
	_rain_particles.process_material = rproc
	var rmesh := QuadMesh.new()
	rmesh.size = Vector2(0.022, 0.92)
	var rmat := ShaderMaterial.new()
	rmat.shader = preload("res://shaders/rain_streak.gdshader")
	rmat.set_shader_parameter("opacity", 0.24)
	rmat.set_shader_parameter("wind_slant", -0.23)
	rmesh.material = rmat
	_rain_particles.draw_pass_1 = rmesh
	add_child(_rain_particles)

	# Dormitory Floating Dust Motes
	_dust_particles = GPUParticles3D.new()
	_dust_particles.name = "DormDustMotes"
	_dust_particles.layers = 1 << 2
	_dust_particles.position = Vector3(18.5, 2.2, -0.2)
	_dust_particles.amount = 130
	_dust_particles.lifetime = 4.8
	_dust_particles.visibility_aabb = AABB(Vector3(-12, -3, -3), Vector3(24, 6, 6))
	var dproc := ParticleProcessMaterial.new()
	dproc.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	dproc.emission_box_extents = Vector3(9.0, 2.2, 1.8)
	dproc.direction = Vector3(0.2, 0.3, 0.0)
	dproc.spread = 180.0
	dproc.initial_velocity_min = 0.05
	dproc.initial_velocity_max = 0.16
	dproc.gravity = Vector3(0.0, 0.02, 0.0)
	_dust_particles.process_material = dproc
	var dmesh := QuadMesh.new()
	dmesh.size = Vector2(0.085, 0.085)
	var dmat := ShaderMaterial.new()
	dmat.shader = preload("res://shaders/soft_dust_mote.gdshader")
	dmesh.material = dmat
	_dust_particles.draw_pass_1 = dmesh
	add_child(_dust_particles)


func _spawn_ember_sparks(pos: Vector3) -> void:
	var sparks := GPUParticles3D.new()
	sparks.layers = 1 << 2
	sparks.position = pos
	sparks.amount = 75
	sparks.lifetime = 2.4
	sparks.visibility_aabb = AABB(Vector3(-4, -2, -3), Vector3(8, 6, 6))
	var p := ParticleProcessMaterial.new()
	p.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	p.emission_box_extents = Vector3(1.2, 0.5, 0.6)
	p.direction = Vector3(0.1, 1.0, 0.15).normalized()
	p.spread = 32.0
	p.initial_velocity_min = 0.7
	p.initial_velocity_max = 1.8
	p.gravity = Vector3(0.0, 0.25, 0.0)
	sparks.process_material = p
	var q := QuadMesh.new()
	q.size = Vector2(0.065, 0.065)
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/soft_dust_mote.gdshader")
	m.set_shader_parameter("mote_color", Color("#FF8522"))
	m.set_shader_parameter("opacity", 0.92)
	q.material = m
	sparks.draw_pass_1 = q
	add_child(sparks)


func _setup_ui_overlays() -> void:
	_hud = TouchHUD.new()
	_hud.name = "TouchHUD"
	_hud.visible = false
	_hud.menu_pressed.connect(_on_open_menu_pressed)
	add_child(_hud)

	_lobby = LobbyOverlay.new()
	_lobby.name = "LobbyOverlay"
	_lobby.play_requested.connect(_on_match_started)
	add_child(_lobby)

	# Stop-Motion Cinema Post-Process Vignette, Film Grain & Matron Tension Pulse!
	var cinema_layer := CanvasLayer.new()
	cinema_layer.layer = 5
	add_child(cinema_layer)
	var cinema_rect := ColorRect.new()
	cinema_rect.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	cinema_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_cinema_mat = ShaderMaterial.new()
	_cinema_mat.shader = preload("res://shaders/cinematic_grade.gdshader")
	cinema_rect.material = _cinema_mat
	cinema_layer.add_child(cinema_rect)

	# Subtle top-center atmospheric zone / checkpoint toast banner
	var ui_layer := CanvasLayer.new()
	ui_layer.layer = 15
	add_child(ui_layer)

	_toast_label = Label.new()
	_toast_label.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	_toast_label.offset_top = 24
	_toast_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_toast_label.add_theme_font_size_override("font_size", 22)
	_toast_label.add_theme_color_override("font_color", Color("#F5D78A"))
	_toast_label.modulate.a = 0.0
	ui_layer.add_child(_toast_label)

	# Chapter 1 Escaped Finale Overlay
	_escape_panel = Control.new()
	_escape_panel.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_escape_panel.visible = false
	ui_layer.add_child(_escape_panel)

	var bg := ColorRect.new()
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	bg.color = Color(0.02, 0.03, 0.05, 0.82)
	_escape_panel.add_child(bg)

	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_escape_panel.add_child(center)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 16)
	center.add_child(vbox)

	var h1 := Label.new()
	h1.text = "CHAPTER 1 COMPLETE"
	h1.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	h1.add_theme_font_size_override("font_size", 44)
	h1.add_theme_color_override("font_color", Color("#F2B705"))
	vbox.add_child(h1)

	var h2 := Label.new()
	h2.text = "You escaped The Dormitory of Still Water.\nChapter 2: The Flooded Clockwork Factory awaits..."
	h2.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	h2.add_theme_font_size_override("font_size", 20)
	h2.add_theme_color_override("font_color", Color("#A6C2D8"))
	vbox.add_child(h2)

	var btn := Button.new()
	btn.text = "PLAY AGAIN / LAN MENU"
	btn.custom_minimum_size = Vector2(320, 56)
	btn.add_theme_font_size_override("font_size", 20)
	btn.pressed.connect(func():
		_escape_panel.visible = false
		_active_checkpoint = Vector3(-1.1, 0.2, 0.15)
		_on_open_menu_pressed()
	)
	vbox.add_child(btn)


func _show_toast(msg: String) -> void:
	if _toast_label == null:
		return
	_toast_label.text = msg
	var tw := create_tween()
	tw.tween_property(_toast_label, "modulate:a", 1.0, 0.35)
	tw.tween_interval(2.4)
	tw.tween_property(_toast_label, "modulate:a", 0.0, 0.65)


func _add_checkpoint(pos: Vector3, label_txt: String) -> void:
	var cp := LanternCheckpoint.new()
	cp.position = pos
	cp.zone_label = label_txt
	cp.checkpoint_activated.connect(func(respawn_pos: Vector3, lbl: String):
		_active_checkpoint = respawn_pos
		_show_toast("CHECKPOINT LIT · " + lbl.to_upper())
	)
	add_child(cp)


func _on_player_caught(_member: SquadMemberController) -> void:
	_camera.add_trauma(0.65)
	_show_toast("THE MATRON FOUND YOU — RETURNING TO LAST LANTERN...")
	for m in _spawned_members:
		if is_instance_valid(m):
			m.global_position = _active_checkpoint + Vector3(randf_range(-0.4, 0.4), 0.2, 0.1)
			m.velocity = Vector3.ZERO
	if is_instance_valid(_matron):
		var safe_boss_x: float = _active_checkpoint.x + 11.0
		_matron.reset_to_patrol(clampf(safe_boss_x, 14.0, 36.0))


func _on_chapter_escaped() -> void:
	_hud.visible = false
	for m in _spawned_members:
		if is_instance_valid(m):
			m.input_enabled = false
	AudioManager.play_sfx("sfx_checkpoint", -1.0, 1.25)
	_escape_panel.visible = true


func _spawn_title_preview() -> void:
	_clear_squad()
	var ember := _create_member(1, 0, Vector3(-0.6, 0.1, 0.15), false)
	ember.input_enabled = false
	var moss := _create_member(999, 1, Vector3(0.35, 0.1, 0.20), true)
	moss.input_enabled = false
	_camera.set_targets([ember, moss])


func _on_match_started() -> void:
	_escape_panel.visible = false
	_spawn_active_squad()
	_hud.visible = true
	_show_toast("ZONE 1A · STORMY SLATE ROOFTOPS")


func _on_open_menu_pressed() -> void:
	_hud.visible = false
	for m in _spawned_members:
		if is_instance_valid(m):
			m.input_enabled = false
	_lobby.open_menu()


func _on_roster_changed_in_game(_roster: Dictionary) -> void:
	if _hud.visible:
		_spawn_active_squad()


func _clear_squad() -> void:
	for c in _squad_root.get_children():
		c.queue_free()
	_spawned_members.clear()


func _spawn_active_squad() -> void:
	_clear_squad()
	var cam_targets: Array[Node3D] = []
	var local_member: SquadMemberController = null

	var peer_ids: Array = NetworkManager.players.keys()
	peer_ids.sort()
	if peer_ids.is_empty():
		peer_ids = [1]

	for idx in range(peer_ids.size()):
		var pid: int = int(peer_ids[idx])
		var slot: int = NetworkManager.get_slot_for_peer(pid)
		var pos := _active_checkpoint + Vector3(idx * 0.85, 0.15, 0.12 + (idx % 2) * 0.22)
		var member := _create_member(pid, slot, pos, false)
		member.input_enabled = true
		cam_targets.append(member)
		if member.is_locally_controlled():
			local_member = member

	if NetworkManager.mode == NetworkManager.Mode.SOLO and NetworkManager.solo_ai_buddy_enabled and local_member != null:
		var buddy := _create_member(999, 1, _active_checkpoint + Vector3(0.88, 0.15, 0.24), true)
		buddy.ai_follow_target = local_member
		cam_targets.append(buddy)

	if local_member != null:
		_hud.set_player(local_member)
	_camera.set_targets(cam_targets)


func _create_member(peer_id: int, slot: int, pos: Vector3, ai_buddy: bool) -> SquadMemberController:
	var m := SquadMemberController.new()
	m.name = "SquadMember_%d" % peer_id
	m.owner_peer_id = peer_id
	m.squad_index = slot
	m.is_ai_buddy = ai_buddy
	m.position = pos
	_squad_root.add_child(m)
	_spawned_members.append(m)
	return m


func _add_textured_floor(center: Vector3, size: Vector3, tex_key: String, tint: Color, wet: float) -> void:
	var mi := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	mi.mesh = box
	mi.position = center
	mi.material_override = UnboundMaterials.make_pbr(tex_key, tint, Vector2(size.x * 0.35, size.z * 0.35), wet)
	add_child(mi)
	_add_static_box_collider(center, size)


func _add_foundation_apron(center: Vector3, size: Vector3) -> void:
	var mi := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	mi.mesh = box
	mi.position = center
	mi.material_override = UnboundMaterials.make_pbr("cellar_brick", Color("#4B423F"), Vector2(size.x * 0.3, size.y * 0.3), 0.15)
	add_child(mi)


func _add_textured_wall(center: Vector3, size: Vector3, tex_key: String, tint: Color, wet: float) -> void:
	var mi := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	mi.mesh = box
	mi.position = center
	mi.material_override = UnboundMaterials.make_pbr(tex_key, tint, Vector2(size.x * 0.3, size.y * 0.3), wet)
	add_child(mi)
	_add_static_box_collider(center, size)


func _add_wrought_iron_lantern(pos: Vector3, col: Color, energy: float) -> void:
	var holder := Node3D.new()
	holder.position = pos
	add_child(holder)
	var lan_path := "res://assets/models/ph_lantern.glb" if ResourceLoader.exists("res://assets/models/ph_lantern.glb") else "res://assets/models/wrought_iron_lantern.glb"
	var lantern: Node3D
	if lan_path.contains("ph_"):
		lantern = _spawn_cc0_prop(lan_path, Vector3.ZERO, Vector3(0, 0.35, 0), Vector3(1.05, 1.05, 1.05))
	else:
		lantern = _spawn_glb(lan_path, Vector3.ZERO, Vector3(0, 0.35, 0), Vector3(1.15, 1.15, 1.15), 0.2)
	lantern.reparent(holder, false)
	var light := OmniLight3D.new()
	light.position.y = 0.28
	light.light_color = col
	light.light_energy = energy
	light.omni_range = 6.4
	light.omni_attenuation = 1.55
	holder.add_child(light)


func _spawn_cc0_prop(path: String, pos: Vector3, rot: Vector3, scl: Vector3) -> Node3D:
	if not ResourceLoader.exists(path):
		return Node3D.new()
	var scene: PackedScene = load(path)
	var inst := scene.instantiate() as Node3D
	inst.position = pos
	inst.rotation = rot
	inst.scale = scl
	add_child(inst)
	return inst


func _add_zone_reflection_probe(pos: Vector3, box_size: Vector3) -> void:
	var probe := ReflectionProbe.new()
	probe.position = pos
	probe.size = box_size
	probe.update_mode = ReflectionProbe.UPDATE_ONCE
	probe.intensity = 0.85
	probe.ambient_mode = ReflectionProbe.AMBIENT_ENVIRONMENT
	add_child(probe)


func _spawn_mist_sheet(pos: Vector3, sz: Vector2, col: Color, opacity: float, speed: float, noise_scale: float) -> void:
	var m := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = sz
	m.mesh = q
	m.position = pos
	m.layers = 1 << 2
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.material_override = UnboundMaterials.make_mist_sheet(col, opacity, speed, noise_scale)
	add_child(m)


func _spawn_volumetric_shaft(pos: Vector3, rot_deg: Vector3, top_r: float, bot_r: float,
		height: float, col: Color, intensity: float) -> void:
	var shaft := MeshInstance3D.new()
	var cyl := CylinderMesh.new()
	cyl.top_radius = top_r
	cyl.bottom_radius = bot_r
	cyl.height = height
	cyl.radial_segments = 18
	cyl.cap_top = false
	cyl.cap_bottom = false
	shaft.mesh = cyl
	shaft.position = pos
	shaft.rotation_degrees = rot_deg
	shaft.layers = 1 << 2
	shaft.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	shaft.material_override = UnboundMaterials.make_volumetric_shaft(col, intensity, 2.2)
	add_child(shaft)


func _on_graphics_preset_changed(_preset: int) -> void:
	var ratio: float = GraphicsManager.get_particle_ratio()
	if _rain_particles:
		_rain_particles.amount_ratio = ratio
	if _dust_particles:
		_dust_particles.amount_ratio = ratio


func _spawn_glb(path: String, pos: Vector3, rot: Vector3, scl: Vector3, wetness_boost: float) -> Node3D:
	var scene: PackedScene = load(path)
	var inst := scene.instantiate() as Node3D
	inst.position = pos
	inst.rotation = rot
	inst.scale = scl
	add_child(inst)
	UnboundMaterials.upgrade_scene_materials(inst, wetness_boost)
	return inst


func _add_static_box_collider(center: Vector3, size: Vector3) -> void:
	var sb := StaticBody3D.new()
	sb.collision_layer = 1
	sb.collision_mask = 0
	sb.position = center
	var cs := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	cs.shape = box
	sb.add_child(cs)
	add_child(sb)


func _process(delta: float) -> void:
	if _giant_gear:
		_giant_gear.rotation.z -= delta * 0.16

	for blades in _fan_blades:
		if is_instance_valid(blades):
			blades.rotation.z += delta * 2.4

	# Dynamic cinematic vignette crimson heartbeat pulse when The Matron hunts nearby!
	if _cinema_mat and is_instance_valid(_matron) and _hud.visible and is_instance_valid(_hud.player):
		var d_boss: float = absf(_hud.player.global_position.x - _matron.global_position.x)
		var target_danger: float = 0.0
		if _matron.state == MatronBoss.State.CHASE:
			target_danger = 0.92
		elif d_boss < 7.5:
			target_danger = clampf((7.5 - d_boss) / 7.5 * 0.55, 0.0, 0.55)
		var cur_d: float = float(_cinema_mat.get_shader_parameter("danger_pulse"))
		_cinema_mat.set_shader_parameter("danger_pulse", lerpf(cur_d, target_danger, clampf(delta * 4.0, 0.0, 1.0)))

	# Crossfade atmospheric horror soundscape dynamically as player crosses zones!
	if _hud.visible and is_instance_valid(_hud.player):
		var px: float = _hud.player.global_position.x
		if px < 10.0:
			AudioManager.set_zone_ambience("1a")
		elif px < 27.5:
			AudioManager.set_zone_ambience("1b")
		elif px < 44.0:
			AudioManager.set_zone_ambience("1c")
		else:
			AudioManager.set_zone_ambience("1d")

	if NetworkManager.mode == NetworkManager.Mode.LAN_HOST and is_instance_valid(_pushable_crate):
		_crate_sync_timer += delta
		if _crate_sync_timer >= 0.06:
			_crate_sync_timer = 0.0
			_rpc_sync_crate.rpc(_pushable_crate.global_position)

	_thunder_timer -= delta
	if _thunder_timer <= 0.0:
		_thunder_timer = randf_range(9.0, 16.0)
		_trigger_lightning_flash()


@rpc("authority", "unreliable_ordered")
func _rpc_sync_crate(pos: Vector3) -> void:
	if is_instance_valid(_pushable_crate) and NetworkManager.mode == NetworkManager.Mode.LAN_CLIENT:
		_pushable_crate.global_position = _pushable_crate.global_position.lerp(pos, 0.35)


func _trigger_lightning_flash() -> void:
	if _thunder_light == null:
		return
	var tw := create_tween().set_parallel(true)
	tw.tween_property(_thunder_light, "light_energy", 2.0, 0.05)
	if _sky_mat:
		tw.tween_method(func(v: float): _sky_mat.set_shader_parameter("lightning_flash", v), 0.0, 1.15, 0.05)
	var tw2 := tw.chain().set_parallel(true)
	tw2.tween_property(_thunder_light, "light_energy", 0.0, 0.42)
	if _sky_mat:
		tw2.tween_method(func(v: float): _sky_mat.set_shader_parameter("lightning_flash", v), 1.15, 0.0, 0.42)
	if _camera and _hud.visible and is_instance_valid(_hud.player) and _hud.player.global_position.x < 12.0:
		_camera.add_trauma(0.18)
