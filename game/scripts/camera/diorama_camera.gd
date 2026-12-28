class_name DioramaCamera
extends Camera3D

# UNBOUND — Smart 2.5D Co-op Dollhouse Framing Camera
# Smoothly tracks 1–4 squad members, dynamically zooms out as teammates spread apart,
# with subtle atmospheric breathing sway and trauma-based thunder/chase shake.

@export var base_offset: Vector3 = Vector3(0.0, 2.30, 8.2)
@export var look_offset: Vector3 = Vector3(0.0, 1.55, 0.0)
@export var smooth_speed: float = 4.6
@export var look_ahead_x: float = 0.75
@export var min_x: float = -1.6
@export var max_x: float = 15.0

var target: Node3D = null
var targets: Array[Node3D] = []

var _trauma: float = 0.0
var _time: float = 0.0
var _current_look_ahead: float = 0.0
var _current_zoom_add: float = 0.0


func set_targets(list: Array[Node3D]) -> void:
	targets = list
	if not targets.is_empty():
		target = targets[0]


func add_trauma(amount: float) -> void:
	_trauma = clamp(_trauma + amount, 0.0, 1.0)


func _process(delta: float) -> void:
	_time += delta
	var valid: Array[Node3D] = []
	for t in targets:
		if is_instance_valid(t):
			valid.append(t)
	if valid.is_empty() and is_instance_valid(target):
		valid.append(target)
	if valid.is_empty():
		return

	# Compute squad bounding centroid and horizontal spread
	var min_px: float = 9999.0
	var max_px: float = -9999.0
	var avg_pos := Vector3.ZERO
	for n in valid:
		var p: Vector3 = n.global_position
		avg_pos += p
		min_px = minf(min_px, p.x)
		max_px = maxf(max_px, p.x)
	avg_pos /= float(valid.size())

	var spread_x: float = maxf(0.0, max_px - min_px)
	var desired_zoom: float = clamp((spread_x - 2.2) * 0.62, 0.0, 4.2)
	_current_zoom_add = lerpf(_current_zoom_add, desired_zoom, clamp(delta * 2.5, 0.0, 1.0))

	var vel_x: float = 0.0
	if is_instance_valid(target) and target is CharacterBody3D:
		vel_x = (target as CharacterBody3D).velocity.x
	var desired_ahead: float = clamp(vel_x * 0.30, -look_ahead_x, look_ahead_x)
	_current_look_ahead = lerpf(_current_look_ahead, desired_ahead, clamp(delta * 2.6, 0.0, 1.0))

	var tx: float = clamp(avg_pos.x + _current_look_ahead, min_x, max_x)
	var ty: float = avg_pos.y
	var tz: float = avg_pos.z * 0.25

	var desired_pos := Vector3(tx, ty, tz) + base_offset + Vector3(0.0, _current_zoom_add * 0.24, _current_zoom_add)
	desired_pos.x += sin(_time * 0.55) * 0.04
	desired_pos.y += cos(_time * 0.82) * 0.028

	global_position = global_position.lerp(desired_pos, clamp(delta * smooth_speed, 0.0, 1.0))

	var shake_offset := Vector3.ZERO
	if _trauma > 0.001:
		var shake := _trauma * _trauma
		shake_offset = Vector3(
			sin(_time * 43.0) * 0.14 * shake,
			cos(_time * 51.0) * 0.12 * shake,
			0.0
		)
		_trauma = max(0.0, _trauma - delta * 1.9)

	var look_target := Vector3(
		clamp(avg_pos.x + _current_look_ahead * 0.5, min_x, max_x),
		avg_pos.y + look_offset.y,
		avg_pos.z * 0.4
	)
	look_at(look_target + shake_offset, Vector3.UP)
