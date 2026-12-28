class_name SquadMemberController
extends CharacterBody3D

# UNBOUND — 2.5D Dollhouse Squad Member Controller (Keyboard + Multi-Touch Mobile)
# Features: variable jump + coyote time + jump buffer, shallow Z-lane depth, crouch under giant
# furniture, grab & push crates, dynamic colored lantern + HDR glow, live squad profile swap,
# diegetic "Hey!" ping ring, procedural limb/lantern animation, and dynamic contact shadow.

signal profile_changed(profile: Dictionary)
signal ping_emitted(world_pos: Vector3, color: Color)

@export var move_speed: float = 3.35
@export var crouch_speed: float = 1.65
@export var push_speed: float = 1.55
@export var z_speed: float = 2.25
@export var jump_velocity: float = 6.35
@export var gravity: float = 17.5
@export var z_min: float = -1.55
@export var z_max: float = 1.50
@export var squad_index: int = 0

# External virtual touch input (written by TouchHUD)
var touch_move: Vector2 = Vector2.ZERO
var touch_jump_held: bool = false
var touch_crouch_held: bool = false
var touch_grab_held: bool = false

var is_crouching: bool = false
var lantern_on: bool = true
var _coyote_timer: float = 0.0
var _jump_buffer_timer: float = 0.0
var _was_on_floor: bool = true
var _facing_angle: float = PI * 0.5
var _walk_cycle: float = 0.0
var _lantern_swing: float = 0.0
var _grabbed_crate: RigidBody3D = null
var _grab_offset_x: float = 0.0

var _col_shape: CollisionShape3D
var _visual_root: Node3D
var _body_pivot: Node3D
var _head_pivot: Node3D
var _left_leg: Node3D
var _right_leg: Node3D
var _left_arm: Node3D
var _right_arm: Node3D
var _lantern_pivot: Node3D
var _lantern_light: OmniLight3D
var _cloak_mat: ShaderMaterial
var _lantern_mat: ShaderMaterial
var _contact_shadow: MeshInstance3D
var _ground_ray: RayCast3D
var _ceiling_ray: RayCast3D
var _grab_area: Area3D


func _ready() -> void:
	collision_layer = 2
	collision_mask = 1 | 4
	_build_collision_and_rays()
	_build_visual_rig()
	_build_contact_shadow()
	apply_squad_profile(squad_index)


func _build_collision_and_rays() -> void:
	_col_shape = CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.21
	cap.height = 0.84
	_col_shape.shape = cap
	_col_shape.position = Vector3(0.0, 0.42, 0.0)
	add_child(_col_shape)

	_ground_ray = RayCast3D.new()
	_ground_ray.position = Vector3(0.0, 0.25, 0.0)
	_ground_ray.target_position = Vector3(0.0, -3.2, 0.0)
	_ground_ray.collision_mask = 1 | 4
	add_child(_ground_ray)

	_ceiling_ray = RayCast3D.new()
	_ceiling_ray.position = Vector3(0.0, 0.35, 0.0)
	_ceiling_ray.target_position = Vector3(0.0, 0.62, 0.0)
	_ceiling_ray.collision_mask = 1
	add_child(_ceiling_ray)

	_grab_area = Area3D.new()
	_grab_area.collision_layer = 0
	_grab_area.collision_mask = 4
	var grab_col := CollisionShape3D.new()
	var grab_box := BoxShape3D.new()
	grab_box.size = Vector3(0.95, 0.72, 0.78)
	grab_col.shape = grab_box
	grab_col.position = Vector3(0.0, 0.42, 0.0)
	_grab_area.add_child(grab_col)
	add_child(_grab_area)


