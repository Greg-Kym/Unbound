class_name MatronBoss
extends Node3D

# UNBOUND — Chapter 1 Boss AI: THE MATRON
# Host-authoritative stealth patrol, sweeping volumetric brass-green lantern cone,
# noise investigation (tossed tin cans / loud pings), chase & reach lunge, and checkpoint respawn.

signal player_caught(member: SquadMemberController)
signal step_thud(world_pos: Vector3)

enum State {
	PATROL = 0,
	INVESTIGATE = 1,
	CHASE = 2,
}

@export var patrol_min_x: float = 12.5
@export var patrol_max_x: float = 36.5
@export var patrol_speed: float = 1.65
@export var chase_speed: float = 3.25
@export var beam_reach: float = 5.8
@export var catch_distance: float = 1.45

var state: State = State.PATROL
var _facing: float = -1.0  # -1 = facing left, +1 = facing right
var _patrol_dir: float = -1.0
var _investigate_x: float = 20.0
var _state_timer: float = 0.0
var _walk_phase: float = 0.0
var _prev_step_sign: float = 1.0
var _chase_target: SquadMemberController = null
var _sync_timer: float = 0.0

var _model_root: Node3D
var _torso: Node3D
var _head: Node3D
var _left_arm: Node3D
var _right_arm: Node3D
var _left_leg: Node3D
var _right_leg: Node3D
var _lantern_piv: Node3D
var _beam_light: SpotLight3D
var _beam_cone: MeshInstance3D
var _beam_mat: ShaderMaterial

var _net_pos: Vector3 = Vector3.ZERO
var _net_facing: float = -1.0


func _ready() -> void:
	add_to_group("boss_enemies")
	_net_pos = global_position
	_build_visual_rig()


func _build_visual_rig() -> void:
	_model_root = Node3D.new()
	_model_root.name = "MatronVisual"
	add_child(_model_root)

	var scene: PackedScene = load("res://assets/models/the_matron.glb")
	if scene:
		var inst := scene.instantiate() as Node3D
		_model_root.add_child(inst)
		UnboundMaterials.upgrade_scene_materials(inst, 0.08)
		_torso = inst.find_child("TorsoPivot", true, false) as Node3D
		_head = inst.find_child("HeadPivot", true, false) as Node3D
		_left_arm = inst.find_child("LeftArm", true, false) as Node3D
		_right_arm = inst.find_child("RightArm", true, false) as Node3D
		_left_leg = inst.find_child("LeftLeg", true, false) as Node3D
		_right_leg = inst.find_child("RightLeg", true, false) as Node3D
		_lantern_piv = inst.find_child("BossLanternPivot", true, false) as Node3D

	# Sweeping Volumetric Brass-Green Lantern Spotlight + Dust Cone (balanced moody energy — never neon red washout!)
	var beam_anchor := Node3D.new()
	beam_anchor.name = "LanternBeamAnchor"
	if _lantern_piv:
		beam_anchor.position = Vector3(0.0, -0.54, 0.0)
		_lantern_piv.add_child(beam_anchor)
	else:
		beam_anchor.position = Vector3(0.0, 2.2, 1.4)
		_model_root.add_child(beam_anchor)

	_beam_light = SpotLight3D.new()
	_beam_light.light_color = Color("#C9DE76")
	_beam_light.light_energy = 3.2
	_beam_light.spot_range = 9.5
	_beam_light.spot_angle = 28.0
	_beam_light.rotation_degrees = Vector3(-28.0, 180.0, 0.0)
	beam_anchor.add_child(_beam_light)

	_beam_cone = MeshInstance3D.new()
	var cone := CylinderMesh.new()
	cone.top_radius = 0.22
	cone.bottom_radius = 2.15
	cone.height = 5.8
	cone.radial_segments = 18
	cone.cap_top = false
	cone.cap_bottom = false
	_beam_cone.mesh = cone
	_beam_cone.layers = 1 << 2
	_beam_cone.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_beam_mat = UnboundMaterials.make_volumetric_shaft(Color("#C9DE76"), 0.44, 2.2)
	_beam_cone.material_override = _beam_mat
	_beam_cone.position = Vector3(0.0, -1.25, 2.45)
	_beam_cone.rotation_degrees = Vector3(62.0, 0.0, 0.0)
	beam_anchor.add_child(_beam_cone)


