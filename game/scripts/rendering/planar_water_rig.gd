class_name PlanarWaterRig
extends Node3D

# UNBOUND — Real-Time Half-Resolution Planar Reflection Water Controller
# Mirrors the main Diorama Camera across Y = water_plane_y so rooftop puddles and
# the Flooded Cellar show crisp physical reflections at 60 FPS on mobile Vulkan.

const WATER_LAYER_BIT: int = 2

@export var main_camera: Camera3D
@export var water_mesh: MeshInstance3D
@export var water_size: Vector2 = Vector2(5.4, 2.4)
@export var feather_edges: bool = true

var _sub_viewport: SubViewport
var _refl_camera: Camera3D
var _water_mat: ShaderMaterial


func _ready() -> void:
	_setup_subviewport()
	_setup_water_mesh()
	GraphicsManager.preset_changed.connect(_on_preset_changed)
	_update_viewport_resolution()


func _setup_subviewport() -> void:
	_sub_viewport = SubViewport.new()
	_sub_viewport.name = "PlanarReflectionViewport"
	_sub_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_sub_viewport.transparent_bg = false
	_sub_viewport.msaa_3d = Viewport.MSAA_DISABLED
	_sub_viewport.positional_shadow_atlas_size = 0
	_sub_viewport.use_hdr_2d = false
	add_child(_sub_viewport)

	_refl_camera = Camera3D.new()
	_refl_camera.name = "ReflectionCamera"
	# Exclude layer 2 (water itself) AND layer 3 (rain/mist particles) for fast 60 FPS reflections!
	_refl_camera.cull_mask = 0xFFFFF & ~(1 << (WATER_LAYER_BIT - 1)) & ~(1 << 2)
	_sub_viewport.add_child(_refl_camera)


func _setup_water_mesh() -> void:
	if water_mesh == null:
		water_mesh = MeshInstance3D.new()
		water_mesh.name = "PlanarPuddlePlane"
		var plane := PlaneMesh.new()
		plane.size = water_size
		plane.subdivide_width = 1
		plane.subdivide_depth = 1
		water_mesh.mesh = plane
		add_child(water_mesh)

	# Put water mesh exclusively on visibility layer 2
	water_mesh.layers = 1 << (WATER_LAYER_BIT - 1)
	water_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	_water_mat = ShaderMaterial.new()
	_water_mat.shader = preload("res://shaders/planar_puddle_water.gdshader")
	_water_mat.set_shader_parameter("reflection_tex", _sub_viewport.get_texture())
	_water_mat.set_shader_parameter("feather_puddle_edges", feather_edges)
	water_mesh.material_override = _water_mat


func _on_preset_changed(_preset: int) -> void:
	_update_viewport_resolution()


func _update_viewport_resolution() -> void:
	var root_size: Vector2i = get_viewport().get_visible_rect().size
	if root_size.x < 64 or root_size.y < 64:
		root_size = Vector2i(1280, 720)
	var s: float = GraphicsManager.get_planar_scale()
	_sub_viewport.size = Vector2i(
		maxi(160, int(root_size.x * s)),
		maxi(90, int(root_size.y * s))
	)


func _process(_delta: float) -> void:
	if main_camera == null:
		main_camera = get_viewport().get_camera_3d()
	if main_camera == null or _refl_camera == null:
		return

	# Cull off-screen planar reflections so distant zones cost 0 GPU time!
	var active_range: float = water_size.x * 0.75 + 11.0
	if absf(main_camera.global_position.x - global_position.x) > active_range:
		_sub_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
		return
	_sub_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS

	_refl_camera.fov = main_camera.fov
	_refl_camera.near = main_camera.near
	_refl_camera.far = main_camera.far
	if main_camera.environment != null:
		_refl_camera.environment = main_camera.environment

	var plane_y: float = global_position.y
	var cam_tf: Transform3D = main_camera.global_transform
	var cam_pos: Vector3 = cam_tf.origin
	var mirrored_pos := Vector3(cam_pos.x, 2.0 * plane_y - cam_pos.y, cam_pos.z)

	# Mirror camera forward direction across Y = plane_y while keeping right horizontal
	var fwd: Vector3 = -cam_tf.basis.z
	var mirrored_fwd := Vector3(fwd.x, -fwd.y, fwd.z).normalized()
	var target_pt: Vector3 = mirrored_pos + mirrored_fwd * 10.0

	_refl_camera.global_position = mirrored_pos
	_refl_camera.look_at(target_pt, Vector3.UP)
