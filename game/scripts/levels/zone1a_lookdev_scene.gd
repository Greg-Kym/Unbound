extends Node3D

# UNBOUND — Phase 1 Playable Look-Dev Showcase: Zone 1A Rooftop → Dormitory Threshold
# Combines ALL locked visual pillars from our Concept Art & Mobile Graphics Checklist:
#   - Beveled Blender 4.2 modular .glb diorama (zero plain boxes)
#   - PBR + Wetness Roughness Split + Fresnel Rim Lighting
#   - ACES Filmic Tone Mapping + HDR Emissive Bloom (Lanterns, Furnace Brazier, Signal Beacon)
#   - Half-Res Real-Time Planar Reflection Rooftop Puddle + Rain Ripples + Voronoi Caustics
#   - Cinema-Grade Fake Volumetric Moonlight & Beacon Shafts + GPU Rain & Dust Particles
#   - Giant Orphanage Bed with Backlit Tattered Curtains (Lightweight SSS) you can hide under
#   - Colossal Slowly Rotating Limbo Gear Wheel Silhouette + Thunder Lightning Flashes

var _player: SquadMemberController
var _camera: DioramaCamera
var _giant_gear: Node3D
var _thunder_light: DirectionalLight3D
var _thunder_timer: float = 5.5
var _rain_particles: GPUParticles3D
var _dust_particles: GPUParticles3D


func _ready() -> void:
	_setup_environment_and_lights()
	_build_rooftop_and_dormitory_world()
	_spawn_player_and_camera()
	_setup_planar_puddle()
	_setup_volumetric_shafts_and_particles()
	_setup_touch_hud()
	GraphicsManager.preset_changed.connect(_on_graphics_preset_changed)


func _setup_environment_and_lights() -> void:
	var world_env := WorldEnvironment.new()
	world_env.name = "WorldEnvironment"
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	var sky := Sky.new()
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color("#080D15")
	sky_mat.sky_horizon_color = Color("#1B2C3E")
	sky_mat.ground_bottom_color = Color("#06080D")
	sky_mat.ground_horizon_color = Color("#121D29")
	sky_mat.sky_energy_multiplier = 0.75
	sky.sky_material = sky_mat
	env.sky = sky

	# ACES Filmic Tone Mapping + Tuned HDR Emissive Bloom
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.08
	env.tonemap_white = 6.0

	env.glow_enabled = true
	env.glow_normalized = true
	env.glow_intensity = 0.85
	env.glow_strength = 1.15
	env.glow_bloom = 0.32
	env.glow_hdr_threshold = 1.05
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT

	# Layered atmospheric depth mist (Limbo x Little Nightmares storm chasm)
	env.fog_enabled = true
	env.fog_light_color = Color("#1F3244")
	env.fog_light_energy = 0.85
	env.fog_density = 0.026
	env.fog_aerial_perspective = 0.45
	env.fog_height = -1.2
	env.fog_height_density = 0.14

	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_color = Color("#203347")
	env.ambient_light_energy = 0.42
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.12
	env.adjustment_saturation = 1.16

	world_env.environment = env
	add_child(world_env)
	GraphicsManager.register_world_environment(world_env)

	# Primary cool storm moonlight casting soft directional shadows
	var moon := DirectionalLight3D.new()
	moon.name = "StormMoonLight"
	moon.light_color = Color("#8EB8E5")
	moon.light_energy = 1.35
	moon.shadow_enabled = true
	moon.shadow_blur = 2.2
	moon.shadow_opacity = 0.88
	moon.directional_shadow_max_distance = 32.0
	moon.rotation_degrees = Vector3(-42.0, -34.0, 0.0)
	add_child(moon)

	# Lightning flash accent light (idle at 0 energy, flashes periodically!)
	_thunder_light = DirectionalLight3D.new()
	_thunder_light.name = "ThunderFlashLight"
	_thunder_light.light_color = Color("#CFE9FF")
	_thunder_light.light_energy = 0.0
	_thunder_light.shadow_enabled = false
	_thunder_light.rotation_degrees = Vector3(-28.0, 22.0, 0.0)
	add_child(_thunder_light)


