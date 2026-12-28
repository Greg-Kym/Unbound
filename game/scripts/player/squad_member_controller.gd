class_name SquadMemberController
extends CharacterBody3D

# UNBOUND — Phase 2 Hero Co-op Squad Controller
# Supports:
#   - 4 distinct sculpted Blender characters (Ember, Moss, Rust, Ash) with articulated hips/knees/arms/lantern
#   - Ledge Grab & Mantle Climb (auto-mantles crates, chimney ledges & platforms!)
#   - Co-op Crouch-Boost (jump onto a crouched teammate's shoulders to launch high!)
#   - Co-op Hand-Hold & Ledge Pull-Up (hold GRAB near a friend to clasp hands or pull them up!)
#   - Solo AI Companion Mode (AI buddy follows, holds hands & crouches to boost you on "Hey!" ping!)
#   - 2–4 Player Local Wi-Fi LAN Network Sync (20 Hz smooth interpolation + reliable co-op RPCs)

signal profile_changed(profile: Dictionary)
signal ping_emitted(world_pos: Vector3, color: Color)

@export var move_speed: float = 3.45
@export var crouch_speed: float = 1.65
@export var push_speed: float = 1.60
@export var z_speed: float = 2.25
@export var jump_velocity: float = 6.55
@export var gravity: float = 17.8
@export var z_min: float = -1.45
@export var z_max: float = 1.40
@export var squad_index: int = 0
@export var owner_peer_id: int = 1
@export var is_ai_buddy: bool = false

# Touch inputs (written by TouchHUD only for the locally controlled player)
var touch_move: Vector2 = Vector2.ZERO
var touch_jump_held: bool = false
var touch_crouch_held: bool = false
var touch_grab_held: bool = false

var is_crouching: bool = false
var lantern_on: bool = true
var input_enabled: bool = true

var _coyote_timer: float = 0.0
var _jump_buffer_timer: float = 0.0
var _facing_angle: float = PI * 0.5
var _walk_cycle: float = 0.0
var _idle_time: float = 0.0
var _lantern_swing: float = 0.0
var _boost_cooldown: float = 0.0
var _mantle_cooldown: float = 0.0
var _sync_timer: float = 0.0

var _grabbed_crate: RigidBody3D = null
var _grab_offset_x: float = 0.0
var _held_can: DistractorCan = null
var _step_sfx_timer: float = 0.0
var _hand_hold_partner: SquadMemberController = null
var _hand_tether_mesh: MeshInstance3D = null

# AI Buddy state (active in Solo + AI Buddy mode)
var ai_follow_target: SquadMemberController = null
var _ai_boost_spot: Vector3 = Vector3.ZERO
var _ai_boost_timer: float = 0.0

# Remote interpolation targets (when controlled by another LAN peer)
var _net_target_pos: Vector3 = Vector3.ZERO
var _net_target_vel: Vector3 = Vector3.ZERO
var _net_target_facing: float = PI * 0.5
var _net_on_floor: bool = true

# Rig & Skeletal AnimationPlayer references
var _col_shape: CollisionShape3D
var _visual_root: Node3D
var _current_model: Node3D = null
var _anim_player: AnimationPlayer = null
var _current_anim: String = ""
var _body_pivot: Node3D
var _head_pivot: Node3D
var _left_leg: Node3D
var _right_leg: Node3D
var _left_knee: Node3D
var _right_knee: Node3D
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


func is_locally_controlled() -> bool:
	if is_ai_buddy:
		return false
	return owner_peer_id == NetworkManager.get_local_peer_id()


func is_hidden_under_cover() -> bool:
	return is_crouching and _ceiling_ray != null and _ceiling_ray.is_colliding()


func is_cranking_requested() -> bool:
	if is_ai_buddy:
		return true
	if is_locally_controlled():
		return Input.is_action_pressed("grab") or touch_grab_held
	return false


func _ready() -> void:
	add_to_group("squad_members")
	collision_layer = 2
	collision_mask = 1 | 4
	_net_target_pos = global_position
	_build_collision_and_rays()
	_build_visual_containers()
	_build_contact_shadow()
	_build_hand_tether()
	apply_squad_profile(squad_index)


