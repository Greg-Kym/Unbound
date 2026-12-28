extends Node3D

# UNBOUND — Phase 1.5 Visual Overhaul: Zone 1A Stormy Slate Rooftops → Dormitory Threshold
# Closely mirrors our locked Zone 1A Concept Art composition at locked 60 FPS on Android Vulkan:
#   - Animated Billowing Storm-Cloud Sky Shader + Luminous Misty Horizon Glow
#   - Full Framed Signal Lighthouse Tower with Twin Horizontal Volumetric Beacon Beams
#   - Left & Right Victorian Attic Gable Houses + 2 Parallax Layers of Misty City Rooftops
#   - Drifting Abyss Mist Sheets + Ultra-Fine Slanted Diagonal Rain Streaks
#   - Sculpted Subsurf Raincoat Character + Wrought-Iron Caged Storm Lanterns
#   - Half-Res Real-Time Planar Reflection Rooftop Puddle + Rain Ripples + Caustics
#   - Giant Orphanage Bed with Subtle Backlit Tattered Curtains (SSS) + Colossal Limbo Gear

var _player: SquadMemberController
var _camera: DioramaCamera
var _giant_gear: Node3D
var _thunder_light: DirectionalLight3D
var _sky_mat: ShaderMaterial
var _thunder_timer: float = 6.5
var _rain_particles: GPUParticles3D
var _dust_particles: GPUParticles3D


func _ready() -> void:
	_setup_environment_and_lights()
	_build_rooftop_and_dormitory_world()
	_spawn_player_and_camera()
	_setup_planar_puddle()
	_setup_volumetric_shafts_mist_and_particles()
	_setup_touch_hud()
	GraphicsManager.preset_changed.connect(_on_graphics_preset_changed)


func _setup_environment_and_lights() -> void:
	var world_env := WorldEnvironment.new()
	world_env.name = "WorldEnvironment"
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY

	# Custom animated Storm-Cloud Sky Shader (luminous backlit storm mist behind Signal Tower!)
	var sky := Sky.new()
	_sky_mat = ShaderMaterial.new()
	_sky_mat.shader = preload("res://shaders/storm_sky.gdshader")
	_sky_mat.set_shader_parameter("beacon_direction", Vector3(-0.08, 0.24, -0.97).normalized())
	sky.sky_material = _sky_mat
	env.sky = sky

	# ACES Filmic Tone Mapping + Controlled HDR Emissive Bloom
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.05
	env.tonemap_white = 6.0

	env.glow_enabled = true
	env.glow_normalized = true
	env.glow_intensity = 0.78
	env.glow_strength = 1.05
	env.glow_bloom = 0.28
	env.glow_hdr_threshold = 1.12
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT

	# Luminous stormy slate-blue atmospheric fog (the Limbo / Little Nightmares silhouette secret!)
	env.fog_enabled = true
	env.fog_light_color = Color("#456175")
	env.fog_light_energy = 0.95
	env.fog_density = 0.025
	env.fog_aerial_perspective = 0.65
	env.fog_height = -0.6
	env.fog_height_density = 0.16

	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_color = Color("#3D586E")
	env.ambient_light_energy = 0.58
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.10
	env.adjustment_saturation = 1.08

	world_env.environment = env
	add_child(world_env)
	GraphicsManager.register_world_environment(world_env)

	# Soft cool storm moonlight casting clean shadows across the wet roof
	var moon := DirectionalLight3D.new()
	moon.name = "StormMoonLight"
	moon.light_color = Color("#A5C9E6")
	moon.light_energy = 1.18
	moon.shadow_enabled = true
	moon.shadow_blur = 2.0
	moon.shadow_opacity = 0.84
	moon.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	moon.directional_shadow_max_distance = 22.0
	moon.rotation_degrees = Vector3(-44.0, -32.0, 0.0)
	add_child(moon)

	# Lightning accent directional light
	_thunder_light = DirectionalLight3D.new()
	_thunder_light.name = "ThunderFlashLight"
	_thunder_light.light_color = Color("#D4EEFF")
	_thunder_light.light_energy = 0.0
	_thunder_light.shadow_enabled = false
	_thunder_light.rotation_degrees = Vector3(-28.0, 22.0, 0.0)
	add_child(_thunder_light)