func _build_rooftop_and_dormitory_world() -> void:
	# 1. Three continuous beveled Victorian slate rooftop bays (X = -3 to +15)
	for i in range(3):
		var bay := _spawn_glb("res://assets/models/rooftop_bay.glb", Vector3(i * 6.0, 0.0, 0.0), Vector3.ZERO, Vector3.ONE, 0.25)
		bay.name = "RooftopBay_%d" % i
		_add_static_box_collider(Vector3(i * 6.0, -0.225, 0.0), Vector3(6.0, 0.45, 4.2))

	# 2. Brick Chimney & Open Skylight Vent (Zone 1A Landmark — climb using the crate!)
	var chimney := _spawn_glb("res://assets/models/chimney_vent.glb", Vector3(5.2, 0.0, -0.25), Vector3.ZERO, Vector3.ONE, 0.2)
	chimney.name = "ChimneyVent"
	_add_static_box_collider(Vector3(5.2, 0.90, -0.25), Vector3(1.55, 1.80, 1.35))

	# 3. Dormitory Threshold Backdrop Wall with Recessed Gothic Window (X = 10.5..16.5)
	var dorm_wall := _spawn_glb("res://assets/models/dorm_arch_wall.glb", Vector3(12.2, 0.0, -2.0), Vector3.ZERO, Vector3.ONE, 0.0)
	dorm_wall.name = "DormGothicWall"

	# 4. Giant Four-Poster Orphanage Bed (Walk & crouch right underneath the backlit bedsheets!)
	var bed := _spawn_glb("res://assets/models/giant_bed.glb", Vector3(12.0, 0.0, -0.45), Vector3.ZERO, Vector3.ONE, 0.0)
	bed.name = "GiantOrphanageBed"
	# Bed deck collider at Y=1.24 (clear open tunnel beneath Y < 1.12 so kids hide underneath!)
	_add_static_box_collider(Vector3(12.0, 1.44, -0.45), Vector3(4.0, 0.48, 1.92))
	# Subtle cool moonlight behind the giant bed for eerie backlit bedsheet translucency (SSS)
	var bed_backlight := SpotLight3D.new()
	bed_backlight.position = Vector3(12.2, 3.8, -3.5)
	bed_backlight.look_at_from_position(bed_backlight.position, Vector3(12.0, 1.5, 0.2), Vector3.UP)
	bed_backlight.light_color = Color("#88B4DC")
	bed_backlight.light_energy = 2.1
	bed_backlight.spot_range = 11.0
	bed_backlight.spot_angle = 42.0
	add_child(bed_backlight)

	# 5. Interactive Pushable Beveled Wooden Crate (Layer 4 = Pushable)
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
	crate_rb.position = Vector3(2.8, 0.48, -0.25)
	var crate_col := CollisionShape3D.new()
	var crate_box := BoxShape3D.new()
	crate_box.size = Vector3(0.90, 0.90, 0.90)
	crate_col.shape = crate_box
	crate_rb.add_child(crate_col)
	var crate_mesh := _spawn_glb("res://assets/models/wooden_crate.glb", Vector3(0.0, -0.45, 0.0), Vector3.ZERO, Vector3.ONE, 0.15)
	crate_mesh.reparent(crate_rb, false)
	add_child(crate_rb)

	# 6. Warm Practical Rooftop Lanterns (Vibrant warm amber vs cold storm blue!)
	_add_warm_ground_lantern(Vector3(-2.1, 0.0, -0.85), Color("#FF9A2E"), 4.2)
	_add_warm_ground_lantern(Vector3(6.6, 0.0, -0.75), Color("#FF7B24"), 4.8)
	_add_warm_ground_lantern(Vector3(14.6, 0.0, 0.45), Color("#FF6B1A"), 5.5)

	# 7. Distant Towering Monolithic Signal Tower & Blazing Cyan Beacon across the misty abyss
	var tower := _spawn_glb("res://assets/models/signal_tower.glb", Vector3(3.2, -9.5, -24.0), Vector3(0, 0.25, 0), Vector3(1.15, 1.15, 1.15), 0.1)
	tower.name = "DistantSignalTower"
	var beacon_omni := OmniLight3D.new()
	beacon_omni.position = Vector3(3.2, 18.2, -21.5)
	beacon_omni.light_color = Color("#5CE8FF")
	beacon_omni.light_energy = 14.0
	beacon_omni.omni_range = 36.0
	add_child(beacon_omni)

	# 8. Colossal Rotating Limbo Iron Gear Silhouette rising from the right chasm
	_giant_gear = _spawn_glb("res://assets/models/giant_gear.glb", Vector3(18.5, -1.2, -6.5), Vector3(0, 0.08, 0), Vector3(1.15, 1.15, 1.15), 0.2)
	_giant_gear.name = "ColossalLimboGear"