func _build_collision_and_rays() -> void:
	_col_shape = CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.21
	cap.height = 0.88
	_col_shape.shape = cap
	_col_shape.position = Vector3(0.0, 0.44, 0.0)
	add_child(_col_shape)

	_ground_ray = RayCast3D.new()
	_ground_ray.position = Vector3(0.0, 0.26, 0.0)
	_ground_ray.target_position = Vector3(0.0, -3.6, 0.0)
	_ground_ray.collision_mask = 1 | 4
	add_child(_ground_ray)

	_ceiling_ray = RayCast3D.new()
	_ceiling_ray.position = Vector3(0.0, 0.36, 0.0)
	_ceiling_ray.target_position = Vector3(0.0, 0.65, 0.0)
	_ceiling_ray.collision_mask = 1
	add_child(_ceiling_ray)

	_grab_area = Area3D.new()
	_grab_area.collision_layer = 0
	_grab_area.collision_mask = 4
	var grab_col := CollisionShape3D.new()
	var grab_box := BoxShape3D.new()
	grab_box.size = Vector3(1.05, 0.78, 0.85)
	grab_col.shape = grab_box
	grab_col.position = Vector3(0.0, 0.44, 0.0)
	_grab_area.add_child(grab_col)
	add_child(_grab_area)


func _build_visual_containers() -> void:
	_visual_root = Node3D.new()
	_visual_root.name = "VisualRoot"
	add_child(_visual_root)

	_lantern_light = OmniLight3D.new()
	_lantern_light.name = "LanternOmniLight"
	_lantern_light.omni_range = 6.8
	_lantern_light.omni_attenuation = 1.55
	_lantern_light.light_energy = 1.95
	_lantern_light.shadow_enabled = false
	_lantern_light.position = Vector3(0.18, 0.46, 0.16)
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


func _build_hand_tether() -> void:
	_hand_tether_mesh = MeshInstance3D.new()
	_hand_tether_mesh.name = "HandHoldTether"
	var cyl := CylinderMesh.new()
	cyl.top_radius = 0.018
	cyl.bottom_radius = 0.018
	cyl.height = 1.0
	_hand_tether_mesh.mesh = cyl
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = Color(1.0, 0.92, 0.72, 0.55)
	mat.emission_enabled = true
	mat.emission = Color(1.0, 0.85, 0.52)
	mat.emission_energy_multiplier = 2.2
	_hand_tether_mesh.material_override = mat
	_hand_tether_mesh.top_level = true
	_hand_tether_mesh.visible = false
	add_child(_hand_tether_mesh)


func apply_squad_profile(index: int) -> void:
	squad_index = posmod(index, SquadProfiles.count())
	var prof: Dictionary = SquadProfiles.get_profile(squad_index)

	# Swap to the dedicated sculpted Blender hero model for Ember / Moss / Rust / Ash!
	if is_instance_valid(_current_model):
		_current_model.queue_free()
		_current_model = null

	var model_path: String = prof.get("model_path", "res://assets/models/kid_ember.glb")
	var kid_scene: PackedScene = load(model_path)
	if kid_scene == null:
		kid_scene = load("res://assets/models/squad_kid.glb")
	if kid_scene:
		_current_model = kid_scene.instantiate() as Node3D
		_visual_root.add_child(_current_model)
		UnboundMaterials.upgrade_scene_materials(_current_model, 0.15)
		_anim_player = _current_model.find_child("AnimationPlayer", true, false) as AnimationPlayer
		_current_anim = ""
		if _anim_player:
			for anim_name in _anim_player.get_animation_list():
				var a: Animation = _anim_player.get_animation(anim_name)
				if a and not anim_name.to_lower().contains("jump"):
					a.loop_mode = Animation.LOOP_LINEAR
		_body_pivot = _current_model.find_child("BodyPivot", true, false) as Node3D
		_head_pivot = _current_model.find_child("HeadPivot", true, false) as Node3D
		_left_leg = _current_model.find_child("LeftLeg", true, false) as Node3D
		_right_leg = _current_model.find_child("RightLeg", true, false) as Node3D
		_left_knee = _current_model.find_child("LeftLeg_Knee", true, false) as Node3D
		_right_knee = _current_model.find_child("RightLeg_Knee", true, false) as Node3D
		_left_arm = _current_model.find_child("LeftArm", true, false) as Node3D
		_right_arm = _current_model.find_child("RightArm", true, false) as Node3D
		_lantern_pivot = _current_model.find_child("LanternPivot", true, false) as Node3D

	_cloak_mat = UnboundMaterials.make_pbr(
		"fabric_cloak",
		prof["cloak_color"] * 0.90,
		Vector2(1.0, 1.0),
		prof["wetness"],
		prof["rim_color"],
		0.34,
		3.6,
		0.08,
		true
	)
	_lantern_mat = UnboundMaterials.make_glowing_fire(
		prof["lantern_core"],
		prof["lantern_color"],
		7.6,
		6.8
	)
	if _current_model:
		_apply_character_materials(_current_model)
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
	if not input_enabled:
		return
	_jump_buffer_timer = 0.14