func _build_rooftop_and_dormitory_world() -> void:
	# 1. Three continuous uneven beveled Victorian flagstone rooftop bays (X = -3 to +15)
	for i in range(3):
		var bay := _spawn_glb("res://assets/models/rooftop_bay.glb", Vector3(i * 6.0, 0.0, 0.0), Vector3.ZERO, Vector3.ONE, 0.22)
		bay.name = "RooftopBay_%d" % i
		_add_static_box_collider(Vector3(i * 6.0, -0.275, 0.0), Vector3(6.0, 0.55, 4.2))

	# 2. Left Foreground Victorian Attic House framing the left side of the rooftop (like Concept Art!)
	var left_house := _spawn_glb("res://assets/models/victorian_attic_house.glb", Vector3(-5.2, -0.35, -0.15), Vector3(0.0, 0.06, 0.0), Vector3(0.95, 0.95, 0.95), 0.25)
	left_house.name = "LeftVictorianHouse"
	_add_static_box_collider(Vector3(-5.0, 1.8, -0.15), Vector3(4.5, 4.4, 4.2))

	# 3. Right Side Sloped Victorian Roof framing behind/right of the brick chimney
	var right_eave := _spawn_glb("res://assets/models/victorian_attic_house.glb", Vector3(7.9, -2.55, -0.35), Vector3(0.0, -0.04, 0.0), Vector3(0.88, 0.88, 0.88), 0.22)
	right_eave.name = "RightRoofWing"

	# 4. Climbable Brick Chimney & Propped 4-Pane Iron Skylight Vent (Zone 1A Landmark!)
	var chimney := _spawn_glb("res://assets/models/chimney_vent.glb", Vector3(4.35, 0.0, -0.20), Vector3.ZERO, Vector3.ONE, 0.15)
	chimney.name = "ChimneyVent"
	_add_static_box_collider(Vector3(4.35, 0.98, -0.20), Vector3(1.56, 1.96, 1.38))

	# 5. Dormitory Threshold Backdrop Wall & Giant Orphanage Bed (Walk/Crouch underneath!)
	var dorm_wall := _spawn_glb("res://assets/models/dorm_arch_wall.glb", Vector3(12.2, 0.0, -2.0), Vector3.ZERO, Vector3.ONE, 0.0)
	dorm_wall.name = "DormGothicWall"

	var bed := _spawn_glb("res://assets/models/giant_bed.glb", Vector3(12.0, 0.0, -0.45), Vector3.ZERO, Vector3.ONE, 0.0)
	bed.name = "GiantOrphanageBed"
	_add_static_box_collider(Vector3(12.0, 1.44, -0.45), Vector3(4.0, 0.48, 1.92))

	# Subtle cool moonlight backlighting the tattered bedsheet (lightweight SSS)
	var bed_backlight := SpotLight3D.new()
	bed_backlight.position = Vector3(12.2, 3.8, -3.5)
	bed_backlight.look_at_from_position(bed_backlight.position, Vector3(12.0, 1.5, 0.2), Vector3.UP)
	bed_backlight.light_color = Color("#88B4DC")
	bed_backlight.light_energy = 2.0
	bed_backlight.spot_range = 11.0
	bed_backlight.spot_angle = 42.0
	add_child(bed_backlight)

	# 6. Pushable Beveled Wooden Crate (Push up against the chimney to climb onto the skylight!)
	var crate_rb := RigidBody3D.new()
	crate_rb.name = "PushableCrate"
	crate_rb.add_to_group("pushable")
	crate_rb.collision_layer = 4
	crate_rb.collision_mask = 1 | 2 | 4
	crate_rb.mass = 24.0
	crate_rb.axis_lock_angular_x = true
	crate_rb.axis_lock_angular_y = true
	crate_rb.axis_lock_angular_z = true
	crate_rb.axis_lock_linear_z = true
	crate_rb.position = Vector3(2.45, 0.48, -0.20)
	var crate_col := CollisionShape3D.new()
	var crate_box := BoxShape3D.new()
	crate_box.size = Vector3(0.90, 0.90, 0.90)
	crate_col.shape = crate_box
	crate_rb.add_child(crate_col)
	var crate_mesh := _spawn_glb("res://assets/models/wooden_crate.glb", Vector3(0.0, -0.45, 0.0), Vector3.ZERO, Vector3.ONE, 0.12)
	crate_mesh.reparent(crate_rb, false)
	add_child(crate_rb)

	# 7. Real Sculpted Wrought-Iron Caged Storm Lanterns (Cozy golden contrast vs storm slate!)
	_add_wrought_iron_lantern(Vector3(-2.35, 0.0, -0.70), Color("#FF9C38"), 3.2)
	_add_wrought_iron_lantern(Vector3(5.65, 0.0, -0.45), Color("#FF8826"), 3.4)
	_add_wrought_iron_lantern(Vector3(14.5, 0.0, 0.45), Color("#FF7320"), 3.8)

	# 8. Two Parallax Layers of Misty Victorian City Rooftops & Sagging Cables across the Abyss!
	var city_near := _spawn_glb("res://assets/models/distant_city_row.glb", Vector3(2.0, -2.8, -10.5), Vector3.ZERO, Vector3(0.95, 0.95, 0.95), 0.1)
	city_near.name = "DistantCityNear"
	var city_far := _spawn_glb("res://assets/models/distant_city_row.glb", Vector3(7.5, -1.6, -18.5), Vector3(0.0, 0.06, 0.0), Vector3(1.25, 1.25, 1.25), 0.0)
	city_far.name = "DistantCityFar"

	# 9. Re-Sculpted Signal Lighthouse Tower — PERFECTLY FRAMED inside camera view with cupola & spire!
	var tower := _spawn_glb("res://assets/models/signal_tower.glb", Vector3(-0.85, -4.6, -17.5), Vector3(0.0, 0.18, 0.0), Vector3(0.68, 0.68, 0.68), 0.1)
	tower.name = "DistantSignalTower"
	var beacon_omni := OmniLight3D.new()
	beacon_omni.position = Vector3(-0.85, 5.85, -16.0)
	beacon_omni.light_color = Color("#7CEEFF")
	beacon_omni.light_energy = 10.0
	beacon_omni.omni_range = 24.0
	add_child(beacon_omni)

	# 10. Colossal Rotating Limbo Iron Gear Silhouette rising from the right chasm
	_giant_gear = _spawn_glb("res://assets/models/giant_gear.glb", Vector3(18.5, -1.0, -6.5), Vector3(0, 0.08, 0), Vector3(1.15, 1.15, 1.15), 0.15)
	_giant_gear.name = "ColossalLimboGear"