func _build_visual_rig() -> void:
	_visual_root = Node3D.new()
	_visual_root.name = "VisualRoot"
	add_child(_visual_root)

	var kid_scene: PackedScene = load("res://assets/models/squad_kid.glb")
	if kid_scene:
		var inst: Node = kid_scene.instantiate()
		_visual_root.add_child(inst)
		UnboundMaterials.upgrade_scene_materials(inst, 0.2)
		_body_pivot = inst.find_child("BodyPivot", true, false) as Node3D
		_head_pivot = inst.find_child("HeadPivot", true, false) as Node3D
		_left_leg = inst.find_child("LeftLeg", true, false) as Node3D
		_right_leg = inst.find_child("RightLeg", true, false) as Node3D
		_left_arm = inst.find_child("LeftArm", true, false) as Node3D
		_right_arm = inst.find_child("RightArm", true, false) as Node3D
		_lantern_pivot = inst.find_child("LanternPivot", true, false) as Node3D

	# Warm/colored practical point light hanging right from the child's storm lantern!
	_lantern_light = OmniLight3D.new()
	_lantern_light.name = "LanternOmniLight"
	_lantern_light.omni_range = 6.2
	_lantern_light.omni_attenuation = 1.65
	_lantern_light.light_energy = 2.65
	_lantern_light.shadow_enabled = false
	if _lantern_pivot:
		_lantern_light.position = Vector3(0.0, -0.10, 0.04)
		_lantern_pivot.add_child(_lantern_light)
	else:
		_lantern_light.position = Vector3(0.18, 0.45, 0.12)
		_visual_root.add_child(_lantern_light)


func _build_contact_shadow() -> void:
	_contact_shadow = MeshInstance3D.new()
	_contact_shadow.name = "ContactShadow"
	var quad := PlaneMesh.new()
	quad.size = Vector2(0.76, 0.64)
	_contact_shadow.mesh = quad
	_contact_shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/contact_shadow_decal.gdshader")
	_contact_shadow.material_override = mat
	_contact_shadow.top_level = true
	add_child(_contact_shadow)


func apply_squad_profile(index: int) -> void:
	squad_index = posmod(index, SquadProfiles.count())
	var prof: Dictionary = SquadProfiles.get_profile(squad_index)
	_cloak_mat = UnboundMaterials.make_pbr(
		"fabric_cloak",
		prof["cloak_color"] * 0.88,
		Vector2(1.0, 1.0),
		prof["wetness"] * 0.65,
		prof["rim_color"],
		0.30,
		3.8,
		0.08,
		true
	)
	_lantern_mat = UnboundMaterials.make_glowing_fire(
		prof["lantern_core"],
		prof["lantern_color"],
		7.0,
		6.8
	)
	_apply_character_materials(_visual_root)
	if _lantern_light:
		_lantern_light.light_color = prof["lantern_color"]
	profile_changed.emit(prof)


func _apply_character_materials(node: Node) -> void:
	for child in node.get_children():
		if child is MeshInstance3D:
			var mi := child as MeshInstance3D
			if mi.mesh:
				for s in range(mi.mesh.get_surface_count()):
					var orig: Material = mi.mesh.surface_get_material(s)
					if orig == null:
						continue
					var mname := orig.resource_name.to_lower()
					if mname.contains("cloak"):
						mi.set_surface_override_material(s, _cloak_mat)
					elif mname.contains("lantern_glow"):
						mi.set_surface_override_material(s, _lantern_mat)
					elif mname.contains("void_face"):
						mi.set_surface_override_material(s, UnboundMaterials.make_void_black())
					elif mname.contains("eye_glow"):
						mi.set_surface_override_material(s, UnboundMaterials.make_eye_glow())
		_apply_character_materials(child)


func trigger_jump_input() -> void:
	_jump_buffer_timer = 0.14


func toggle_lantern() -> void:
	lantern_on = not lantern_on
	if _lantern_light:
		_lantern_light.visible = lantern_on
	if _lantern_mat:
		_lantern_mat.set_shader_parameter("hdr_energy", 8.8 if lantern_on else 0.15)


func emit_ping() -> void:
	var prof: Dictionary = SquadProfiles.get_profile(squad_index)
	var col: Color = prof["lantern_color"]
	ping_emitted.emit(global_position + Vector3(0.0, 0.55, 0.0), col)
	_spawn_ping_ring(col)


func _spawn_ping_ring(col: Color) -> void:
	var ring := MeshInstance3D.new()
	var torus := TorusMesh.new()
	torus.inner_radius = 0.34
	torus.outer_radius = 0.42
	ring.mesh = torus
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = Color(col.r, col.g, col.b, 0.92)
	mat.emission_enabled = true
	mat.emission = col
	mat.emission_energy_multiplier = 4.0
	ring.material_override = mat
	ring.top_level = true
	ring.global_position = global_position + Vector3(0.0, 0.62, 0.0)
	ring.rotation.x = PI * 0.5
	get_tree().current_scene.add_child(ring)

	var tw := ring.create_tween().set_parallel(true)
	tw.tween_property(ring, "scale", Vector3(4.6, 4.6, 4.6), 0.55).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	tw.tween_property(mat, "albedo_color:a", 0.0, 0.55)
	tw.chain().tween_callback(ring.queue_free)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("jump"):
		trigger_jump_input()
	elif event.is_action_pressed("lantern"):
		toggle_lantern()
	elif event.is_action_pressed("ping"):
		emit_ping()
	elif event.is_action_pressed("cycle_character"):
		apply_squad_profile(squad_index + 1)