func toggle_lantern() -> void:
	if not input_enabled:
		return
	lantern_on = not lantern_on
	_apply_lantern_visuals()


func _apply_lantern_visuals() -> void:
	if _lantern_light:
		_lantern_light.visible = lantern_on
	if _lantern_mat:
		_lantern_mat.set_shader_parameter("hdr_energy", 7.6 if lantern_on else 0.15)


func emit_ping() -> void:
	if not input_enabled:
		return
	# If holding a distractor tin can, tapping HEY/LAMP tosses it forward in an arc!
	if is_instance_valid(_held_can):
		_toss_held_can()
		return
	var prof: Dictionary = SquadProfiles.get_profile(squad_index)
	var col: Color = prof["lantern_color"]
	AudioManager.play_sfx("sfx_ping", -5.5, 0.92 + squad_index * 0.08)
	for boss in get_tree().get_nodes_in_group("boss_enemies"):
		if boss is MatronBoss:
			(boss as MatronBoss).alert_to_noise(global_position)
	if NetworkManager.mode != NetworkManager.Mode.SOLO:
		_rpc_ping.rpc(global_position + Vector3(0.0, 0.58, 0.0), col)
	else:
		_spawn_ping_ring(global_position + Vector3(0.0, 0.58, 0.0), col)
		for member in get_tree().get_nodes_in_group("squad_members"):
			if member is SquadMemberController and (member as SquadMemberController).is_ai_buddy:
				(member as SquadMemberController).command_ai_boost_at(global_position + Vector3(signf(sin(_facing_angle)) * 0.55, 0.0, 0.0))


func _toss_held_can() -> void:
	if not is_instance_valid(_held_can):
		return
	var can := _held_can
	_held_can = null
	var dir_x: float = signf(sin(_facing_angle))
	if absf(dir_x) < 0.1:
		dir_x = 1.0
	can.global_position = global_position + Vector3(dir_x * 0.45, 0.65, 0.0)
	can.throw_with_velocity(Vector3(dir_x * 6.8, 4.6, 0.0))


func command_ai_boost_at(spot: Vector3) -> void:
	_ai_boost_spot = spot
	_ai_boost_timer = 5.5


@rpc("any_peer", "call_local", "reliable")
func _rpc_ping(pos: Vector3, col: Color) -> void:
	_spawn_ping_ring(pos, col)


func _spawn_ping_ring(pos: Vector3, col: Color) -> void:
	ping_emitted.emit(pos, col)
	var ring := MeshInstance3D.new()
	var torus := TorusMesh.new()
	torus.inner_radius = 0.30
	torus.outer_radius = 0.37
	ring.mesh = torus
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = Color(col.r, col.g, col.b, 0.90)
	mat.emission_enabled = true
	mat.emission = col
	mat.emission_energy_multiplier = 4.2
	ring.material_override = mat
	ring.top_level = true
	ring.global_position = pos
	ring.rotation.x = PI * 0.5
	get_tree().current_scene.add_child(ring)

	var tw := ring.create_tween().set_parallel(true)
	tw.tween_property(ring, "scale", Vector3(4.5, 4.5, 4.5), 0.55).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	tw.tween_property(mat, "albedo_color:a", 0.0, 0.55)
	tw.chain().tween_callback(ring.queue_free)