func _add_wrought_iron_lantern(pos: Vector3, col: Color, energy: float) -> void:
	var holder := Node3D.new()
	holder.position = pos
	add_child(holder)

	var lantern := _spawn_glb("res://assets/models/wrought_iron_lantern.glb", Vector3.ZERO, Vector3(0, 0.35, 0), Vector3(1.15, 1.15, 1.15), 0.2)
	lantern.reparent(holder, false)

	var light := OmniLight3D.new()
	light.position.y = 0.30
	light.light_color = col
	light.light_energy = energy
	light.omni_range = 5.8
	light.omni_attenuation = 1.65
	holder.add_child(light)


func _spawn_player_and_camera() -> void:
	_player = SquadMemberController.new()
	_player.name = "PlayerSquadMember"
	_player.position = Vector3(-0.6, 0.1, 0.15)
	add_child(_player)

	_camera = DioramaCamera.new()
	_camera.name = "DioramaCamera"
	_camera.target = _player
	_camera.fov = 40.0
	_camera.current = true
	_camera.position = Vector3(0.0, 2.35, 8.3)
	add_child(_camera)


func _setup_planar_puddle() -> void:
	var puddle := PlanarWaterRig.new()
	puddle.name = "RooftopMirrorPuddle"
	puddle.main_camera = _camera
	puddle.water_size = Vector2(5.6, 2.3)
	puddle.feather_edges = true
	puddle.position = Vector3(0.2, 0.022, 0.12)
	add_child(puddle)