func _physics_process(delta: float) -> void:
	# Combine keyboard + virtual multi-touch stick cleanly
	var kb_x: float = Input.get_axis("move_left", "move_right")
	var kb_z: float = Input.get_axis("move_up", "move_down")
	var input_x: float = clamp(kb_x + touch_move.x, -1.0, 1.0)
	var input_z: float = clamp(kb_z + touch_move.y, -1.0, 1.0)

	# Crouch state (stay crouched if under giant bed!)
	var want_crouch: bool = Input.is_action_pressed("crouch") or touch_crouch_held
	if not want_crouch and is_crouching and _ceiling_ray.is_colliding():
		want_crouch = true
	_set_crouch(want_crouch)

	# Grab / Push crate mechanic
	var want_grab: bool = (Input.is_action_pressed("grab") or touch_grab_held) and not is_crouching and is_on_floor()
	_handle_crate_grab(want_grab, input_x)

	# Coyote time & Jump buffering for crisp touchscreen platforming
	if is_on_floor():
		_coyote_timer = 0.13
	else:
		_coyote_timer = max(0.0, _coyote_timer - delta)
		velocity.y -= gravity * delta

	if _jump_buffer_timer > 0.0:
		_jump_buffer_timer = max(0.0, _jump_buffer_timer - delta)
		if _coyote_timer > 0.0 and not is_crouching and _grabbed_crate == null:
			velocity.y = jump_velocity
			_coyote_timer = 0.0
			_jump_buffer_timer = 0.0

	# Variable jump cut when releasing early
	var jump_held: bool = Input.is_action_pressed("jump") or touch_jump_held
	if not jump_held and velocity.y > 2.4:
		velocity.y = lerpf(velocity.y, 2.2, clamp(delta * 12.0, 0.0, 1.0))

	var speed_x: float = push_speed if _grabbed_crate != null else (crouch_speed if is_crouching else move_speed)
	var accel: float = 16.0 if is_on_floor() else 8.5
	velocity.x = move_toward(velocity.x, input_x * speed_x, accel * delta)
	velocity.z = move_toward(velocity.z, (0.0 if _grabbed_crate != null else input_z * z_speed), accel * delta)

	move_and_slide()

	# Keep inside 2.5D diorama playable Z corridor
	if global_position.z < z_min:
		global_position.z = z_min
		velocity.z = max(0.0, velocity.z)
	elif global_position.z > z_max:
		global_position.z = z_max
		velocity.z = min(0.0, velocity.z)

	# Sync grabbed crate gently beside player
	if _grabbed_crate != null:
		var target_crate_x: float = global_position.x + _grab_offset_x
		var dx: float = target_crate_x - _grabbed_crate.global_position.x
		_grabbed_crate.linear_velocity.x = clamp(dx * 12.0, -push_speed * 1.3, push_speed * 1.3)
		_grabbed_crate.linear_velocity.z = 0.0

	# Respawn gently if player jumps off rooftop edge into chasm
	if global_position.y < -6.0:
		global_position = Vector3(-1.5, 0.6, 0.0)
		velocity = Vector3.ZERO

	_was_on_floor = is_on_floor()
	_animate_character(delta, input_x, input_z)
	_update_contact_shadow()


func _set_crouch(crouch_active: bool) -> void:
	if crouch_active == is_crouching:
		return
	is_crouching = crouch_active
	var cap := _col_shape.shape as CapsuleShape3D
	if cap:
		cap.height = 0.50 if is_crouching else 0.84
		_col_shape.position.y = 0.25 if is_crouching else 0.42