func _unhandled_input(event: InputEvent) -> void:
	if not is_locally_controlled() or not input_enabled:
		return
	if event.is_action_pressed("jump"):
		trigger_jump_input()
	elif event.is_action_pressed("lantern"):
		toggle_lantern()
	elif event.is_action_pressed("ping"):
		emit_ping()
	elif event.is_action_pressed("cycle_character") and NetworkManager.mode == NetworkManager.Mode.SOLO:
		apply_squad_profile(squad_index + 1)


func _physics_process(delta: float) -> void:
	_idle_time += delta
	_boost_cooldown = maxf(0.0, _boost_cooldown - delta)
	_mantle_cooldown = maxf(0.0, _mantle_cooldown - delta)

	if is_ai_buddy:
		_step_ai_buddy(delta)
	elif is_locally_controlled():
		_step_local_player(delta)
	else:
		_step_remote_player(delta)

	_update_hand_tether()
	_update_contact_shadow()


func _step_local_player(delta: float) -> void:
	var input_x: float = 0.0
	var input_z: float = 0.0
	var want_crouch: bool = false
	var want_grab: bool = false
	var jump_held: bool = false

	if input_enabled:
		input_x = clamp(Input.get_axis("move_left", "move_right") + touch_move.x, -1.0, 1.0)
		input_z = clamp(Input.get_axis("move_up", "move_down") + touch_move.y, -1.0, 1.0)
		want_crouch = Input.is_action_pressed("crouch") or touch_crouch_held
		want_grab = Input.is_action_pressed("grab") or touch_grab_held
		jump_held = Input.is_action_pressed("jump") or touch_jump_held

	if not want_crouch and is_crouching and _ceiling_ray.is_colliding():
		want_crouch = true
	_set_crouch(want_crouch)

	# Co-op Hand-Hold / Ledge Pull-Up OR Pushable Crate Grab!
	_handle_grab_and_coop(want_grab and not is_crouching, input_x)

	if is_on_floor():
		_coyote_timer = 0.13
	else:
		_coyote_timer = maxf(0.0, _coyote_timer - delta)
		velocity.y -= gravity * delta

	if _jump_buffer_timer > 0.0:
		_jump_buffer_timer = maxf(0.0, _jump_buffer_timer - delta)
		if _coyote_timer > 0.0 and not is_crouching and _grabbed_crate == null:
			velocity.y = jump_velocity
			_coyote_timer = 0.0
			_jump_buffer_timer = 0.0
			_hand_hold_partner = null

	if not jump_held and velocity.y > 2.5:
		velocity.y = lerpf(velocity.y, 2.3, clamp(delta * 12.0, 0.0, 1.0))

	var speed_x: float = push_speed if _grabbed_crate != null else (crouch_speed if is_crouching else move_speed)
	var accel: float = 16.5 if is_on_floor() else 9.0
	velocity.x = move_toward(velocity.x, input_x * speed_x, accel * delta)
	velocity.z = move_toward(velocity.z, (0.0 if _grabbed_crate != null else input_z * z_speed), accel * delta)

	move_and_slide()
	_clamp_z_lane()
	_try_ledge_mantle(input_x)
	_check_crouch_boost_springboard()

	if _grabbed_crate != null:
		var target_crate_x: float = global_position.x + _grab_offset_x
		var dx: float = target_crate_x - _grabbed_crate.global_position.x
		_grabbed_crate.linear_velocity.x = clamp(dx * 12.5, -push_speed * 1.35, push_speed * 1.35)
		_grabbed_crate.linear_velocity.z = 0.0

	if is_instance_valid(_held_can):
		_held_can.global_position = global_position + Vector3(signf(sin(_facing_angle)) * 0.28, 0.48, 0.12)

	# Soft procedural footstep cadence (wood vs flooded cellar water!)
	var h_spd: float = Vector2(velocity.x, velocity.z).length()
	if is_on_floor() and h_spd > 0.6:
		_step_sfx_timer -= delta
		if _step_sfx_timer <= 0.0:
			_step_sfx_timer = 0.34 if is_crouching else 0.24
			var sfx: String = "sfx_step_water" if global_position.x > 44.0 else "sfx_step_wood"
			AudioManager.play_sfx(sfx, -14.0 if is_crouching else -9.0, randf_range(0.90, 1.12))

	if global_position.y < -6.0:
		global_position = Vector3(-0.6, 0.6, 0.15)
		velocity = Vector3.ZERO

	_animate_character(delta, is_on_floor())

	# Broadcast LAN state at 20 Hz
	if NetworkManager.mode != NetworkManager.Mode.SOLO:
		_sync_timer += delta
		if _sync_timer >= 0.05:
			_sync_timer = 0.0
			_rpc_sync_state.rpc(global_position, velocity, _facing_angle, is_crouching, lantern_on, is_on_floor())