func _setup_volumetric_shafts_mist_and_particles() -> void:
	# 1. Twin Horizontal Lighthouse Sweeping Volumetric Beams from the framed Signal Tower Cupola!
	_spawn_volumetric_shaft(Vector3(2.8, 5.9, -17.3), Vector3(0.0, 0.0, -86.0), 0.55, 2.6, 9.2, Color("#8CEEFF"), 0.36)
	_spawn_volumetric_shaft(Vector3(-4.5, 5.9, -17.3), Vector3(0.0, 0.0, 86.0), 0.55, 2.6, 9.2, Color("#8CEEFF"), 0.36)

	# 2. Diagonal Volumetric Moonlight Shaft pouring through the Dormitory Gothic Window
	_spawn_volumetric_shaft(Vector3(12.2, 2.8, -0.7), Vector3(24.0, 0.0, -18.0), 1.35, 3.2, 6.4, Color("#8CC2EE"), 0.36)

	# 3. Layered Drifting Abyss Mist Sheets separating Foreground Roof, Mid City & Signal Tower!
	_spawn_mist_sheet(Vector3(3.5, 0.8, -6.2), Vector2(28.0, 7.5), Color("#58768C"), 0.34, 0.024, 3.0)
	_spawn_mist_sheet(Vector3(4.5, 2.4, -14.2), Vector2(36.0, 11.0), Color("#6C8CA0"), 0.42, -0.018, 2.4)

	# 4. Ultra-Fine Tapered Slanted Midnight Rain Streaks (Layer 3 -> skipped by reflection camera for 60 FPS!)
	_rain_particles = GPUParticles3D.new()
	_rain_particles.name = "StormRainParticles"
	_rain_particles.layers = 1 << 2
	_rain_particles.position = Vector3(5.5, 8.8, 0.4)
	_rain_particles.amount = 520
	_rain_particles.lifetime = 0.78
	_rain_particles.visibility_aabb = AABB(Vector3(-16, -12, -8), Vector3(32, 16, 16))
	var rproc := ParticleProcessMaterial.new()
	rproc.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	rproc.emission_box_extents = Vector3(13.5, 0.6, 5.2)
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
	rmat.set_shader_parameter("opacity", 0.25)
	rmat.set_shader_parameter("wind_slant", -0.23)
	rmesh.material = rmat
	_rain_particles.draw_pass_1 = rmesh
	add_child(_rain_particles)

	# 5. Soft Bokeh Dust Motes inside the Dormitory Moonlight Shaft (Layer 3)
	_dust_particles = GPUParticles3D.new()
	_dust_particles.name = "DormDustMotes"
	_dust_particles.layers = 1 << 2
	_dust_particles.position = Vector3(11.8, 2.0, -0.2)
	_dust_particles.amount = 110
	_dust_particles.lifetime = 4.5
	_dust_particles.visibility_aabb = AABB(Vector3(-5, -3, -3), Vector3(10, 6, 6))
	var dproc := ParticleProcessMaterial.new()
	dproc.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	dproc.emission_box_extents = Vector3(3.8, 2.2, 1.8)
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


func _spawn_mist_sheet(pos: Vector3, sz: Vector2, col: Color, opacity: float, speed: float, noise_scale: float) -> void:
	var m := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = sz
	m.mesh = q
	m.position = pos
	m.layers = 1 << 2  # Exclude from reflection camera for 60 FPS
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


func _setup_touch_hud() -> void:
	var hud := TouchHUD.new()
	hud.name = "TouchHUD"
	hud.player = _player
	add_child(hud)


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
		_giant_gear.rotation.z -= delta * 0.14

	_thunder_timer -= delta
	if _thunder_timer <= 0.0:
		_thunder_timer = randf_range(8.5, 15.0)
		_trigger_lightning_flash()


func _trigger_lightning_flash() -> void:
	if _thunder_light == null:
		return
	var tw := create_tween().set_parallel(true)
	tw.tween_property(_thunder_light, "light_energy", 2.2, 0.05)
	if _sky_mat:
		tw.tween_method(func(v: float): _sky_mat.set_shader_parameter("lightning_flash", v), 0.0, 1.35, 0.05)
	var tw2 := tw.chain().set_parallel(true)
	tw2.tween_property(_thunder_light, "light_energy", 0.0, 0.42)
	if _sky_mat:
		tw2.tween_method(func(v: float): _sky_mat.set_shader_parameter("lightning_flash", v), 1.35, 0.0, 0.42)
	if _camera:
		_camera.add_trauma(0.22)
