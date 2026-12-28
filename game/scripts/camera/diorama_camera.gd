class_name DioramaCamera
extends Camera3D

# UNBOUND — 2.5D Dollhouse Atmospheric Tracking Camera
# Smooth horizontal look-ahead, gentle diorama vertical follow, subtle breathing sway & thunder shake.

@export var target: Node3D
@export var base_offset: Vector3 = Vector3(0.0, 2.25, 8.3)
@export var look_offset: Vector3 = Vector3(0.0, 1.65, 0.0)
@export var smooth_speed: float = 4.6
@export var look_ahead_x: float = 0.85
@export var min_x: float = -1.6
@export var max_x: float = 15.5

var _trauma: float = 0.0
var _time: float = 0.0
var _current_look_ahead: float = 0.0


func add_trauma(amount: float) -> void:
	_trauma = clamp(_trauma + amount, 0.0, 1.0)


func _process(delta: float) -> void:
	_time += delta
	if target == null:
		return

	var vel_x: float = 0.0
	if target is CharacterBody3D:
		vel_x = (target as CharacterBody3D).velocity.x
	var desired_ahead: float = clamp(vel_x * 0.35, -look_ahead_x, look_ahead_x)
	_current_look_ahead = lerp(_current_look_ahead, desired_ahead, clamp(delta * 2.8, 0.0, 1.0))

	var tx: float = clamp(target.global_position.x + _current_look_ahead, min_x, max_x)
	var ty: float = target.global_position.y
	var tz: float = target.global_position.z * 0.25

	var desired_pos := Vector3(tx, ty, tz) + base_offset
	# Subtle handheld diorama breathing
	desired_pos.x += sin(_time * 0.55) * 0.045
	desired_pos.y += cos(_time * 0.82) * 0.032

	global_position = global_position.lerp(desired_pos, clamp(delta * smooth_speed, 0.0, 1.0))

	# Trauma-based camera shake (thunder / heavy landings / chase steps)
	var shake_offset := Vector3.ZERO
	if _trauma > 0.001:
		var shake := _trauma * _trauma
		shake_offset = Vector3(
			sin(_time * 43.0) * 0.16 * shake,
			cos(_time * 51.0) * 0.14 * shake,
			0.0
		)
		_trauma = max(0.0, _trauma - delta * 1.9)

	var look_target := Vector3(
		clamp(target.global_position.x + _current_look_ahead * 0.55, min_x, max_x),
		target.global_position.y + look_offset.y,
		target.global_position.z * 0.45
	)
	look_at(look_target + shake_offset, Vector3.UP)