func _step_ai_buddy(delta: float) -> void:
	# Helpful AI companion (Moss in Solo mode): follows Ember, crouches to boost when pinged, holds hands!
	var input_x: float = 0.0
	var input_z: float = 0.0
	var want_crouch: bool = false

	if _ai_boost_timer > 0.0:
		_ai_boost_timer -= delta
		var to_spot: Vector3 = _ai_boost_spot - global_position
		if Vector2(to_spot.x, to_spot.z).length() > 0.25:
			input_x = clamp(to_spot.x * 2.2, -1.0, 1.0)
			input_z = clamp(to_spot.z * 2.0, -1.0, 1.0)
		else:
			want_crouch = true
	elif is_instance_valid(ai_follow_target):
		var target_pos: Vector3 = ai_follow_target.global_position + Vector3(-0.95, 0.0, 0.18)
		var d: Vector3 = target_pos - global_position
		if absf(d.x) > 0.38:
			input_x = clamp(d.x * 1.2, -1.0, 1.0)
		if absf(d.z) > 0.25:
			input_z = clamp(d.z * 1.4, -1.0, 1.0)
		if ai_follow_target.is_crouching:
			want_crouch = true
		if is_on_floor() and d.y > 0.55 and absf(d.x) < 1.8:
			velocity.y = jump_velocity * 1.05
		# Teleport gently if hopelessly left behind
		if global_position.distance_to(ai_follow_target.global_position) > 9.0:
			global_position = ai_follow_target.global_position + Vector3(-0.8, 0.4, 0.0)

	if not want_crouch and is_crouching and _ceiling_ray.is_colliding():
		want_crouch = true
	_set_crouch(want_crouch)

	if not is_on_floor():
		velocity.y -= gravity * delta
	var spd: float = crouch_speed if is_crouching else move_speed * 0.94
	velocity.x = move_toward(velocity.x, input_x * spd, 12.0 * delta)
	velocity.z = move_toward(velocity.z, input_z * z_speed, 12.0 * delta)
	move_and_slide()
	_clamp_z_lane()
	_try_ledge_mantle(input_x)
	_animate_character(delta, is_on_floor())


func _step_remote_player(delta: float) -> void:
	global_position = global_position.lerp(_net_target_pos, clamp(delta * 14.0, 0.0, 1.0))
	velocity = _net_target_vel
	_facing_angle = lerp_angle(_facing_angle, _net_target_facing, clamp(delta * 12.0, 0.0, 1.0))
	_animate_character(delta, _net_on_floor)


@rpc("any_peer", "unreliable_ordered")
func _rpc_sync_state(pos: Vector3, vel: Vector3, facing: float, crouch: bool, lamp: bool, on_flr: bool) -> void:
	if is_locally_controlled():
		return
	_net_target_pos = pos
	_net_target_vel = vel
	_net_target_facing = facing
	_net_on_floor = on_flr
	_set_crouch(crouch)
	if lantern_on != lamp:
		lantern_on = lamp
		_apply_lantern_visuals()


func _clamp_z_lane() -> void:
	if global_position.z < z_min:
		global_position.z = z_min
		velocity.z = maxf(0.0, velocity.z)
	elif global_position.z > z_max:
		global_position.z = z_max
		velocity.z = minf(0.0, velocity.z)