func alert_to_noise(world_pos: Vector3) -> void:
	if not NetworkManager.is_host_or_solo():
		return
	if absf(world_pos.x - global_position.x) > 15.0:
		return
	if state == State.CHASE:
		return
	state = State.INVESTIGATE
	_investigate_x = clampf(world_pos.x, patrol_min_x, patrol_max_x)
	_state_timer = 5.5
	AudioManager.play_sfx("sfx_matron_alert", -5.0, 0.92)
	_update_beam_mood()


func reset_to_patrol(x_pos: float) -> void:
	global_position.x = x_pos
	state = State.PATROL
	_chase_target = null
	_state_timer = 0.0
	_update_beam_mood()


func _physics_process(delta: float) -> void:
	if NetworkManager.is_host_or_solo():
		_step_ai(delta)
		if NetworkManager.mode == NetworkManager.Mode.LAN_HOST:
			_sync_timer += delta
			if _sync_timer >= 0.06:
				_sync_timer = 0.0
				_rpc_sync_boss.rpc(global_position, _facing, int(state))
	else:
		global_position = global_position.lerp(_net_pos, clamp(delta * 10.0, 0.0, 1.0))
		_facing = lerpf(_facing, _net_facing, clamp(delta * 8.0, 0.0, 1.0))

	_animate_matron(delta)


func _step_ai(delta: float) -> void:
	var spotted := _scan_for_visible_player()
	if spotted != null:
		if state != State.CHASE:
			AudioManager.play_sfx("sfx_matron_alert", -2.5, 1.05)
		state = State.CHASE
		_chase_target = spotted
		_state_timer = 3.2
		_update_beam_mood()

	var move_dir: float = 0.0
	var spd: float = patrol_speed

	match state:
		State.PATROL:
			move_dir = _patrol_dir
			if global_position.x <= patrol_min_x:
				_patrol_dir = 1.0
			elif global_position.x >= patrol_max_x:
				_patrol_dir = -1.0
			_facing = _patrol_dir

		State.INVESTIGATE:
			var dx: float = _investigate_x - global_position.x
			if absf(dx) > 0.65:
				move_dir = signf(dx)
				_facing = move_dir
				spd = patrol_speed * 1.25
			else:
				_state_timer -= delta
				if _state_timer <= 0.0:
					state = State.PATROL
					_update_beam_mood()

		State.CHASE:
			spd = chase_speed
			_state_timer -= delta
			if is_instance_valid(_chase_target) and not _chase_target.is_hidden_under_cover():
				var dx_c: float = _chase_target.global_position.x - global_position.x
				_facing = signf(dx_c) if absf(dx_c) > 0.1 else _facing
				move_dir = _facing
				if absf(dx_c) < catch_distance and absf(_chase_target.global_position.y - global_position.y) < 1.35:
					player_caught.emit(_chase_target)
					state = State.PATROL
					_chase_target = null
					_update_beam_mood()
					return
			if _state_timer <= 0.0 or not is_instance_valid(_chase_target) or _chase_target.is_hidden_under_cover():
				state = State.INVESTIGATE
				_investigate_x = clampf(global_position.x + _facing * 1.5, patrol_min_x, patrol_max_x)
				_state_timer = 2.6
				_chase_target = null
				_update_beam_mood()

	global_position.x = clampf(global_position.x + move_dir * spd * delta, patrol_min_x - 0.5, patrol_max_x + 0.5)

	if absf(move_dir) > 0.1:
		_walk_phase += delta * (spd * 1.9)
		var step_sign: float = signf(sin(_walk_phase))
		if step_sign != _prev_step_sign and step_sign != 0.0:
			_prev_step_sign = step_sign
			_on_heavy_step()