func _handle_crate_grab(want_grab: bool, input_x: float) -> void:
	if not want_grab:
		_grabbed_crate = null
		return
	if _grabbed_crate == null:
		for body in _grab_area.get_overlapping_bodies():
			if body is RigidBody3D and body.is_in_group("pushable"):
				_grabbed_crate = body as RigidBody3D
				_grab_offset_x = signf(_grabbed_crate.global_position.x - global_position.x)
				if absf(_grab_offset_x) < 0.1:
					_grab_offset_x = 1.0 if input_x >= 0.0 else -1.0
				_grab_offset_x *= 0.72
				break


func _animate_character(delta: float, input_x: float, input_z: float) -> void:
	var horiz_speed: float = Vector2(velocity.x, velocity.z).length()
	if _grabbed_crate != null:
		_facing_angle = PI * 0.5 if _grab_offset_x > 0.0 else -PI * 0.5
	elif horiz_speed > 0.18:
		_facing_angle = atan2(velocity.x, velocity.z)

	_visual_root.rotation.y = lerp_angle(_visual_root.rotation.y, _facing_angle, clamp(delta * 11.0, 0.0, 1.0))

	if is_on_floor() and horiz_speed > 0.12:
		_walk_cycle += delta * horiz_speed * 3.8
	else:
		_walk_cycle = lerpf(_walk_cycle, 0.0, clamp(delta * 6.0, 0.0, 1.0))

	var stride: float = sin(_walk_cycle) * clamp(horiz_speed / move_speed, 0.0, 1.0)
	var bob: float = absf(cos(_walk_cycle)) * 0.032 * clamp(horiz_speed / move_speed, 0.0, 1.0)

	if _left_leg and _right_leg:
		if is_on_floor():
			_left_leg.rotation.x = stride * 0.65
			_right_leg.rotation.x = -stride * 0.65
		else:
			_left_leg.rotation.x = lerpf(_left_leg.rotation.x, 0.55, delta * 10.0)
			_right_leg.rotation.x = lerpf(_right_leg.rotation.x, -0.35, delta * 10.0)

	if _body_pivot:
		var target_y: float = (0.14 if is_crouching else 0.24) + bob
		var target_lean: float = 0.42 if is_crouching else (0.12 * clamp(horiz_speed / move_speed, 0.0, 1.0))
		if _grabbed_crate != null:
			target_lean = 0.28
		_body_pivot.position.y = lerpf(_body_pivot.position.y, target_y, clamp(delta * 12.0, 0.0, 1.0))
		_body_pivot.rotation.x = lerpf(_body_pivot.rotation.x, target_lean, clamp(delta * 10.0, 0.0, 1.0))

	if _left_arm and _right_arm:
		if _grabbed_crate != null:
			_left_arm.rotation.x = lerpf(_left_arm.rotation.x, -1.25, delta * 12.0)
			_right_arm.rotation.x = lerpf(_right_arm.rotation.x, -1.15, delta * 12.0)
		else:
			_left_arm.rotation.x = -stride * 0.48
			_right_arm.rotation.x = -0.32 + stride * 0.18  # Right hand holds lantern forward!

	# Pendulum swing + subtle warm flame flicker on storm lantern
	if _lantern_pivot:
		var target_swing: float = clamp(-velocity.x * 0.09, -0.45, 0.45) + sin(Time.get_ticks_msec() * 0.004) * 0.05
		_lantern_swing = lerpf(_lantern_swing, target_swing, clamp(delta * 7.5, 0.0, 1.0))
		_lantern_pivot.rotation.z = _lantern_swing

	if _lantern_light and lantern_on:
		var t: float = Time.get_ticks_msec() * 0.001
		_lantern_light.light_energy = 1.65 + sin(t * 7.3) * 0.16 + cos(t * 15.1) * 0.08


func _update_contact_shadow() -> void:
	if _contact_shadow == null or _ground_ray == null:
		return
	if _ground_ray.is_colliding():
		var hit: Vector3 = _ground_ray.get_collision_point()
		var dist: float = max(0.0, global_position.y - hit.y)
		_contact_shadow.visible = true
		_contact_shadow.global_position = Vector3(global_position.x, hit.y + 0.018, global_position.z)
		var spread: float = 1.0 + dist * 0.35
		_contact_shadow.scale = Vector3(spread, 1.0, spread)
		var mat := _contact_shadow.material_override as ShaderMaterial
		if mat:
			mat.set_shader_parameter("opacity", clamp(0.86 - dist * 0.34, 0.0, 0.86))
	else:
		_contact_shadow.visible = false