func _try_ledge_mantle(input_x: float) -> void:
	# Smooth automatic ledge mantle when jumping into the lip of a crate, chimney, or bed!
	if is_on_floor() or _mantle_cooldown > 0.0 or absf(input_x) < 0.25 or velocity.y < -3.5:
		return
	var dir_x: float = signf(input_x)
	var space := get_world_3d().direct_space_state
	var chest_from := global_position + Vector3(0.0, 0.45, 0.0)
	var chest_to := chest_from + Vector3(dir_x * 0.46, 0.0, 0.0)
	var q_chest := PhysicsRayQueryParameters3D.create(chest_from, chest_to, 1 | 4)
	var hit_chest := space.intersect_ray(q_chest)
	if hit_chest.is_empty():
		return
	# Verify head clearance above the ledge
	var head_from := global_position + Vector3(0.0, 1.15, 0.0)
	var head_to := head_from + Vector3(dir_x * 0.56, 0.0, 0.0)
	var q_head := PhysicsRayQueryParameters3D.create(head_from, head_to, 1 | 4)
	if not space.intersect_ray(q_head).is_empty():
		return
	# Find exact ledge top Y
	var down_from := global_position + Vector3(dir_x * 0.48, 1.15, 0.0)
	var down_to := global_position + Vector3(dir_x * 0.48, 0.20, 0.0)
	var q_down := PhysicsRayQueryParameters3D.create(down_from, down_to, 1 | 4)
	var hit_top := space.intersect_ray(q_down)
	if hit_top.is_empty():
		return
	var top_y: float = hit_top["position"].y
	if top_y - global_position.y > 0.22 and top_y - global_position.y < 1.05:
		_mantle_cooldown = 0.45
		velocity = Vector3(dir_x * 1.4, 2.2, 0.0)
		var tw := create_tween()
		tw.tween_property(self, "global_position", Vector3(global_position.x + dir_x * 0.45, top_y + 0.04, global_position.z), 0.18).set_trans(Tween.TRANS_SINE)


func _check_crouch_boost_springboard() -> void:
	# Jump onto a crouched squadmate's shoulders to launch up onto high ledges!
	if _boost_cooldown > 0.0 or velocity.y > 1.5:
		return
	for node in get_tree().get_nodes_in_group("squad_members"):
		if node == self or not (node is SquadMemberController):
			continue
		var mate := node as SquadMemberController
		if not mate.is_crouching:
			continue
		var dx: float = absf(global_position.x - mate.global_position.x)
		var dz: float = absf(global_position.z - mate.global_position.z)
		var dy: float = global_position.y - mate.global_position.y
		if dx < 0.52 and dz < 0.52 and dy > 0.18 and dy < 0.85:
			velocity.y = jump_velocity * 1.42
			_boost_cooldown = 0.55
			var prof: Dictionary = SquadProfiles.get_profile(mate.squad_index)
			_spawn_ping_ring(mate.global_position + Vector3(0.0, 0.55, 0.0), prof["lantern_color"])
			break


func _handle_grab_and_coop(want_grab: bool, input_x: float) -> void:
	if not want_grab:
		_grabbed_crate = null
		_hand_hold_partner = null
		return

	# Priority 1: Pull up or Hold Hands with a nearby teammate!
	if _grabbed_crate == null:
		var best_mate: SquadMemberController = null
		var best_d: float = 1.45
		for node in get_tree().get_nodes_in_group("squad_members"):
			if node == self or not (node is SquadMemberController):
				continue
			var mate := node as SquadMemberController
			var d: float = global_position.distance_to(mate.global_position)
			if d < best_d:
				best_d = d
				best_mate = mate

		if best_mate != null:
			# Pull-up if friend is hanging below our ledge!
			if best_mate.global_position.y < global_position.y - 0.55:
				best_mate.receive_ledge_pull(global_position + Vector3(-signf(global_position.x - best_mate.global_position.x) * 0.45, 0.05, 0.0))
				return
			_hand_hold_partner = best_mate
			if best_mate.is_ai_buddy:
				# Gently guide buddy right beside our hand!
				var side_x: float = -0.62 if sin(_facing_angle) >= 0.0 else 0.62
				best_mate.global_position = best_mate.global_position.lerp(global_position + Vector3(side_x, 0.0, 0.08), 0.16)
			return
		else:
			_hand_hold_partner = null

	# Priority 2: Pick up a Distractor Tin Can OR Grab & Push Wooden Crate!
	if _grabbed_crate == null and _held_can == null and is_on_floor():
		for body in _grab_area.get_overlapping_bodies():
			if body is DistractorCan:
				_held_can = body as DistractorCan
				_held_can.freeze = true
				return
			if body is RigidBody3D and body.is_in_group("pushable"):
				_grabbed_crate = body as RigidBody3D
				_grab_offset_x = signf(_grabbed_crate.global_position.x - global_position.x)
				if absf(_grab_offset_x) < 0.1:
					_grab_offset_x = 1.0 if input_x >= 0.0 else -1.0
				_grab_offset_x *= 0.74
				break