func _scan_for_visible_player() -> SquadMemberController:
	for node in get_tree().get_nodes_in_group("squad_members"):
		if not (node is SquadMemberController):
			continue
		var m := node as SquadMemberController
		if m.is_ai_buddy or not m.input_enabled:
			continue
		if m.is_hidden_under_cover():
			continue
		var dx: float = m.global_position.x - global_position.x
		var dy: float = absf(m.global_position.y - global_position.y)
		# Inside sweeping lantern cone in front of The Matron!
		if signf(dx) == signf(_facing) and absf(dx) < beam_reach and absf(dx) > 0.25 and dy < 1.8:
			return m
		# Too close behind/beside while standing unhidden with lantern lit!
		if absf(dx) < 1.35 and dy < 1.4 and m.lantern_on:
			return m
	return null


func _on_heavy_step() -> void:
	# Audible & tactile footsteps when any player is within earshot
	var closest: float = 999.0
	for node in get_tree().get_nodes_in_group("squad_members"):
		if node is SquadMemberController and (node as SquadMemberController).is_locally_controlled():
			closest = minf(closest, absf(node.global_position.x - global_position.x))
	if closest < 18.0:
		var atten_db: float = clampf(-closest * 1.25, -24.0, -2.0)
		AudioManager.play_sfx("sfx_matron_stomp", atten_db, randf_range(0.88, 1.06))
		if closest < 11.0:
			step_thud.emit(global_position)


func _update_beam_mood() -> void:
	var col := Color("#C9DE76")
	var intensity := 0.44
	var light_e := 3.2
	if state == State.INVESTIGATE:
		col = Color("#FFB048")
		intensity = 0.52
		light_e = 3.8
	elif state == State.CHASE:
		col = Color("#E8683A")
		intensity = 0.62
		light_e = 4.2
	if _beam_light:
		_beam_light.light_color = col
		_beam_light.light_energy = light_e
	if _beam_mat:
		_beam_mat.set_shader_parameter("shaft_color", col)
		_beam_mat.set_shader_parameter("intensity", intensity)


func _animate_matron(delta: float) -> void:
	var target_yaw: float = PI * 0.5 if _facing > 0.0 else -PI * 0.5
	_model_root.rotation.y = lerp_angle(_model_root.rotation.y, target_yaw, clamp(delta * 5.2, 0.0, 1.0))

	var stride: float = sin(_walk_phase)
	if _left_leg and _right_leg:
		_left_leg.rotation.x = stride * 0.42
		_right_leg.rotation.x = -stride * 0.42
	if _torso:
		_torso.position.y = 0.85 + absf(cos(_walk_phase)) * 0.08
		_torso.rotation.z = stride * 0.06
		_torso.rotation.x = 0.18 if state == State.CHASE else 0.05
	if _head:
		var sweep: float = sin(Time.get_ticks_msec() * 0.0018) * (0.28 if state == State.INVESTIGATE else 0.14)
		_head.rotation.y = sweep
	if _left_arm:
		# Menacing reaching lunge during chase!
		var reach: float = -0.95 if state == State.CHASE else (-0.12 + stride * 0.28)
		_left_arm.rotation.x = lerpf(_left_arm.rotation.x, reach, clamp(delta * 6.0, 0.0, 1.0))
	if _lantern_piv:
		_lantern_piv.rotation.z = sin(Time.get_ticks_msec() * 0.0024) * 0.22


@rpc("authority", "unreliable_ordered")
func _rpc_sync_boss(pos: Vector3, facing: float, st: int) -> void:
	if NetworkManager.is_host_or_solo():
		return
	_net_pos = pos
	_net_facing = facing
	if int(state) != st:
		state = st as State
		_update_beam_mood()