func _add_warm_ground_lantern(pos: Vector3, col: Color, energy: float) -> void:
	var holder := Node3D.new()
	holder.position = pos
	add_child(holder)

	var base := MeshInstance3D.new()
	var cyl := CylinderMesh.new()
	cyl.top_radius = 0.09
	cyl.bottom_radius = 0.12
	cyl.height = 0.09
	base.mesh = cyl
	base.position.y = 0.045
	base.material_override = UnboundMaterials.make_pbr("rusted_iron", Color.WHITE, Vector2.ONE, 0.35)
	holder.add_child(base)

	var bulb := MeshInstance3D.new()
	var sph := SphereMesh.new()
	sph.radius = 0.095
	sph.height = 0.22
	bulb.mesh = sph
	bulb.position.y = 0.19
	bulb.material_override = UnboundMaterials.make_glowing_fire(Color("#FFE599"), col, 9.5, 5.8)
	holder.add_child(bulb)

	var light := OmniLight3D.new()
	light.position.y = 0.32
	light.light_color = col
	light.light_energy = energy
	light.omni_range = 6.8
	light.omni_attenuation = 1.5
	holder.add_child(light)


func _spawn_player_and_camera() -> void:
	_player = SquadMemberController.new()
	_player.name = "PlayerSquadMember"
	_player.position = Vector3(-0.8, 0.1, 0.1)
	add_child(_player)

	_camera = DioramaCamera.new()
	_camera.name = "DioramaCamera"
	_camera.target = _player
	_camera.fov = 38.0
	_camera.current = true
	_camera.position = Vector3(-0.8, 2.45, 7.6)
	add_child(_camera)


func _setup_planar_puddle() -> void:
	# Hero Rooftop Mirror Puddle positioned clearly above uneven slate patches!
	var puddle := PlanarWaterRig.new()
	puddle.name = "RooftopMirrorPuddle"
	puddle.main_camera = _camera
	puddle.water_size = Vector2(5.4, 2.3)
	puddle.feather_edges = true
	puddle.position = Vector3(0.4, 0.036, 0.15)
	add_child(puddle)