func receive_ledge_pull(dest: Vector3) -> void:
	if NetworkManager.mode != NetworkManager.Mode.SOLO and not is_locally_controlled():
		_rpc_receive_ledge_pull.rpc_id(owner_peer_id, dest)
		return
	var tw := create_tween()
	tw.tween_property(self, "global_position", dest, 0.28).set_trans(Tween.TRANS_SINE)


@rpc("any_peer", "reliable")
func _rpc_receive_ledge_pull(dest: Vector3) -> void:
	var tw := create_tween()
	tw.tween_property(self, "global_position", dest, 0.28).set_trans(Tween.TRANS_SINE)


func _set_crouch(crouch_active: bool) -> void:
	if crouch_active == is_crouching:
		return
	is_crouching = crouch_active
	var cap := _col_shape.shape as CapsuleShape3D
	if cap:
		cap.height = 0.52 if is_crouching else 0.88
		_col_shape.position.y = 0.26 if is_crouching else 0.44


func _animate_character(delta: float, grounded: bool) -> void:
	var horiz_speed: float = Vector2(velocity.x, velocity.z).length()
	if is_locally_controlled() or is_ai_buddy:
		if _grabbed_crate != null:
			_facing_angle = PI * 0.5 if _grab_offset_x > 0.0 else -PI * 0.5
		elif horiz_speed > 0.18:
			_facing_angle = atan2(velocity.x, velocity.z)

	_visual_root.rotation.y = lerp_angle(_visual_root.rotation.y, _facing_angle, clamp(delta * 11.0, 0.0, 1.0))

	# Priority: Drive TRUE skinned Skeleton3D AnimationPlayer clips with smooth crossfading!
	if is_instance_valid(_anim_player):
		var target_clip := "Idle"
		var speed_scale := 1.0
		if not grounded:
			target_clip = "Jump"
		elif is_crouching:
			if horiz_speed > 0.20:
				target_clip = "CrouchWalk"
				speed_scale = clampf(horiz_speed / crouch_speed, 0.75, 1.4)
			else:
				target_clip = "CrouchIdle"
		elif _hand_hold_partner != null and horiz_speed > 0.20:
			target_clip = "HoldHands"
			speed_scale = clampf(horiz_speed / (move_speed * 0.7), 0.75, 1.35)
		elif horiz_speed > move_speed * 0.72:
			target_clip = "Run"
			speed_scale = clampf(horiz_speed / move_speed, 0.85, 1.35)
		elif horiz_speed > 0.18:
			target_clip = "Walk"
			speed_scale = clampf(horiz_speed / (move_speed * 0.65), 0.75, 1.45)

		if _anim_player.has_animation(target_clip):
			if _current_anim != target_clip:
				_current_anim = target_clip
				_anim_player.play(target_clip, 0.16)
			_anim_player.speed_scale = speed_scale

		if _lantern_light and lantern_on:
			_lantern_light.light_energy = 1.95 + sin(_idle_time * 7.3) * 0.18 + cos(_idle_time * 15.1) * 0.09
		return

	if grounded and horiz_speed > 0.12:
		_walk_cycle += delta * horiz_speed * 3.8
	else:
		_walk_cycle = lerpf(_walk_cycle, 0.0, clamp(delta * 6.0, 0.0, 1.0))

	var move_ratio: float = clamp(horiz_speed / move_speed, 0.0, 1.0)
	var stride: float = sin(_walk_cycle) * move_ratio
	var bob: float = absf(cos(_walk_cycle)) * 0.036 * move_ratio + sin(_idle_time * 2.2) * 0.008

	if _left_leg and _right_leg:
		if grounded:
			_left_leg.rotation.x = stride * 0.62
			_right_leg.rotation.x = -stride * 0.62
			if _left_knee and _right_knee:
				_left_knee.rotation.x = maxf(0.0, -stride) * 0.55 + (0.45 if is_crouching else 0.0)
				_right_knee.rotation.x = maxf(0.0, stride) * 0.55 + (0.45 if is_crouching else 0.0)
		else:
			_left_leg.rotation.x = lerpf(_left_leg.rotation.x, 0.52, delta * 10.0)
			_right_leg.rotation.x = lerpf(_right_leg.rotation.x, -0.32, delta * 10.0)

	if _body_pivot:
		var target_y: float = (0.16 if is_crouching else 0.27) + bob
		var target_lean: float = 0.46 if is_crouching else (0.14 * move_ratio)
		if _grabbed_crate != null:
			target_lean = 0.30
		_body_pivot.position.y = lerpf(_body_pivot.position.y, target_y, clamp(delta * 12.0, 0.0, 1.0))
		_body_pivot.rotation.x = lerpf(_body_pivot.rotation.x, target_lean, clamp(delta * 10.0, 0.0, 1.0))
		# Subtle side-to-side waddle roll
		_body_pivot.rotation.z = sin(_walk_cycle) * 0.05 * move_ratio

	if _head_pivot:
		_head_pivot.rotation.x = -0.22 if is_crouching else sin(_idle_time * 1.4) * 0.04

	if _left_arm and _right_arm:
		if _grabbed_crate != null:
			_left_arm.rotation.x = lerpf(_left_arm.rotation.x, -1.25, delta * 12.0)
			_right_arm.rotation.x = lerpf(_right_arm.rotation.x, -1.15, delta * 12.0)
		elif _hand_hold_partner != null:
			_left_arm.rotation.x = lerpf(_left_arm.rotation.x, -0.75, delta * 10.0)
			_right_arm.rotation.x = -0.36 + stride * 0.16
		else:
			_left_arm.rotation.x = -stride * 0.52
			_right_arm.rotation.x = -0.36 + stride * 0.18

	if _lantern_pivot:
		var target_swing: float = clamp(-velocity.x * 0.09, -0.45, 0.45) + sin(_idle_time * 3.2) * 0.05
		_lantern_swing = lerpf(_lantern_swing, target_swing, clamp(delta * 7.5, 0.0, 1.0))
		_lantern_pivot.rotation.z = _lantern_swing

	if _lantern_light and lantern_on:
		_lantern_light.light_energy = 1.85 + sin(_idle_time * 7.3) * 0.18 + cos(_idle_time * 15.1) * 0.09


