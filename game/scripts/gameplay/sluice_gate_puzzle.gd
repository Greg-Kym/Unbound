class_name SluiceGatePuzzle
extends Node3D

# UNBOUND — Zone 1D Flooded Cellar Iron Sluice Gate & Co-op Crank Finale
# Hold GRAB near the crank wheel (1–4 players stack speed!) to grind open the floodgate!

signal gate_opened()
signal chapter_escaped()

var progress: float = 0.0  # 0.0 -> 1.0
var is_open: bool = false
var _escaped_emitted: bool = false
var _crank_sfx_timer: float = 0.0

var _gate_bars: Node3D
var _crank_wheel: Node3D
var _gate_blocker: StaticBody3D
var _crank_area: Area3D
var _exit_area: Area3D
var _exit_light: OmniLight3D


func _ready() -> void:
	var scene: PackedScene = load("res://assets/models/sluice_gate.glb")
	if scene:
		var inst := scene.instantiate() as Node3D
		add_child(inst)
		UnboundMaterials.upgrade_scene_materials(inst, 0.35)
		_gate_bars = inst.find_child("GateBars", true, false) as Node3D
		_crank_wheel = inst.find_child("CrankWheel", true, false) as Node3D

	# Solid iron gate collider blocking exit until progress >= 0.85
	_gate_blocker = StaticBody3D.new()
	_gate_blocker.collision_layer = 1
	_gate_blocker.collision_mask = 0
	var bcol := CollisionShape3D.new()
	var bbox := BoxShape3D.new()
	bbox.size = Vector3(0.45, 3.6, 3.2)
	bcol.shape = bbox
	bcol.position = Vector3(0.0, 1.8, 0.0)
	_gate_blocker.add_child(bcol)
	add_child(_gate_blocker)

	# Crank trigger zone right around the iron wheel (X = -1.65)
	_crank_area = Area3D.new()
	_crank_area.collision_layer = 0
	_crank_area.collision_mask = 2
	var ccol := CollisionShape3D.new()
	var cbox := BoxShape3D.new()
	cbox.size = Vector3(1.9, 1.8, 2.2)
	ccol.shape = cbox
	ccol.position = Vector3(-1.65, 0.85, -0.5)
	_crank_area.add_child(ccol)
	add_child(_crank_area)

	# Warm misty sunrise/beacon exit trigger beyond the gate (X = +2.2)
	_exit_area = Area3D.new()
	_exit_area.collision_layer = 0
	_exit_area.collision_mask = 2
	var ecol := CollisionShape3D.new()
	var ebox := BoxShape3D.new()
	ebox.size = Vector3(2.4, 3.0, 3.4)
	ecol.shape = ebox
	ecol.position = Vector3(2.4, 1.4, 0.0)
	_exit_area.add_child(ecol)
	_exit_area.body_entered.connect(_on_exit_entered)
	add_child(_exit_area)

	_exit_light = OmniLight3D.new()
	_exit_light.position = Vector3(2.8, 2.0, 0.0)
	_exit_light.light_color = Color("#7EEBFF")
	_exit_light.light_energy = 7.5
	_exit_light.omni_range = 10.0
	add_child(_exit_light)


func _physics_process(delta: float) -> void:
	if is_open:
		return

	var crankers: int = 0
	for b in _crank_area.get_overlapping_bodies():
		if b is SquadMemberController:
			var m := b as SquadMemberController
			if m.is_cranking_requested():
				crankers += 1

	if crankers > 0:
		# Scales smoothly: 1 player takes ~3.5s, 2–4 friends crank twice as fast!
		var rate: float = 0.28 + 0.18 * float(crankers - 1)
		progress = clampf(progress + rate * delta, 0.0, 1.0)
		_crank_sfx_timer -= delta
		if _crank_sfx_timer <= 0.0:
			_crank_sfx_timer = 0.26
			AudioManager.play_sfx("sfx_crank", -4.0, 0.85 + progress * 0.45)
	elif progress > 0.0 and progress < 0.85:
		# Slowly slips back down if nobody holds the wheel!
		progress = maxf(0.0, progress - 0.05 * delta)

	if _crank_wheel:
		_crank_wheel.rotation.z = -progress * TAU * 3.0
	if _gate_bars:
		_gate_bars.position.y = progress * 2.85

	if progress >= 0.85 and not is_open:
		is_open = true
		_gate_blocker.collision_layer = 0
		AudioManager.play_sfx("sfx_checkpoint", -1.5, 1.15)
		gate_opened.emit()


func _on_exit_entered(body: Node3D) -> void:
	if _escaped_emitted or not is_open:
		return
	if body is SquadMemberController and not (body as SquadMemberController).is_ai_buddy:
		_escaped_emitted = true
		chapter_escaped.emit()