func _setup_volumetric_shafts_and_particles() -> void:
	# 1. Diagonal Volumetric Moonlight Shaft pouring through the Dormitory Gothic Window
	_spawn_volumetric_shaft(Vector3(12.2, 2.8, -0.7), Vector3(24.0, 0.0, -18.0), 1.35, 3.2, 6.4, Color("#8CC2EE"), 0.42)
	# 2. Atmospheric Sky-Break Shaft illuminating the Rain Puddle & Chimney
	_spawn_volumetric_shaft(Vector3(2.2, 4.4, -0.8), Vector3(12.0, 0.0, -22.0), 1.6, 3.9, 8.2, Color("#6FA2CC"), 0.30)
	# 3. Sweeping Beacon Light Beam across the distant Signal Tower
	_spawn_volumetric_shaft(Vector3(7.6, 17.6, -23.0), Vector3(0.0, 0.0, -76.0), 1.4, 5.2, 20.0, Color("#6EEBFF"), 0.34)

	# 4. Pouring Slanted Midnight Rain (GPU Particles)
	_rain_particles = GPUParticles3D.new()
	_rain_particles.name = "StormRainParticles"
	_rain_particles.position = Vector3(6.0, 8.5, 0.0)
	_rain_particles.amount = 620
	_rain_particles.lifetime = 0.85
	_rain_particles.visibility_aabb = AABB(Vector3(-16, -12, -8), Vector3(32, 16, 16))
	var rproc := ParticleProcessMaterial.new()
	rproc.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	rproc.emission_box_extents = Vector3(14.0, 0.5, 4.5)
	rproc.direction = Vector3(-0.22, -1.0, 0.0).normalized()
	rproc.spread = 2.5
	rproc.initial_velocity_min = 15.0
	rproc.initial_velocity_max = 19.5
	rproc.gravity = Vector3(-1.2, -8.0, 0.0)
	_rain_particles.process_material = rproc

	var rmesh := QuadMesh.new()
	rmesh.size = Vector2(0.018, 0.62)
	var rmat := StandardMaterial3D.new()
	rmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	rmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	rmat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	rmat.albedo_color = Color(0.58, 0.76, 0.94, 0.34)
	rmat.billboard_mode = BaseMaterial3D.BILLBOARD_FIXED_Y
	rmesh.material = rmat
	_rain_particles.draw_pass_1 = rmesh
	add_child(_rain_particles)

	# 5. Floating Dust Motes inside the Dormitory Moonlight Shaft
	_dust_particles = GPUParticles3D.new()
	_dust_particles.name = "DormDustMotes"
	_dust_particles.position = Vector3(11.8, 2.0, -0.2)
	_dust_particles.amount = 140
	_dust_particles.lifetime = 4.5
	_dust_particles.visibility_aabb = AABB(Vector3(-5, -3, -3), Vector3(10, 6, 6))
	var dproc := ParticleProcessMaterial.new()
	dproc.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	dproc.emission_box_extents = Vector3(3.8, 2.2, 1.8)
	dproc.direction = Vector3(0.2, 0.3, 0.0)
	dproc.spread = 180.0
	dproc.initial_velocity_min = 0.05
	dproc.initial_velocity_max = 0.18
	dproc.gravity = Vector3(0.0, 0.02, 0.0)
	_dust_particles.process_material = dproc

	var dmesh := QuadMesh.new()
	dmesh.size = Vector2(0.09, 0.09)
	var dmat := ShaderMaterial.new()
	dmat.shader = preload("res://shaders/soft_dust_mote.gdshader")
	dmesh.material = dmat
	_dust_particles.draw_pass_1 = dmesh
	add_child(_dust_particles)


func _spawn_volumetric_shaft(pos: Vector3, rot_deg: Vector3, top_r: float, bot_r: float,
		height: float, col: Color, intensity: float) -> void:
	var shaft := MeshInstance3D.new()
	var cyl := CylinderMesh.new()
	cyl.top_radius = top_r
	cyl.bottom_radius = bot_r
	cyl.height = height
	cyl.radial_segments = 20
	cyl.cap_top = false
	cyl.cap_bottom = false
	shaft.mesh = cyl
	shaft.position = pos
	shaft.rotation_degrees = rot_deg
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
	# Slowly rotate the giant Limbo gear silhouette
	if _giant_gear:
		_giant_gear.rotation.z -= delta * 0.14

	# Periodic distant storm lightning flash + subtle thunder camera tremor
	_thunder_timer -= delta
	if _thunder_timer <= 0.0:
		_thunder_timer = randf_range(7.5, 14.0)
		_trigger_lightning_flash()


func _trigger_lightning_flash() -> void:
	if _thunder_light == null:
		return
	var tw := create_tween()
	tw.tween_property(_thunder_light, "light_energy", 2.8, 0.05)
	tw.tween_property(_thunder_light, "light_energy", 0.35, 0.08)
	tw.tween_property(_thunder_light, "light_energy", 1.9, 0.05)
	tw.tween_property(_thunder_light, "light_energy", 0.0, 0.35)
	if _camera:
		_camera.add_trauma(0.28)