func _update_hand_tether() -> void:
	if _hand_tether_mesh == null:
		return
	if is_instance_valid(_hand_hold_partner):
		var a: Vector3 = global_position + Vector3(0.0, 0.44, 0.05)
		var b: Vector3 = _hand_hold_partner.global_position + Vector3(0.0, 0.44, 0.05)
		var dist: float = a.distance_to(b)
		if dist > 0.08 and dist < 2.2:
			_hand_tether_mesh.visible = true
			_hand_tether_mesh.global_position = (a + b) * 0.5
			_hand_tether_mesh.scale = Vector3(1.0, dist, 1.0)
			var dir: Vector3 = (b - a).normalized()
			var up_axis := Vector3.FORWARD if absf(dir.dot(Vector3.UP)) > 0.98 else Vector3.UP
			_hand_tether_mesh.look_at(b, up_axis)
			_hand_tether_mesh.rotate_object_local(Vector3.RIGHT, PI * 0.5)
			return
	_hand_tether_mesh.visible = false


func _update_contact_shadow() -> void:
	if _contact_shadow == null or _ground_ray == null:
		return
	if _ground_ray.is_colliding():
		var hit: Vector3 = _ground_ray.get_collision_point()
		var dist: float = maxf(0.0, global_position.y - hit.y)
		_contact_shadow.visible = true
		_contact_shadow.global_position = Vector3(global_position.x, hit.y + 0.018, global_position.z)
		var spread: float = 1.0 + dist * 0.32
		_contact_shadow.scale = Vector3(spread, 1.0, spread)
		var mat := _contact_shadow.material_override as ShaderMaterial
		if mat:
			mat.set_shader_parameter("opacity", clamp(0.88 - dist * 0.34, 0.0, 0.88))
	else:
		_contact_shadow.visible = false
